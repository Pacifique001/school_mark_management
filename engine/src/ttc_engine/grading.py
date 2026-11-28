from decimal import Decimal
from typing import Optional
from .profile import GradingScale


def assign_grade(percentage: Optional[Decimal], scale: Optional[GradingScale]) -> Optional[str]:
    """
    Assigns letter grade based on lower-inclusive boundaries:
    min_percentage <= percentage <= max_percentage
    Sorted by display_order ascending.
    """
    if percentage is None or scale is None:
        return None

    # Handle 100% boundary or edge rounding
    for boundary in sorted(scale.boundaries, key=lambda b: b.display_order):
        if boundary.min_percentage <= percentage <= boundary.max_percentage:
            return boundary.grade

    # If percentage slightly exceeds 100.0 or is below 0, clamp to top or bottom
    if percentage >= Decimal("100.0"):
        top_boundary = min(scale.boundaries, key=lambda b: b.display_order)
        return top_boundary.grade
    if percentage < Decimal("0.0"):
        bottom_boundary = max(scale.boundaries, key=lambda b: b.display_order)
        return bottom_boundary.grade

    return None
