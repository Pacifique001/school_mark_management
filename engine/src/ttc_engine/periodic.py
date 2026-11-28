from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional
from .models import (
    ColumnDefinition,
    MarkCell,
    MarkFlag,
    MissingPolicy,
    StudentPeriodResult,
    SubjectResult,
)
from .profile import CalculationProfile
from .grading import assign_grade


def compute_periodic_result(
    student_id: str,
    cells: List[MarkCell],
    columns: List[ColumnDefinition],
    profile: CalculationProfile,
) -> StudentPeriodResult:
    """
    Computes continuous assessment periodic results for a single student.
    Uses Decimal arithmetic exclusively.
    """
    cell_map: Dict[str, MarkCell] = {c.subject_code: c for c in cells}
    rounding_exp = Decimal(f"1e-{profile.rounding_dp}")

    total_obtained = Decimal("0")
    total_possible = Decimal("0")
    missing_count = 0
    is_blocked = False

    subject_results: Dict[str, SubjectResult] = {}

    for col in columns:
        if not col.counts_in_total:
            continue

        subject_code = col.subject_code
        max_mark = col.max_mark
        cell = cell_map.get(subject_code)

        score: Optional[Decimal] = None
        flag = MarkFlag.PRESENT
        entered_val: Optional[Decimal] = None

        if cell is not None:
            score = cell.score
            flag = cell.flag
            entered_val = cell.entered_value

        # Policy handling for missing / absent marks
        effective_score: Optional[Decimal] = None
        subject_possible = max_mark

        if flag in (MarkFlag.EXCUSED, MarkFlag.EXEMPT):
            if profile.absent_policy == MissingPolicy.EXCLUDE_FROM_DENOMINATOR:
                # Deduct from denominator
                subject_possible = Decimal("0")
                effective_score = None
            elif profile.absent_policy == MissingPolicy.ZERO:
                effective_score = Decimal("0")
            else:  # BLOCK_RESULT
                is_blocked = True
                missing_count += 1
        elif flag in (MarkFlag.ABSENT, MarkFlag.MALPRACTICE):
            if profile.absent_policy == MissingPolicy.ZERO:
                effective_score = Decimal("0")
            elif profile.absent_policy == MissingPolicy.EXCLUDE_FROM_DENOMINATOR:
                subject_possible = Decimal("0")
                effective_score = None
            else:  # BLOCK_RESULT
                is_blocked = True
                missing_count += 1
        else:
            # PRESENT
            if score is None:
                # Blank / Not entered
                missing_count += 1
                if profile.missing_policy == MissingPolicy.ZERO:
                    effective_score = Decimal("0")
                elif profile.missing_policy == MissingPolicy.EXCLUDE_FROM_DENOMINATOR:
                    subject_possible = Decimal("0")
                    effective_score = None
                else:  # BLOCK_RESULT
                    is_blocked = True
            else:
                effective_score = score

        # Aggregate subject contribution
        total_possible += subject_possible
        if effective_score is not None:
            total_obtained += effective_score

        # Subject percentage
        subject_pct: Optional[Decimal] = None
        if max_mark > Decimal("0") and score is not None:
            subject_pct = (score / max_mark * Decimal("100")).quantize(
                rounding_exp, rounding=ROUND_HALF_UP
            )

        subject_results[subject_code] = SubjectResult(
            subject_code=subject_code,
            score=score,
            max_mark=max_mark,
            percentage=subject_pct,
            grade=assign_grade(subject_pct, profile.grading_scale) if subject_pct else None,
            flag=flag,
            is_contributing=(subject_possible > Decimal("0")),
        )

    # Calculate overall percentage and grade
    if is_blocked:
        return StudentPeriodResult(
            student_id=student_id,
            total_obtained=None,
            total_possible=total_possible,
            percentage=None,
            grade=None,
            rank=None,
            is_complete=False,
            missing_count=missing_count,
            subject_results=subject_results,
            completeness_status="BLOCKED",
        )

    if total_possible <= Decimal("0"):
        return StudentPeriodResult(
            student_id=student_id,
            total_obtained=Decimal("0"),
            total_possible=Decimal("0"),
            percentage=Decimal("0").quantize(rounding_exp),
            grade=assign_grade(Decimal("0"), profile.grading_scale),
            rank=None,
            is_complete=True,
            missing_count=missing_count,
            subject_results=subject_results,
            completeness_status="COMPLETE",
        )

    overall_pct = (total_obtained / total_possible * Decimal("100")).quantize(
        rounding_exp, rounding=ROUND_HALF_UP
    )
    overall_grade = assign_grade(overall_pct, profile.grading_scale)

    return StudentPeriodResult(
        student_id=student_id,
        total_obtained=total_obtained,
        total_possible=total_possible,
        percentage=overall_pct,
        grade=overall_grade,
        rank=None,  # Populated during cohort ranking pass
        is_complete=(missing_count == 0),
        missing_count=missing_count,
        subject_results=subject_results,
        completeness_status="COMPLETE" if missing_count == 0 else "INCOMPLETE",
    )
