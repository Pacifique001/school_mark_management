from typing import List
import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from .schemas import ExtraTestCreate, ExtraTestResponse
from .service import TestPoolService

router = APIRouter(prefix="/test-pool", tags=["Test Pool"])

@router.post("", response_model=ExtraTestResponse, status_code=status.HTTP_201_CREATED)
async def create_extra_test(
    req: ExtraTestCreate,
    current_user: CurrentUser = Depends(require("tests.create")),
    db: AsyncSession = Depends(get_db),
):
    service = TestPoolService(db)
    return await service.create_extra_test(req, author_id=str(current_user.id))

@router.get("", response_model=List[ExtraTestResponse])
async def list_extra_tests(
    class_section_id: uuid.UUID = Query(...),
    subject_id: uuid.UUID = Query(...),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TestPoolService(db)
    return await service.list_extra_tests(
        class_section_id=class_section_id,
        subject_id=subject_id,
    )
