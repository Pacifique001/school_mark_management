from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from .schemas import (
    AssessmentCreateRequest,
    AssessmentResponse,
    AssessmentStateTransition,
    ReopenAssessmentRequest,
)
from .service import AssessmentService

router = APIRouter(prefix="/assessments", tags=["Assessments"])

@router.post("", response_model=AssessmentResponse, status_code=status.HTTP_201_CREATED)
async def create_assessment(
    req: AssessmentCreateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = AssessmentService(db)
    return await service.create_assessment(req, author_id=str(current_user.id))

@router.get("", response_model=List[AssessmentResponse])
async def list_assessments(
    class_section_id: uuid.UUID = Query(...),
    assessment_period_id: uuid.UUID = Query(...),
    subject_id: Optional[uuid.UUID] = Query(None),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = AssessmentService(db)
    return await service.list_assessments(
        class_section_id=class_section_id,
        assessment_period_id=assessment_period_id,
        subject_id=subject_id,
    )

@router.get("/{assessment_id}", response_model=AssessmentResponse)
async def get_assessment(
    assessment_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = AssessmentService(db)
    return await service.get_assessment(assessment_id)

@router.post("/{assessment_id}/transition", response_model=AssessmentResponse)
async def transition_assessment_state(
    assessment_id: uuid.UUID,
    req: AssessmentStateTransition,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = AssessmentService(db)
    return await service.transition_state(
        assessment_id=assessment_id,
        req=req,
        user_id=str(current_user.id),
        user_roles=current_user.roles,
    )

@router.post("/{assessment_id}/reopen", response_model=AssessmentResponse)
async def reopen_assessment(
    assessment_id: uuid.UUID,
    req: ReopenAssessmentRequest,
    current_user: CurrentUser = Depends(require("results.reopen")),
    db: AsyncSession = Depends(get_db),
):
    service = AssessmentService(db)
    return await service.reopen_assessment(
        assessment_id=assessment_id,
        req=req,
        authorizer_id=str(current_user.id),
    )
