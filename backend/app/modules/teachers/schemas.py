from typing import Optional
import uuid
from pydantic import BaseModel, Field, EmailStr, ConfigDict


class TeacherCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    staff_no: Optional[str] = Field(None, max_length=50, description="Unique staff number")
    username: str = Field(..., min_length=3, max_length=80)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=30)
    password: str = Field(default="Teacher@2026!", min_length=6)
    is_active: bool = True


class TeacherUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    staff_no: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None


class TeacherResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    staff_no: Optional[str] = None
    username: str
    full_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
