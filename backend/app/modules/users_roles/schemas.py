from datetime import datetime
from typing import List, Optional
import uuid
from pydantic import BaseModel, EmailStr, Field


class RoleResponse(BaseModel):
    id: int
    code: str
    name: str
    description: Optional[str] = None


class PermissionResponse(BaseModel):
    id: int
    code: str
    name: str
    module: str
    description: Optional[str] = None


class UserCreateRequest(BaseModel):
    username: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    full_name: str
    password: str = Field(min_length=8)
    role_codes: List[str] = Field(default_factory=list)


class UserUpdateRequest(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    full_name: Optional[str] = None
    is_active: Optional[bool] = None
    role_codes: Optional[List[str]] = None


class UserDetailResponse(BaseModel):
    id: uuid.UUID
    username: str
    email: Optional[str] = None
    phone: Optional[str] = None
    full_name: str
    is_active: bool
    roles: List[str]
    created_at: datetime
