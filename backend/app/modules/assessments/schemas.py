from datetime import date, datetime
from typing import Optional, List
import uuid
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict

class AssessmentBase(BaseModel):
    class_section_id: uuid.UUID
    assessment_period_id: uuid.UUID
    subject_id: uuid.UUID
    name: str = Field(..., max_length=150)
    origin: str = Field("TEMPLATE", pattern="^(TEMPLATE|TEACHER_ADDED)$")
    template_column_id: Optional[uuid.UUID] = None
    max_mark: Decimal = Field(..., gt=0, decimal_places=3)
    entry_max: Optional[Decimal] = Field(None, gt=0, decimal_places=3)
    weight: Decimal = Field(Decimal("1.000"), gt=0, decimal_places=3)
    assessment_date: Optional[date] = None

class AssessmentCreateRequest(AssessmentBase):
    pass

class AssessmentStateTransition(BaseModel):
    new_state: str = Field(..., pattern="^(DRAFT|SUBMITTED|UNDER_REVIEW|VERIFIED|RETURNED|APPROVED|PUBLISHED)$")
    remarks: Optional[str] = None

class ReopenAssessmentRequest(BaseModel):
    reason: str = Field(..., min_length=5, description="Audited justification for reopening marks")

class AssessmentResponse(AssessmentBase):
    id: uuid.UUID
    state: str
    row_version: int
    created_at: datetime
    updated_at: datetime
    submitted_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    published_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
