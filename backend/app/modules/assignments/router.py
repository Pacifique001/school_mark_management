from typing import List
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from .schemas import TeacherAssignmentCreate, TeacherAssignmentResponse, ClassAssignmentDetail
from .service import AssignmentService

router = APIRouter(prefix="/assignments", tags=["Teacher Assignments"])

@router.post("", response_model=TeacherAssignmentResponse, status_code=status.HTTP_201_CREATED)
async def assign_teacher(
    req: TeacherAssignmentCreate,
    current_user: CurrentUser = Depends(require("teachers.assign")),
    db: AsyncSession = Depends(get_db),
):
    service = AssignmentService(db)
    return await service.assign_teacher(req, author_id=str(current_user.id))

@router.get("/my", response_model=List[ClassAssignmentDetail])
async def get_my_assignments(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns row-level scoped assignments for the authenticated teacher."""
    if not current_user.teacher_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current user is not associated with a teacher profile",
        )
    service = AssignmentService(db)
    return await service.get_teacher_assignments(current_user.teacher_id)

@router.get("/class/{class_section_id}", response_model=List[ClassAssignmentDetail])
async def list_class_assignments(
    class_section_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = AssignmentService(db)
    return await service.list_assignments_for_class(class_section_id)
