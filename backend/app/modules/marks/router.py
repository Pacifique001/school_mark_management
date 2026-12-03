from typing import List, Dict, Any, Optional
import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from .schemas import BatchMarksInput, MarkCellResponse
from .service import MarkService

router = APIRouter(prefix="/marks", tags=["Marks Entry"])


@router.get("/grid", response_model=Dict[str, Any])
async def get_marks_grid(
    class_id: int = Query(...),
    subject_id: int = Query(...),
    period_id: int = Query(...),
    assessment_id: Optional[uuid.UUID] = Query(None),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = MarkService(db)
    return await service.get_marks_grid(
        class_id=class_id,
        subject_id=subject_id,
        period_id=period_id,
        assessment_id=assessment_id,
    )


@router.post("/batch", response_model=List[MarkCellResponse], status_code=status.HTTP_200_OK)
async def save_marks_batch(
    req: BatchMarksInput,
    current_user: CurrentUser = Depends(require("marks.enter")),
    db: AsyncSession = Depends(get_db),
):
    service = MarkService(db)
    return await service.save_marks_batch(req, author_id=str(current_user.id))


@router.get("/assessment/{assessment_id}", response_model=List[dict])
async def get_marks_for_assessment(
    assessment_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = MarkService(db)
    return await service.get_marks_for_assessment(assessment_id)
