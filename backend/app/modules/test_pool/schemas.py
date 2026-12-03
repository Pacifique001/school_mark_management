from datetime import date, datetime
from typing import Dict, List, Optional
import uuid
from decimal import Decimal
from pydantic import BaseModel, Field


ALLOWED_TEST_TYPES = (
    "QUIZ",
    "TEST",
    "CAT",
    "ASSIGNMENT",
    "PRACTICAL",
    "PROJECT",
    "ORAL",
    "OTHER",
)


class ExtraTestCreate(BaseModel):
    class_id: int
    subject_id: int
    period_id: int
    title: str = Field(..., min_length=1, max_length=150)
    assessment_type: str = Field("QUIZ", pattern="^(QUIZ|TEST|CAT|ASSIGNMENT|PRACTICAL|PROJECT|ORAL|OTHER)$")
    max_mark: Decimal = Field(Decimal("10"), gt=0, le=1000)
    conducted_at: Optional[datetime] = None


class ExtraTestUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=150)
    assessment_type: Optional[str] = Field(None, pattern="^(QUIZ|TEST|CAT|ASSIGNMENT|PRACTICAL|PROJECT|ORAL|OTHER)$")
    max_mark: Optional[Decimal] = Field(None, gt=0, le=1000)
    conducted_at: Optional[datetime] = None


class ExtraTestResponse(BaseModel):
    id: uuid.UUID
    class_id: int
    subject_id: int
    assessment_period_id: Optional[int] = None
    term_id: int
    title: str
    assessment_type: str
    origin: str
    max_mark: float
    held_on: Optional[date] = None
    conducted_at: Optional[datetime] = None
    state: str
    marks_count: int = 0
    enrolled_count: int = 0
    created_at: datetime


class ApplySelectionToReportRequest(BaseModel):
    class_id: int
    subject_id: int
    period_id: int
    assessment_ids: List[uuid.UUID] = Field(..., min_length=1)
    method: str = Field("AVERAGE", pattern="^(AVERAGE|BEST_N|WEIGHTED|SINGLE|SUM)$")
    best_n: Optional[int] = Field(None, ge=1)
    weights: Optional[Dict[str, float]] = None
    submit_to_dos: bool = False


class ApplySelectionToReportResponse(BaseModel):
    report_assessment_id: uuid.UUID
    report_title: str
    report_max_mark: float
    report_state: str
    students_updated: int
    quizzes_used: int
    method: str
