import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from .schemas import StudentReportCardResponse
from .service import ReportService

router = APIRouter(prefix="/reports", tags=["Report Cards"])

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
