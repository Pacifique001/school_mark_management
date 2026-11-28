import pytest
from decimal import Decimal
from ttc_engine.models import AssessmentScoreItem, SelectionMethod
from ttc_engine.selection import apply_selection


def test_selection_single():
    chosen = [
        AssessmentScoreItem(
            assessment_id="A1", title="PR1", score=Decimal("45.0"), max_mark=Decimal("50.0")
        )
    ]
    res = apply_selection(
        subject_code="MATH",
        chosen=chosen,
        method=SelectionMethod.SINGLE,
        contributes_max=Decimal("20.0"),
    )
    # (45 / 50) * 20 = 18.0
    assert res.final_score == Decimal("18.000")
    assert res.percentage == Decimal("90.0")


def test_selection_average():
    chosen = [
        AssessmentScoreItem(
            assessment_id="A1", title="PR1", score=Decimal("40.0"), max_mark=Decimal("50.0")  # 80%
        ),
        AssessmentScoreItem(
            assessment_id="A2", title="PR2", score=Decimal("50.0"), max_mark=Decimal("50.0")  # 100%
        ),
    ]
    res = apply_selection(
        subject_code="MATH",
        chosen=chosen,
        method=SelectionMethod.AVERAGE,
        contributes_max=Decimal("20.0"),
    )
    # Avg = 90% -> 90% of 20 = 18.0
    assert res.final_score == Decimal("18.000")
    assert res.percentage == Decimal("90.0")


def test_selection_best_n():
    chosen = [
        AssessmentScoreItem(
            assessment_id="A1", title="PR1", score=Decimal("30.0"), max_mark=Decimal("50.0")  # 60%
        ),
        AssessmentScoreItem(
            assessment_id="A2", title="PR2", score=Decimal("40.0"), max_mark=Decimal("50.0")  # 80%
        ),
        AssessmentScoreItem(
            assessment_id="A3", title="Quiz", score=Decimal("50.0"), max_mark=Decimal("50.0")  # 100%
        ),
    ]
    # Best 2: A3 (100%) and A2 (80%) -> Avg 90%
    res = apply_selection(
        subject_code="MATH",
        chosen=chosen,
        method=SelectionMethod.BEST_N,
        best_n_count=2,
        contributes_max=Decimal("20.0"),
    )
    assert res.final_score == Decimal("18.000")
    assert res.percentage == Decimal("90.0")


def test_selection_weighted():
    chosen = [
        AssessmentScoreItem(
            assessment_id="A1",
            title="PR1",
            score=Decimal("40.0"),
            max_mark=Decimal("50.0"),
            weight=Decimal("40.0"),
        ),  # 80% * 0.4 = 0.32
        AssessmentScoreItem(
            assessment_id="A2",
            title="PR2",
            score=Decimal("50.0"),
            max_mark=Decimal("50.0"),
            weight=Decimal("60.0"),
        ),  # 100% * 0.6 = 0.60
    ]
    # Total pct = 92% -> 92% of 20 = 18.4
    res = apply_selection(
        subject_code="MATH",
        chosen=chosen,
        method=SelectionMethod.WEIGHTED,
        contributes_max=Decimal("20.0"),
    )
    assert res.final_score == Decimal("18.400")
    assert res.percentage == Decimal("92.0")
