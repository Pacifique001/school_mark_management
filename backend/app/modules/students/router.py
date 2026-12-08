from typing import Optional
import uuid
from fastapi import APIRouter, Body, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require, require_role
from app.core.pagination import PaginatedResponse, PageParams
from .schemas import (
    StudentCreateRequest,
    StudentUpdateRequest,
    StudentResponse,
    StudentProfileResponse,
)
from .service import StudentService

router = APIRouter(prefix="/students", tags=["Students"])


@router.post("", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
async def create_student(
    req: StudentCreateRequest,
    current_user: CurrentUser = Depends(require("students.manage")),
    db: AsyncSession = Depends(get_db),
):
    service = StudentService(db)
    return await service.create_student(req, author_id=str(current_user.id))


@router.get("", response_model=PaginatedResponse[StudentResponse])
async def list_students(
    class_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=200),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = StudentService(db)
    offset = (page - 1) * page_size
    items, total = await service.list_students(
        class_id=class_id,
        search=search,
        limit=page_size,
        offset=offset,
    )
    return PaginatedResponse.create(items=items, total=total, params=PageParams(page=page, page_size=page_size))


@router.get("/{student_id}", response_model=StudentResponse)
async def get_student(
    student_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = StudentService(db)
    return await service.get_student(student_id)


@router.get("/{student_id}/profile", response_model=StudentProfileResponse)
async def get_student_profile(
    student_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = StudentService(db)
    return await service.get_student_profile(student_id)


@router.patch("/{student_id}", response_model=StudentResponse)
async def update_student(
    student_id: uuid.UUID,
    req: StudentUpdateRequest,
    current_user: CurrentUser = Depends(require("students.manage")),
    db: AsyncSession = Depends(get_db),
):
    service = StudentService(db)
    return await service.update_student(student_id, req, author_id=str(current_user.id))


@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student(
    student_id: uuid.UUID,
    current_user: CurrentUser = Depends(require("students.manage")),
    db: AsyncSession = Depends(get_db),
):
    service = StudentService(db)
    await service.delete_student(student_id, author_id=str(current_user.id))


@router.post("/{student_id}/transfer-class")
async def transfer_student_class(
    student_id: uuid.UUID,
    target_class_id: int = Body(..., embed=True),
    current_user: CurrentUser = Depends(require_role(["DEAN_STUDIES", "PRINCIPAL", "ADMIN"])),
    db: AsyncSession = Depends(get_db),
):
    """Moves or adds an existing student to target_class_id without re-registering them."""
    service = StudentService(db)
    return await service.transfer_student_class(student_id, target_class_id, author_id=str(current_user.id))
