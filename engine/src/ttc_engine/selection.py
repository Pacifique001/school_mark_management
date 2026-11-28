from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional
from .models import AssessmentScoreItem, SelectionMethod, SelectionResult


def apply_selection(
    subject_code: str,
    chosen: List[AssessmentScoreItem],
    method: SelectionMethod,
    contributes_max: Decimal,
    best_n_count: Optional[int] = None,
    rounding_dp: int = 3,
) -> SelectionResult:
    """
    Applies the teacher-selected marks method to produce the Continuous Assessment
    contribution out of contributes_max.
    """
    if not chosen:
        raise ValueError("Cannot apply selection to an empty assessment pool")

    rounding_exp = Decimal(f"1e-{rounding_dp}")
    frozen_inputs = [
        {
            "assessment_id": item.assessment_id,
            "title": item.title,
            "score": str(item.score),
            "max_mark": str(item.max_mark),
            "weight": str(item.weight) if item.weight is not None else None,
        }
        for item in chosen
    ]

    final_score = Decimal("0")

    if method == SelectionMethod.SINGLE:
        if len(chosen) != 1:
            raise ValueError(f"SINGLE method requires exactly 1 assessment, got {len(chosen)}")
        item = chosen[0]
        final_score = (item.score / item.max_mark) * contributes_max

    elif method == SelectionMethod.AVERAGE:
        pct_sum = sum((item.score / item.max_mark for item in chosen), Decimal("0"))
        final_score = (pct_sum / Decimal(len(chosen))) * contributes_max

    elif method == SelectionMethod.SUM:
        raw_sum = sum((item.score for item in chosen), Decimal("0"))
        max_sum = sum((item.max_mark for item in chosen), Decimal("0"))
        if max_sum > Decimal("0"):
            final_score = (raw_sum / max_sum) * contributes_max
        else:
            final_score = Decimal("0")

    elif method == SelectionMethod.BEST_N:
        if best_n_count is None or best_n_count < 1:
            raise ValueError(f"BEST_N method requires best_n_count >= 1, got {best_n_count}")
        if best_n_count > len(chosen):
            best_n_count = len(chosen)

        # Sort by percentage achievement descending
        sorted_items = sorted(
            chosen, key=lambda it: (it.score / it.max_mark), reverse=True
        )
        top_items = sorted_items[:best_n_count]
        pct_sum = sum((item.score / item.max_mark for item in top_items), Decimal("0"))
        final_score = (pct_sum / Decimal(best_n_count)) * contributes_max

    elif method == SelectionMethod.WEIGHTED:
        weights_sum = sum((item.weight for item in chosen if item.weight is not None), Decimal("0"))
        if weights_sum != Decimal("100.0") and weights_sum != Decimal("100"):
            raise ValueError(f"Weighted selection weights must sum to 100, got {weights_sum}")

        weighted_pct = Decimal("0")
        for item in chosen:
            w = item.weight if item.weight is not None else Decimal("0")
            weighted_pct += (item.score / item.max_mark) * (w / Decimal("100"))

        final_score = weighted_pct * contributes_max

    final_score = final_score.quantize(rounding_exp, rounding=ROUND_HALF_UP)
    pct = (
        (final_score / contributes_max * Decimal("100")).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP
        )
        if contributes_max > Decimal("0")
        else Decimal("0.0")
    )

    return SelectionResult(
        subject_code=subject_code,
        final_score=final_score,
        contributes_max=contributes_max,
        percentage=pct,
        frozen_inputs=frozen_inputs,
    )
