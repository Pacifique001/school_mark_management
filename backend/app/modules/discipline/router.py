from typing import List, Dict, Any
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import get_current_user, require_permission, CurrentUser
from .schemas import (
    AttendanceRecordCreate,
    AttendanceRecordResponse,
    DisciplineRecordCreate,
    DisciplineRecordResponse,
)
from .service import DisciplineService

router = APIRouter(prefix="/discipline", tags=["Discipline & Attendance"])

def _user_id(user: Any) -> str:
    if hasattr(user, "id"):
        return str(user.id)
    if isinstance(user, dict):
        return str(user.get("id") or user.get("user_id"))
    return str(user)

@router.post("/attendance", response_model=AttendanceRecordResponse)
async def record_attendance(
    body: AttendanceRecordCreate,
    current_user: Any = Depends(require_permission("attendance:edit")),
    db: AsyncSession = Depends(get_db),
):
    service = DisciplineService(db)
    return await service.upsert_attendance(body, _user_id(current_user))

@router.get("/attendance", response_model=List[AttendanceRecordResponse])
async def list_class_attendance(
    class_section_id: uuid.UUID = Query(...),
    assessment_period_id: int = Query(...),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = DisciplineService(db)
    return await service.get_class_attendance(class_section_id, assessment_period_id)

@router.post("/records", response_model=DisciplineRecordResponse)
async def create_discipline_entry(
    body: DisciplineRecordCreate,
    current_user: Any = Depends(require_permission("discipline:edit")),
    db: AsyncSession = Depends(get_db),
):
    service = DisciplineService(db)
    return await service.create_discipline_record(body, _user_id(current_user))

@router.get("/records/{enrollment_id}", response_model=List[DisciplineRecordResponse])
async def list_student_discipline(
    enrollment_id: uuid.UUID,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = DisciplineService(db)
    return await service.get_student_discipline_records(enrollment_id)
