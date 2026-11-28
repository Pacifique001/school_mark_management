from decimal import Decimal
from ttc_engine.models import ColumnDefinition, MarkCell, MarkFlag, MissingPolicy
from ttc_engine.profile import CalculationProfile, get_default_inferred_grading_scale
from ttc_engine.periodic import compute_periodic_result


def test_compute_periodic_result_complete():
    scale = get_default_inferred_grading_scale()
    profile = CalculationProfile(
        missing_policy=MissingPolicy.BLOCK_RESULT,
        rounding_dp=1,
        grading_scale=scale,
    )
    columns = [
        ColumnDefinition(subject_code="MATH", max_mark=Decimal("70.0")),
        ColumnDefinition(subject_code="PHY", max_mark=Decimal("70.0")),
        ColumnDefinition(subject_code="ENG", max_mark=Decimal("30.0")),
    ]
    cells = [
        MarkCell(subject_code="MATH", score=Decimal("56.0")),
        MarkCell(subject_code="PHY", score=Decimal("63.0")),
        MarkCell(subject_code="ENG", score=Decimal("24.0")),
    ]

    res = compute_periodic_result("STU_001", cells, columns, profile)
    assert res.is_complete is True
    assert res.total_possible == Decimal("170.0")
    assert res.total_obtained == Decimal("143.0")
    # 143 / 170 * 100 = 84.117... -> 84.1%
    assert res.percentage == Decimal("84.1")
    assert res.grade == "A"
    assert res.completeness_status == "COMPLETE"


def test_compute_periodic_result_missing_blocked():
    scale = get_default_inferred_grading_scale()
    profile = CalculationProfile(
        missing_policy=MissingPolicy.BLOCK_RESULT,
        rounding_dp=1,
        grading_scale=scale,
    )
    columns = [
        ColumnDefinition(subject_code="MATH", max_mark=Decimal("70.0")),
        ColumnDefinition(subject_code="PHY", max_mark=Decimal("70.0")),
    ]
    # MATH missing
    cells = [
        MarkCell(subject_code="PHY", score=Decimal("60.0")),
    ]

    res = compute_periodic_result("STU_002", cells, columns, profile)
    assert res.is_complete is False
    assert res.completeness_status == "BLOCKED"
    assert res.percentage is None
    assert res.grade is None
    assert res.missing_count == 1


def test_compute_periodic_result_missing_zero_policy():
    scale = get_default_inferred_grading_scale()
    profile = CalculationProfile(
        missing_policy=MissingPolicy.ZERO,
        rounding_dp=1,
        grading_scale=scale,
    )
    columns = [
        ColumnDefinition(subject_code="MATH", max_mark=Decimal("70.0")),
        ColumnDefinition(subject_code="PHY", max_mark=Decimal("70.0")),
    ]
    # MATH missing -> counted as 0
    cells = [
        MarkCell(subject_code="PHY", score=Decimal("35.0")),
    ]

    res = compute_periodic_result("STU_003", cells, columns, profile)
    assert res.total_obtained == Decimal("35.0")
    assert res.total_possible == Decimal("140.0")
    # 35 / 140 * 100 = 25.0%
    assert res.percentage == Decimal("25.0")
    assert res.grade == "F"


def test_compute_periodic_result_excused_excluded_from_denominator():
    scale = get_default_inferred_grading_scale()
    profile = CalculationProfile(
        absent_policy=MissingPolicy.EXCLUDE_FROM_DENOMINATOR,
        rounding_dp=1,
        grading_scale=scale,
    )
    columns = [
        ColumnDefinition(subject_code="MATH", max_mark=Decimal("70.0")),
        ColumnDefinition(subject_code="PHY", max_mark=Decimal("70.0")),
    ]
    cells = [
        MarkCell(subject_code="MATH", score=Decimal("56.0")),
        MarkCell(subject_code="PHY", score=None, flag=MarkFlag.EXCUSED),
    ]

    res = compute_periodic_result("STU_004", cells, columns, profile)
    # PHY excluded from denominator
    assert res.total_possible == Decimal("70.0")
    assert res.total_obtained == Decimal("56.0")
    # 56 / 70 * 100 = 80.0%
    assert res.percentage == Decimal("80.0")
    assert res.grade == "A"
