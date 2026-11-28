from datetime import datetime
from typing import Optional
import uuid
from pydantic import BaseModel, Field, EmailStr, ConfigDict

class TeacherBase(BaseModel):
    teacher_code: str = Field(..., max_length=50, description="Unique staff code or employee ID")
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=30)
    specialization: Optional[str] = Field(None, max_length=100)
    is_active: bool = True

class TeacherCreateRequest(TeacherBase):
    user_id: Optional[uuid.UUID] = None

class TeacherUpdateRequest(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    specialization: Optional[str] = None
    is_active: Optional[bool] = None

class TeacherResponse(TeacherBase):
    id: uuid.UUID
    user_id: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
