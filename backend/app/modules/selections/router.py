from typing import Optional
import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from .schemas import (
    FinalMarkSelectionCreate,
    FinalMarkSelectionResponse,
    SelectionPreviewResponse,
)
from .service import SelectionService

router = APIRouter(prefix="/selections", tags=["Mark Selections"])

@router.post("", response_model=FinalMarkSelectionResponse, status_code=status.HTTP_200_OK)
async def create_or_update_selection(
    req: FinalMarkSelectionCreate,
    current_user: CurrentUser = Depends(require("selection.submit")),
    db: AsyncSession = Depends(get_db),
):
    service = SelectionService(db)
    return await service.create_or_update_selection(req, author_id=str(current_user.id))

@router.get("/{selection_id}", response_model=FinalMarkSelectionResponse)
async def get_selection(
    selection_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = SelectionService(db)
    return await service.get_selection(selection_id)

@router.get("/find/by-class-subject", response_model=Optional[FinalMarkSelectionResponse])
async def get_selection_by_class_subject(
    class_section_id: uuid.UUID = Query(...),
    subject_id: uuid.UUID = Query(...),
    term_id: uuid.UUID = Query(...),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = SelectionService(db)
    return await service.get_selection_by_class_subject(class_section_id, subject_id, term_id)

@router.post("/{selection_id}/transition", response_model=FinalMarkSelectionResponse)
async def transition_selection_state(
    selection_id: uuid.UUID,
    target_state: str = Query(..., pattern="^(DRAFT|SUBMITTED|VERIFIED|APPROVED)$"),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = SelectionService(db)
    return await service.transition_state(
        selection_id=selection_id,
        target_state=target_state,
        user_id=str(current_user.id),
        user_roles=current_user.roles,
    )

@router.get("/{selection_id}/preview", response_model=SelectionPreviewResponse)
async def preview_selection(
    selection_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = SelectionService(db)
    return await service.preview_selection(selection_id)
