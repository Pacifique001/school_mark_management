from typing import List
import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require_any
from .schemas import TeacherCreateRequest, TeacherUpdateRequest, TeacherResponse
from .service import TeacherService

router = APIRouter(prefix="/teachers", tags=["Teachers"])


@router.post("", response_model=TeacherResponse, status_code=status.HTTP_201_CREATED)
async def create_teacher(
    req: TeacherCreateRequest,
    current_user: CurrentUser = Depends(require_any(["teachers.assign", "users.manage"])),
    db: AsyncSession = Depends(get_db),
):
    service = TeacherService(db)
    return await service.create_teacher(req, author_id=str(current_user.id))


@router.get("", response_model=List[TeacherResponse])
async def list_teachers(
    active_only: bool = Query(True),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeacherService(db)
    return await service.list_teachers(active_only=active_only)


@router.get("/{teacher_id}", response_model=TeacherResponse)
async def get_teacher(
    teacher_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeacherService(db)
    return await service.get_teacher(teacher_id)


@router.patch("/{teacher_id}", response_model=TeacherResponse)
async def update_teacher(
    teacher_id: uuid.UUID,
    req: TeacherUpdateRequest,
    current_user: CurrentUser = Depends(require_any(["teachers.assign", "users.manage"])),
    db: AsyncSession = Depends(get_db),
):
    service = TeacherService(db)
    return await service.update_teacher(teacher_id, req, author_id=str(current_user.id))


@router.delete("/{teacher_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_teacher(
    teacher_id: uuid.UUID,
    current_user: CurrentUser = Depends(require_any(["teachers.assign", "users.manage"])),
    db: AsyncSession = Depends(get_db),
):
    service = TeacherService(db)
    await service.delete_teacher(teacher_id, author_id=str(current_user.id))
