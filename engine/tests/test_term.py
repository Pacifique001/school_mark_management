from decimal import Decimal
import pytest
from ttc_engine.models import TermSubjectComponent
from ttc_engine.profile import CalculationProfile, get_default_inferred_grading_scale
from ttc_engine.term import compute_term_result


def test_term_aggregation():
    scale = get_default_inferred_grading_scale()
    profile = CalculationProfile(rounding_dp=1, grading_scale=scale)

    components = {
        "MATH": [
            TermSubjectComponent(
                source="SELECTED_MARKS", score=Decimal("40.0"), max_mark=Decimal("50.0"), weight_pct=Decimal("50.0")
            ),  # 80% * 0.5 = 40%
            TermSubjectComponent(
                source="EXAM", score=Decimal("70.0"), max_mark=Decimal("100.0"), weight_pct=Decimal("50.0")
            ),  # 70% * 0.5 = 35%
        ]
    }
    # Expected MATH final: 75% -> 75.0 / 100 -> Grade B
    res = compute_term_result("STU_001", components, profile)
    math_res = res.subject_results["MATH"]
    assert math_res.final_score == Decimal("75.000")
    assert math_res.percentage == Decimal("75.0")
    assert math_res.grade == "B"
    assert res.percentage == Decimal("75.0")
    assert res.grade == "B"


def test_term_aggregation_invalid_weight():
    scale = get_default_inferred_grading_scale()
    profile = CalculationProfile(rounding_dp=1, grading_scale=scale)

    components = {
        "MATH": [
            TermSubjectComponent(
                source="SELECTED_MARKS", score=Decimal("40.0"), max_mark=Decimal("50.0"), weight_pct=Decimal("50.0")
            ),
            TermSubjectComponent(
                source="EXAM", score=Decimal("70.0"), max_mark=Decimal("100.0"), weight_pct=Decimal("40.0")
            ),
        ]
    }
    with pytest.raises(ValueError, match="must sum to 100%"):
        compute_term_result("STU_001", components, profile)
