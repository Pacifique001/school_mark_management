from datetime import datetime
from typing import Optional
import uuid
from pydantic import BaseModel, ConfigDict

class TeacherAssignmentCreate(BaseModel):
    teacher_id: uuid.UUID
    class_section_id: uuid.UUID
    subject_id: uuid.UUID
    academic_year_id: uuid.UUID
    is_primary: bool = True

class TeacherAssignmentResponse(BaseModel):
    id: uuid.UUID
    teacher_id: uuid.UUID
    class_section_id: uuid.UUID
    subject_id: uuid.UUID
    academic_year_id: uuid.UUID
    is_primary: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ClassAssignmentDetail(TeacherAssignmentResponse):
    teacher_name: str
    teacher_code: str
    class_code: str
    subject_code: str
    subject_name: Optional[str] = None
