from decimal import Decimal, InvalidOperation
from typing import Optional, Tuple, List


def normalise_decimal_string(raw_val: str) -> Tuple[Decimal, bool]:
    """
    Normalises comma decimal separators to period (e.g. '28,43' -> 28.43)
    Returns (Decimal value, had_comma_warning).
    """
    clean = raw_val.strip()
    had_comma = False
    if "," in clean:
        clean = clean.replace(",", ".")
        had_comma = True

    try:
        val = Decimal(clean)
        return val, had_comma
    except InvalidOperation:
        raise ValueError(f"Invalid numeric string: '{raw_val}'")


def validate_mark(
    score: Optional[Decimal],
    max_mark: Decimal,
    entry_max: Optional[Decimal] = None,
    entered_value: Optional[Decimal] = None,
) -> None:
    """
    Validates mark constraints:
    1. max_mark must be positive.
    2. score cannot be negative.
    3. score cannot exceed max_mark.
    4. entered_value cannot exceed entry_max if entry_max is specified.
    """
    if max_mark <= Decimal("0"):
        raise ValueError(f"Assessment max_mark must be positive, got {max_mark}")

    if score is not None:
        if score < Decimal("0"):
            raise ValueError(f"Mark score cannot be negative, got {score}")
        if score > max_mark:
            raise ValueError(
                f"Mark score {score} exceeds assessment maximum mark of {max_mark}"
            )

    if entered_value is not None:
        if entered_value < Decimal("0"):
            raise ValueError(f"Entered value cannot be negative, got {entered_value}")
        limit = entry_max if entry_max is not None else max_mark
        if entered_value > limit:
            raise ValueError(
                f"Entered value {entered_value} exceeds maximum scale of {limit}"
            )


def validate_weights(weights: List[Decimal]) -> None:
    """
    Validates that a list of component weights sums to exactly 100.
    """
    total = sum(weights, Decimal("0"))
    if total != Decimal("100.00") and total != Decimal("100"):
        raise ValueError(f"Weights must sum to 100.00, got {total}")
