import pytest
from decimal import Decimal
from ttc_engine.validate import validate_mark, normalise_decimal_string, validate_weights
from ttc_engine.models import ColumnDefinition, MarkCell, MissingPolicy
from ttc_engine.profile import CalculationProfile, get_default_inferred_grading_scale
from ttc_engine.periodic import compute_periodic_result


def test_negative_score_exceeds_max_phy_93_70():
    """Negative test: PHY 93 on a /70 column must be rejected."""
    with pytest.raises(ValueError, match="exceeds assessment maximum mark"):
        validate_mark(score=Decimal("93.0"), max_mark=Decimal("70.0"))


def test_negative_score_exceeds_max_ent_109_5_10():
    """Negative test: ENT 109.5 on a /10 column must be rejected."""
    with pytest.raises(ValueError, match="exceeds assessment maximum mark"):
        validate_mark(score=Decimal("109.5"), max_mark=Decimal("10.0"))


def test_negative_comma_decimals_normalised():
    """Negative test: Comma decimal format ('28,43') must be flagged and normalised."""
    val, had_comma = normalise_decimal_string("28,43")
    assert had_comma is True
    assert val == Decimal("28.43")


def test_negative_header_mismatch_uses_computed_sum():
    """
    Negative test: Spreadsheet header says 'TOTAL/450', but columns sum to 490.
    Engine must strictly compute 490 as the denominator.
    """
    scale = get_default_inferred_grading_scale()
    profile = CalculationProfile(grading_scale=scale)

    columns = [
        ColumnDefinition(subject_code="S1", max_mark=Decimal("250.0")),
        ColumnDefinition(subject_code="S2", max_mark=Decimal("240.0")),
    ]
    assert sum(c.max_mark for c in columns) == Decimal("490.0")

    cells = [
        MarkCell(subject_code="S1", score=Decimal("200.0")),
        MarkCell(subject_code="S2", score=Decimal("200.0")),
    ]
    res = compute_periodic_result("STU_1", cells, columns, profile)
    assert res.total_possible == Decimal("490.0")  # Never 450
    # 400 / 490 * 100 = 81.6%
    assert res.percentage == Decimal("81.6")


def test_negative_incomplete_period_blocked_under_default_policy():
    """
    Negative test: Legacy sheet awarded 'F' to students with blank marks.
    Under system default BLOCK_RESULT policy, incomplete results must be blocked from grading.
    """
    scale = get_default_inferred_grading_scale()
    profile = CalculationProfile(
        missing_policy=MissingPolicy.BLOCK_RESULT,
        grading_scale=scale,
    )
    columns = [
        ColumnDefinition(subject_code="MATH", max_mark=Decimal("70.0")),
        ColumnDefinition(subject_code="PHY", max_mark=Decimal("70.0")),
    ]
    # Student has only 1 mark entered
    cells = [
        MarkCell(subject_code="MATH", score=Decimal("50.0")),
    ]
    res = compute_periodic_result("STU_INC", cells, columns, profile)
    assert res.is_complete is False
    assert res.completeness_status == "BLOCKED"
    assert res.percentage is None
    assert res.grade is None  # NOT F!


def test_negative_weights_not_summing_to_100_rejected():
    """Negative test: Weights must sum to 100%."""
    with pytest.raises(ValueError, match="Weights must sum to 100"):
        validate_weights([Decimal("50.0"), Decimal("40.0")])
