from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Optional, List, Dict, Any


class MarkFlag(str, Enum):
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    EXCUSED = "EXCUSED"
    EXEMPT = "EXEMPT"
    MALPRACTICE = "MALPRACTICE"


class MissingPolicy(str, Enum):
    ZERO = "ZERO"
    EXCLUDE_FROM_DENOMINATOR = "EXCLUDE_FROM_DENOMINATOR"
    BLOCK_RESULT = "BLOCK_RESULT"


class RankMethod(str, Enum):
    COMPETITION = "COMPETITION"
    DENSE = "DENSE"


class RankBasis(str, Enum):
    TOTAL = "TOTAL"
    PERCENTAGE = "PERCENTAGE"


class SelectionMethod(str, Enum):
    SINGLE = "SINGLE"
    AVERAGE = "AVERAGE"
    SUM = "SUM"
    BEST_N = "BEST_N"
    WEIGHTED = "WEIGHTED"


class TermComponentSource(str, Enum):
    SELECTED_MARKS = "SELECTED_MARKS"
    PERIODIC_ALL = "PERIODIC_ALL"
    EXAM = "EXAM"



@dataclass(frozen=True)
class ColumnDefinition:
    subject_code: str
    max_mark: Decimal
    entry_max: Optional[Decimal] = None
    weight: Optional[Decimal] = None
    counts_in_total: bool = True
    is_optional: bool = False
    display_order: int = 1


@dataclass(frozen=True)
class MarkCell:
    subject_code: str
    score: Optional[Decimal] = None
    entered_value: Optional[Decimal] = None
    flag: MarkFlag = MarkFlag.PRESENT
    comment: Optional[str] = None


@dataclass(frozen=True)
class SubjectResult:
    subject_code: str
    score: Optional[Decimal]
    max_mark: Decimal
    percentage: Optional[Decimal]
    grade: Optional[str] = None
    flag: MarkFlag = MarkFlag.PRESENT
    is_contributing: bool = True


@dataclass(frozen=True)
class StudentPeriodResult:
    student_id: str
    total_obtained: Optional[Decimal]
    total_possible: Decimal
    percentage: Optional[Decimal]
    grade: Optional[str]
    rank: Optional[int]
    is_complete: bool
    missing_count: int
    subject_results: Dict[str, SubjectResult] = field(default_factory=dict)
    completeness_status: str = "COMPLETE"  # COMPLETE, INCOMPLETE, BLOCKED


@dataclass(frozen=True)
class AssessmentScoreItem:
    assessment_id: str
    title: str
    score: Decimal
    max_mark: Decimal
    weight: Optional[Decimal] = None


@dataclass(frozen=True)
class SelectionResult:
    subject_code: str
    final_score: Decimal
    contributes_max: Decimal
    percentage: Decimal
    frozen_inputs: List[Dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True)
class TermSubjectComponent:
    source: str
    score: Decimal
    max_mark: Decimal
    weight_pct: Decimal


@dataclass(frozen=True)
class TermSubjectResult:
    subject_code: str
    final_score: Decimal
    final_max: Decimal
    percentage: Decimal
    grade: Optional[str]
    components: List[TermSubjectComponent] = field(default_factory=list)


@dataclass(frozen=True)
class TermResult:
    student_id: str
    total_obtained: Optional[Decimal]
    total_possible: Decimal
    percentage: Optional[Decimal]
    grade: Optional[str]
    rank: Optional[int]
    is_complete: bool
    subject_results: Dict[str, TermSubjectResult] = field(default_factory=dict)
    completeness_status: str = "COMPLETE"
