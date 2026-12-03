from typing import List, Optional, Dict
import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user
from app.core.errors import ForbiddenError
from .schemas import (
    ExtraTestCreate,
    ExtraTestUpdate,
    ExtraTestResponse,
    ApplySelectionToReportRequest,
    ApplySelectionToReportResponse,
)
from .service import TestPoolService

router = APIRouter(prefix="/test-pool", tags=["Test Pool"])


def _ensure_can_manage_tests(user: CurrentUser) -> None:
    allowed = {"TEACHER", "DEAN_STUDIES", "ADMIN", "PRINCIPAL"}
    if not any(r in allowed for r in user.roles):
        raise ForbiddenError("Only teachers or academic staff can manage class quizzes and tests")


@router.get("", response_model=List[ExtraTestResponse])
async def list_extra_tests(
    class_id: int = Query(...),
    subject_id: int = Query(...),
    period_id: Optional[int] = Query(None),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TestPoolService(db)
    return await service.list_extra_tests(
        class_id=class_id,
        subject_id=subject_id,
        period_id=period_id,
    )


@router.post("", response_model=ExtraTestResponse, status_code=status.HTTP_201_CREATED)
async def create_extra_test(
    req: ExtraTestCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _ensure_can_manage_tests(current_user)
    service = TestPoolService(db)
    return await service.create_extra_test(req, author_id=str(current_user.id))


@router.patch("/{assessment_id}", response_model=ExtraTestResponse)
async def update_extra_test(
    assessment_id: uuid.UUID,
    req: ExtraTestUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _ensure_can_manage_tests(current_user)
    service = TestPoolService(db)
    return await service.update_extra_test(assessment_id, req, author_id=str(current_user.id))


@router.delete("/{assessment_id}", response_model=Dict[str, str])
async def delete_extra_test(
    assessment_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _ensure_can_manage_tests(current_user)
    service = TestPoolService(db)
    return await service.delete_extra_test(assessment_id, author_id=str(current_user.id))


@router.post("/apply-to-report", response_model=ApplySelectionToReportResponse)
async def apply_selection_to_report(
    req: ApplySelectionToReportRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _ensure_can_manage_tests(current_user)
    service = TestPoolService(db)
    return await service.apply_selection_to_report(req, author_id=str(current_user.id))
