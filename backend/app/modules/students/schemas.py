from datetime import date, datetime
from typing import Optional, List
import uuid
from pydantic import BaseModel, Field, ConfigDict


class GuardianInfo(BaseModel):
    full_name: str = Field(..., max_length=150)
    relationship: Optional[str] = Field(default="Parent", max_length=60)
    phone: Optional[str] = Field(None, max_length=30)
    address: Optional[str] = Field(None, max_length=200)


class StudentCreateRequest(BaseModel):
    admission_no: str = Field(..., max_length=50, description="Unique institutional student admission number")
    full_name: str = Field(..., min_length=2, max_length=150)
    gender: str = Field(..., pattern="^(M|F)$", description="'M' or 'F'")
    date_of_birth: Optional[date] = None
    phone: Optional[str] = Field(None, max_length=30)
    status: str = Field(default="ACTIVE")
    class_id: Optional[int] = None
    guardian_name: Optional[str] = Field(None, max_length=150)
    guardian_relationship: Optional[str] = Field(default="Parent", max_length=60)
    guardian_phone: Optional[str] = Field(None, max_length=30)
    guardian_address: Optional[str] = Field(None, max_length=200)


class StudentUpdateRequest(BaseModel):
    admission_no: Optional[str] = Field(None, max_length=50)
    full_name: Optional[str] = Field(None, max_length=150)
    gender: Optional[str] = Field(None, pattern="^(M|F)$")
    date_of_birth: Optional[date] = None
    phone: Optional[str] = None
    status: Optional[str] = None
    class_id: Optional[int] = None
    guardian_name: Optional[str] = None
    guardian_relationship: Optional[str] = None
    guardian_phone: Optional[str] = None
    guardian_address: Optional[str] = None


class StudentResponse(BaseModel):
    id: uuid.UUID
    admission_no: Optional[str] = None
    full_name: str
    gender: Optional[str] = None
    date_of_birth: Optional[date] = None
    phone: Optional[str] = None
    status: str
    class_id: Optional[int] = None
    class_name: Optional[str] = None
    level_name: Optional[str] = None
    combination_code: Optional[str] = None
    guardian_name: Optional[str] = None
    guardian_phone: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EnrollmentHistoryItem(BaseModel):
    enrollment_id: uuid.UUID
    class_id: int
    class_name: str
    level_name: str
    combination_code: str
    academic_year: str
    status: str
    joined_on: date


class PerformanceSubjectItem(BaseModel):
    subject_code: str
    subject_name: Optional[str] = None
    assessment_title: str
    score: Optional[float] = None
    max_mark: float
    percentage: Optional[float] = None


class StudentProfileResponse(StudentResponse):
    guardians: List[GuardianInfo] = []
    enrollments: List[EnrollmentHistoryItem] = []
    recent_marks: List[PerformanceSubjectItem] = []
    average_percentage: Optional[float] = None
    latest_rank: Optional[int] = None
    class_size: Optional[int] = None
