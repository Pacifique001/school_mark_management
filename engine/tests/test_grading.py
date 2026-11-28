from decimal import Decimal
from ttc_engine.profile import get_default_inferred_grading_scale
from ttc_engine.grading import assign_grade


def test_assign_grade_standard_boundaries():
    scale = get_default_inferred_grading_scale()
    assert assign_grade(Decimal("95.0"), scale) == "A"
    assert assign_grade(Decimal("80.0"), scale) == "A"
    assert assign_grade(Decimal("79.9"), scale) == "B"
    assert assign_grade(Decimal("70.0"), scale) == "B"
    assert assign_grade(Decimal("69.5"), scale) == "C"
    assert assign_grade(Decimal("60.0"), scale) == "C"
    assert assign_grade(Decimal("59.9"), scale) == "D"
    assert assign_grade(Decimal("50.0"), scale) == "D"
    assert assign_grade(Decimal("49.9"), scale) == "F"
    assert assign_grade(Decimal("15.0"), scale) == "F"
    assert assign_grade(Decimal("0.0"), scale) == "F"


def test_assign_grade_edge_cases():
    scale = get_default_inferred_grading_scale()
    assert assign_grade(Decimal("105.0"), scale) == "A"
    assert assign_grade(Decimal("-5.0"), scale) == "F"
    assert assign_grade(None, scale) is None
