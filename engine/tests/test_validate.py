import pytest
from decimal import Decimal
from ttc_engine.validate import validate_mark, normalise_decimal_string, validate_weights


def test_normalise_decimal_string_comma():
    val, had_comma = normalise_decimal_string("28,43")
    assert val == Decimal("28.43")
    assert had_comma is True


def test_normalise_decimal_string_standard():
    val, had_comma = normalise_decimal_string("17.5")
    assert val == Decimal("17.5")
    assert had_comma is False


def test_normalise_decimal_string_invalid():
    with pytest.raises(ValueError):
        normalise_decimal_string("invalid_number")


def test_validate_mark_valid():
    validate_mark(Decimal("45.5"), Decimal("50.0"))
    validate_mark(Decimal("0.0"), Decimal("70.0"))
    validate_mark(Decimal("70.0"), Decimal("70.0"))


def test_validate_mark_negative():
    with pytest.raises(ValueError, match="cannot be negative"):
        validate_mark(Decimal("-5.0"), Decimal("50.0"))


def test_validate_mark_exceeds_max():
    with pytest.raises(ValueError, match="exceeds assessment maximum mark"):
        validate_mark(Decimal("93.0"), Decimal("70.0"))


def test_validate_weights_exact_100():
    validate_weights([Decimal("50.0"), Decimal("50.0")])
    validate_weights([Decimal("40.0"), Decimal("30.0"), Decimal("30.0")])


def test_validate_weights_invalid_sum():
    with pytest.raises(ValueError, match="Weights must sum to 100"):
        validate_weights([Decimal("50.0"), Decimal("45.0")])
