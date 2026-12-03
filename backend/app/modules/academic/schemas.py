from datetime import date, datetime
from typing import List, Optional
import uuid
from pydantic import BaseModel, Field


class AcademicYearResponse(BaseModel):
    id: int
    label: str
    starts_on: date
    ends_on: date
    status: str


class AcademicYearCreate(BaseModel):
    label: str
    starts_on: date
    ends_on: date
    status: str = "PLANNED"


class TermResponse(BaseModel):
    id: int
    academic_year_id: int
    number: int
    name: str
    starts_on: Optional[date] = None
    ends_on: Optional[date] = None


class TermCreate(BaseModel):
    academic_year_id: int
    number: int
    name: str
    starts_on: Optional[date] = None
    ends_on: Optional[date] = None


class PeriodResponse(BaseModel):
    id: int
    term_id: int
    kind: str
    sequence: int
    label: str
    marks_deadline: Optional[datetime] = None
    status: str


class PeriodCreate(BaseModel):
    term_id: int
    kind: str = "PERIODIC"
    sequence: int
    label: str
    marks_deadline: Optional[datetime] = None
    status: str = "PLANNED"


class LevelResponse(BaseModel):
    id: int
    name: str


class CombinationResponse(BaseModel):
    id: int
    code: str
    name: str
    is_active: bool


class CombinationCreate(BaseModel):
    code: str
    name: str
    is_active: bool = True


class CombinationUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    is_active: Optional[bool] = None


class ClassResponse(BaseModel):
    id: int
    academic_year_id: int
    level_id: int
    combination_id: int
    stream: str
    display_name: str
    class_teacher_id: Optional[uuid.UUID] = None


class ClassCreate(BaseModel):
    academic_year_id: int
    level_id: int
    combination_id: int
    stream: str = "A"
    display_name: str
    class_teacher_id: Optional[uuid.UUID] = None


class ClassUpdate(BaseModel):
    stream: Optional[str] = None
    display_name: Optional[str] = None
    class_teacher_id: Optional[uuid.UUID] = None


class SubjectResponse(BaseModel):
    id: int
    code: str
    name: Optional[str] = None
    category: Optional[str] = None
    is_active: bool


class SubjectCreate(BaseModel):
    code: str
    name: Optional[str] = None
    category: Optional[str] = None
    is_active: bool = True


class SubjectUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    category: Optional[str] = None
    is_active: Optional[bool] = None


class SubjectAliasResponse(BaseModel):
    alias: str
    subject_id: int
    subject_code: Optional[str] = None


class SubjectAliasCreate(BaseModel):
    alias: str
    subject_id: int
