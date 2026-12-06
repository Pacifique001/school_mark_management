from datetime import datetime
from typing import List, Optional
import uuid
from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    username_or_email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user_id: uuid.UUID
    username: str
    email: Optional[str] = None
    phone: Optional[str] = None
    full_name: str
    avatar_url: Optional[str] = None
    roles: List[str]
    permissions: List[str]
    must_change_password: bool = False


class RefreshRequest(BaseModel):
    refresh_token: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8)


class ForgotPasswordRequest(BaseModel):
    username_or_email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None


class UserProfileResponse(BaseModel):
    id: uuid.UUID
    username: str
    email: Optional[str] = None
    phone: Optional[str] = None
    full_name: str
    avatar_url: Optional[str] = None
    roles: List[str]
    permissions: List[str]
    is_active: bool
    must_change_password: bool
    teacher_id: Optional[uuid.UUID] = None
    student_id: Optional[uuid.UUID] = None
