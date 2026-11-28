from datetime import date, datetime
from typing import Optional, List
import uuid
from pydantic import BaseModel, Field, ConfigDict

class EnrollmentCreateRequest(BaseModel):
    student_id: uuid.UUID
    class_section_id: uuid.UUID
    academic_year_id: uuid.UUID
    roll_number: Optional[int] = None
    status: str = Field("ACTIVE", pattern="^(ACTIVE|TRANSFERRED|SUSPENDED|WITHDRAWN)$")

class BatchEnrollItem(BaseModel):
    student_id: uuid.UUID
    roll_number: Optional[int] = None

class BatchEnrollmentRequest(BaseModel):
    class_section_id: uuid.UUID
    academic_year_id: uuid.UUID
    students: List[BatchEnrollItem]

class EnrollmentResponse(BaseModel):
    id: uuid.UUID
    student_id: uuid.UUID
    class_section_id: uuid.UUID
    academic_year_id: uuid.UUID
    roll_number: Optional[int] = None
    status: str
    enrolled_at: date
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ClassEnrollmentDetail(EnrollmentResponse):
    admission_number: str
    first_name: str
    last_name: str
    gender: str
