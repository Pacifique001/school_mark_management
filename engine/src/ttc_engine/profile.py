from dataclasses import dataclass, field
from decimal import Decimal
from typing import List, Optional
from .models import MissingPolicy, RankMethod, RankBasis


@dataclass(frozen=True)
class GradeBoundary:
    grade: str
    min_percentage: Decimal
    max_percentage: Decimal
    display_order: int
    description: Optional[str] = None
    is_pass: bool = True


@dataclass(frozen=True)
class GradingScale:
    name: str
    boundaries: List[GradeBoundary]
    is_confirmed: bool = False
    pass_threshold: Optional[Decimal] = None


@dataclass(frozen=True)
class CalculationProfile:
    name: str = "DEFAULT_PROFILE"
    missing_policy: MissingPolicy = MissingPolicy.BLOCK_RESULT
    absent_policy: MissingPolicy = MissingPolicy.BLOCK_RESULT
    rounding_dp: int = 1
    rank_method: RankMethod = RankMethod.COMPETITION
    rank_basis: RankBasis = RankBasis.TOTAL
    rank_scope: str = "CLASS"
    rank_include_zero_students: bool = False
    denominator_rule: str = "SUM_OF_ENABLED_MAX"
    is_confirmed: bool = False
    grading_scale: Optional[GradingScale] = None


def get_default_inferred_grading_scale() -> GradingScale:
    """Returns the inferred 5-band grading scale observed in TTC SAVE legacy sheets."""
    return GradingScale(
        name="INFERRED_5_BAND",
        is_confirmed=False,
        pass_threshold=Decimal("50.0"),
        boundaries=[
            GradeBoundary(
                grade="A",
                min_percentage=Decimal("80.0"),
                max_percentage=Decimal("100.0"),
                display_order=1,
                description="Distinction",
                is_pass=True,
            ),
            GradeBoundary(
                grade="B",
                min_percentage=Decimal("70.0"),
                max_percentage=Decimal("79.999"),
                display_order=2,
                description="Very Good",
                is_pass=True,
            ),
            GradeBoundary(
                grade="C",
                min_percentage=Decimal("60.0"),
                max_percentage=Decimal("69.999"),
                display_order=3,
                description="Good",
                is_pass=True,
            ),
            GradeBoundary(
                grade="D",
                min_percentage=Decimal("50.0"),
                max_percentage=Decimal("59.999"),
                display_order=4,
                description="Pass",
                is_pass=True,
            ),
            GradeBoundary(
                grade="F",
                min_percentage=Decimal("0.0"),
                max_percentage=Decimal("49.999"),
                display_order=5,
                description="Fail",
                is_pass=False,
            ),
        ],
    )


def get_default_inferred_profile() -> CalculationProfile:
    """Returns the inferred calculation profile observed in TTC SAVE legacy sheets."""
    return CalculationProfile(
        name="INFERRED_DEFAULT",
        missing_policy=MissingPolicy.BLOCK_RESULT,
        absent_policy=MissingPolicy.BLOCK_RESULT,
        rounding_dp=1,
        rank_method=RankMethod.COMPETITION,
        rank_basis=RankBasis.TOTAL,
        rank_scope="CLASS",
        is_confirmed=False,
        grading_scale=get_default_inferred_grading_scale(),
    )
