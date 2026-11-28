"""
TTC SAVE Academic Calculation Engine Package
Framework-free, database-free, pure Python calculation engine.
All calculations use Python decimal.Decimal.
"""

from .models import (
    ColumnDefinition,
    MarkCell,
    StudentPeriodResult,
    SubjectResult,
    TermResult,
    TermSubjectResult,
    MarkFlag,
    MissingPolicy,
    RankMethod,
    RankBasis,
    SelectionMethod,
)
from .profile import CalculationProfile, GradeBoundary, GradingScale
from .validate import validate_mark, normalise_decimal_string, validate_weights
from .periodic import compute_periodic_result
from .selection import apply_selection
from .term import compute_term_result
from .grading import assign_grade
from .ranking import rank_students

__all__ = [
    "ColumnDefinition",
    "MarkCell",
    "StudentPeriodResult",
    "SubjectResult",
    "TermResult",
    "TermSubjectResult",
    "MarkFlag",
    "MissingPolicy",
    "RankMethod",
    "RankBasis",
    "SelectionMethod",
    "CalculationProfile",
    "GradeBoundary",
    "GradingScale",
    "validate_mark",
    "normalise_decimal_string",
    "validate_weights",
    "compute_periodic_result",
    "apply_selection",
    "compute_term_result",
    "assign_grade",
    "rank_students",
]
