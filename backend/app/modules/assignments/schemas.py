from typing import Optional
import uuid
from pydantic import BaseModel, ConfigDict


class TeacherAssignmentCreate(BaseModel):
    teacher_id: uuid.UUID
    class_id: int
    subject_id: int
    valid_from_period: Optional[int] = None
    valid_to_period: Optional[int] = None


class TeacherAssignmentResponse(BaseModel):
    id: uuid.UUID
    teacher_id: uuid.UUID
    class_id: int
    subject_id: int
    valid_from_period: Optional[int] = None
    valid_to_period: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class ClassAssignmentDetail(TeacherAssignmentResponse):
    teacher_name: str
    staff_no: Optional[str] = None
    class_name: str
    subject_code: str
    subject_name: Optional[str] = None
