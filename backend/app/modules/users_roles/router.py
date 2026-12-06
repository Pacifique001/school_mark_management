from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from app.core.pagination import PageParams, PaginatedResponse
from .schemas import (
    RoleResponse,
    PermissionResponse,
    UserCreateRequest,
    UserUpdateRequest,
    UserDetailResponse,
)
from .service import UsersRolesService

router = APIRouter(prefix="", tags=["Users & Roles"])


@router.get("/roles", response_model=List[RoleResponse])
async def list_roles(
    current_user: CurrentUser = Depends(require("users.manage")),
    db: AsyncSession = Depends(get_db),
):
    """List all available system roles."""
    service = UsersRolesService(db)
    return await service.list_roles()


@router.get("/permissions", response_model=List[PermissionResponse])
async def list_permissions(
    current_user: CurrentUser = Depends(require("users.manage")),
    db: AsyncSession = Depends(get_db),
):
    """List all fine-grained system permissions."""
    service = UsersRolesService(db)
    return await service.list_permissions()


@router.get("/users", response_model=PaginatedResponse[UserDetailResponse])
async def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = None,
    current_user: CurrentUser = Depends(require("users.manage")),
    db: AsyncSession = Depends(get_db),
):
    """List user accounts with pagination and filtering."""
    service = UsersRolesService(db)
    params = PageParams(page=page, page_size=page_size)
    return await service.list_users(params, search)


@router.post("/users", response_model=UserDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    req: UserCreateRequest,
    current_user: CurrentUser = Depends(require("users.manage")),
    db: AsyncSession = Depends(get_db),
):
    """Create a new user account and assign roles."""
    service = UsersRolesService(db)
    return await service.create_user(req.model_dump(), creator_id=current_user.id)


@router.get("/users/{user_id}", response_model=UserDetailResponse)
async def get_user(
    user_id: uuid.UUID,
    current_user: CurrentUser = Depends(require("users.manage")),
    db: AsyncSession = Depends(get_db),
):
    """Get single user account by ID."""
    service = UsersRolesService(db)
    return await service.get_user(user_id)


@router.patch("/users/{user_id}", response_model=UserDetailResponse)
async def update_user(
    user_id: uuid.UUID,
    req: UserUpdateRequest,
    current_user: CurrentUser = Depends(require("users.manage")),
    db: AsyncSession = Depends(get_db),
):
    """Update user status or assign roles (Admin or Head Teacher)."""
    service = UsersRolesService(db)
    return await service.update_user(user_id, req.model_dump(exclude_unset=True))
