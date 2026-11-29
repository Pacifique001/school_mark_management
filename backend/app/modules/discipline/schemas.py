from typing import Optional, List
from datetime import date, datetime
import uuid
from pydantic import BaseModel, ConfigDict, Field

class AttendanceRecordCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    enrollment_id: uuid.UUID
    assessment_period_id: int
    days_present: int = Field(ge=0, le=120)
    days_absent: int = Field(ge=0, le=120)

class AttendanceRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    enrollment_id: uuid.UUID
    assessment_period_id: int
    days_present: int
    days_absent: int
    student_name: Optional[str] = None
    admission_number: Optional[str] = None

class DisciplineRecordCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    enrollment_id: uuid.UUID
    occurred_on: date
    category: str = Field(..., description="e.g. Conduct, Punctuality, Late Arrival, Uniform")
    description: str
    action_taken: Optional[str] = None

class DisciplineRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    enrollment_id: uuid.UUID
    student_name: Optional[str] = None
    admission_number: Optional[str] = None
    occurred_on: date
    category: Optional[str] = None
    description: Optional[str] = None
    action_taken: Optional[str] = None
    recorded_by: Optional[uuid.UUID] = None
    created_at: datetime
