from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional
from .models import (
    TermComponentSource,
    TermResult,
    TermSubjectComponent,
    TermSubjectResult,
)
from .profile import CalculationProfile
from .grading import assign_grade


def compute_term_result(
    student_id: str,
    subject_components: Dict[str, List[TermSubjectComponent]],
    profile: CalculationProfile,
    target_subject_max: Optional[Dict[str, Decimal]] = None,
) -> TermResult:
    """
    Computes final term aggregation by combining continuous assessment and exam scores.
    subject_components: maps subject_code -> list of TermSubjectComponent (e.g. CA 50%, Exam 50%)
    """
    rounding_exp = Decimal(f"1e-{profile.rounding_dp}")
    target_max_map = target_subject_max or {}

    total_obtained = Decimal("0")
    total_possible = Decimal("0")
    subject_results: Dict[str, TermSubjectResult] = {}
    is_complete = True

    for subject_code, components in subject_components.items():
        if not components:
            continue

        # Validate weights sum to 100
        weights_sum = sum((c.weight_pct for c in components), Decimal("0"))
        if weights_sum != Decimal("100.0") and weights_sum != Decimal("100"):
            raise ValueError(
                f"Term components for {subject_code} must sum to 100%, got {weights_sum}%"
            )

        # Target max mark for subject (default: 100 or specified)
        subj_max = target_max_map.get(subject_code, Decimal("100.0"))

        # Calculate weighted percentage
        weighted_score = Decimal("0")
        for comp in components:
            if comp.max_mark <= Decimal("0"):
                continue
            ratio = comp.score / comp.max_mark
            contribution = ratio * (comp.weight_pct / Decimal("100")) * subj_max
            weighted_score += contribution

        weighted_score = weighted_score.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        subj_pct = (
            (weighted_score / subj_max * Decimal("100")).quantize(
                rounding_exp, rounding=ROUND_HALF_UP
            )
            if subj_max > Decimal("0")
            else Decimal("0.0")
        )

        subj_grade = assign_grade(subj_pct, profile.grading_scale)

        subject_results[subject_code] = TermSubjectResult(
            subject_code=subject_code,
            final_score=weighted_score,
            final_max=subj_max,
            percentage=subj_pct,
            grade=subj_grade,
            components=components,
        )

        total_obtained += weighted_score
        total_possible += subj_max

    overall_pct = (
        (total_obtained / total_possible * Decimal("100")).quantize(
            rounding_exp, rounding=ROUND_HALF_UP
        )
        if total_possible > Decimal("0")
        else Decimal("0.0")
    )

    overall_grade = assign_grade(overall_pct, profile.grading_scale)

    return TermResult(
        student_id=student_id,
        total_obtained=total_obtained,
        total_possible=total_possible,
        percentage=overall_pct,
        grade=overall_grade,
        rank=None,  # Populated during class ranking pass
        is_complete=is_complete,
        subject_results=subject_results,
        completeness_status="COMPLETE",
    )
