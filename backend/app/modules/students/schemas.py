from datetime import date, datetime
from typing import Optional, List
import uuid
from pydantic import BaseModel, Field, ConfigDict

class StudentBase(BaseModel):
    admission_number: str = Field(..., max_length=50, description="Unique institutional student admission number")
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    gender: str = Field(..., pattern="^(M|F)$", description="'M' or 'F'")
    date_of_birth: Optional[date] = None
    guardian_name: Optional[str] = Field(None, max_length=150)
    guardian_phone: Optional[str] = Field(None, max_length=30)
    is_active: bool = True

class StudentCreateRequest(StudentBase):
    pass

class StudentUpdateRequest(BaseModel):
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    gender: Optional[str] = Field(None, pattern="^(M|F)$")
    date_of_birth: Optional[date] = None
    guardian_name: Optional[str] = None
    guardian_phone: Optional[str] = None
    is_active: Optional[bool] = None

class StudentResponse(StudentBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class StudentEnrollmentSummary(BaseModel):
    enrollment_id: uuid.UUID
    academic_year_code: str
    class_code: str
    level_code: str
    combination_code: str
    roll_number: Optional[int] = None
    status: str

class StudentDetailResponse(StudentResponse):
    enrollments: List[StudentEnrollmentSummary] = []
