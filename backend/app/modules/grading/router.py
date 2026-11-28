from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user
from .schemas import GradingScaleResponse, CalculationProfileResponse
from .service import GradingService

router = APIRouter(prefix="/grading", tags=["Grading & Calculation Profiles"])

@router.get("/scales/active", response_model=GradingScaleResponse)
async def get_active_grading_scale(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = GradingService(db)
    return await service.get_active_grading_scale()

@router.get("/profiles/active", response_model=CalculationProfileResponse)
async def get_active_calculation_profile(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = GradingService(db)
    return await service.get_active_profile()
