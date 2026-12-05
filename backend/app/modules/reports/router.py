import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user
from .schemas import (
    ClassStudentOption,
    ProgressiveReportResponse,
    ReportClassOption,
    StudentReportCardResponse,
)
from .service import ReportService

router = APIRouter(prefix="/reports", tags=["Report Cards"])


@router.get("/classes", response_model=List[ReportClassOption])
async def list_report_classes(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Lists classes the user can view reports for (DOS sees all; Class Teacher sees only their class)."""
    service = ReportService(db)
    return await service.list_report_classes(current_user)


@router.get("/classes/{class_id}/students", response_model=List[ClassStudentOption])
async def list_report_class_students(
    class_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Lists active enrolled students in a class for report card selection."""
    service = ReportService(db)
    await service.assert_can_view_class_report(class_id, current_user)
    return await service.list_class_students(class_id)


@router.get("/progressive", response_model=ProgressiveReportResponse)
async def get_progressive_report(
    class_id: int = Query(...),
    student_id: Optional[str] = Query(None),
    enrollment_id: Optional[str] = Query(None),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generates dynamic multi-term (Term 1, Term 2, Term 3) + Annual Report Card from live DB marks."""
    service = ReportService(db)
    await service.assert_can_view_class_report(class_id, current_user)
    return await service.get_progressive_report(
        class_id=class_id, student_id=student_id, enrollment_id=enrollment_id
    )


@router.get("/student/{enrollment_id}/term/{term_id}", response_model=StudentReportCardResponse)
async def get_student_report_card(
    enrollment_id: uuid.UUID,
    term_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generates official academic term report card data for a student."""
    service = ReportService(db)
    return await service.get_student_report_card(enrollment_id, term_id)
