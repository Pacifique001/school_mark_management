from typing import List
import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from .schemas import EnrollmentCreateRequest, EnrollmentResponse, BatchEnrollmentRequest, ClassEnrollmentDetail
from .service import EnrollmentService

router = APIRouter(prefix="/enrollments", tags=["Enrollments"])

@router.post("", response_model=EnrollmentResponse, status_code=status.HTTP_201_CREATED)
async def enroll_student(
    req: EnrollmentCreateRequest,
    current_user: CurrentUser = Depends(require("students.manage")),
    db: AsyncSession = Depends(get_db),
):
    service = EnrollmentService(db)
    return await service.enroll_student(req, author_id=str(current_user.id))

@router.post("/batch", response_model=List[EnrollmentResponse], status_code=status.HTTP_201_CREATED)
async def batch_enroll(
    req: BatchEnrollmentRequest,
    current_user: CurrentUser = Depends(require("students.manage")),
    db: AsyncSession = Depends(get_db),
):
    service = EnrollmentService(db)
    return await service.batch_enroll(req, author_id=str(current_user.id))

@router.get("/class/{class_section_id}", response_model=List[ClassEnrollmentDetail])
async def list_class_enrollments(
    class_section_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = EnrollmentService(db)
    return await service.list_class_enrollments(class_section_id)
