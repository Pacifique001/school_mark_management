from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import get_current_user, require_role, CurrentUser
from .schemas import (
    PrincipalMetricsResponse,
    DeanMetricsResponse,
    TeacherMetricsResponse,
    StudentMetricsResponse,
)
from .service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics & Dashboards"])

def _user_id(user: Any) -> str:
    if hasattr(user, "id"):
        return str(user.id)
    if isinstance(user, dict):
        return str(user.get("id") or user.get("user_id"))
    return str(user)

@router.get("/principal", response_model=PrincipalMetricsResponse)
async def get_principal_dashboard(
    current_user: Any = Depends(require_role(["PRINCIPAL", "ADMIN"])),
    db: AsyncSession = Depends(get_db),
):
    service = AnalyticsService(db)
    return await service.get_principal_metrics()

@router.get("/dean", response_model=DeanMetricsResponse)
async def get_dean_dashboard(
    current_user: Any = Depends(require_role(["DEAN_STUDIES", "ADMIN"])),
    db: AsyncSession = Depends(get_db),
):
    service = AnalyticsService(db)
    return await service.get_dean_metrics()

@router.get("/teacher", response_model=TeacherMetricsResponse)
async def get_teacher_dashboard(
    current_user: Any = Depends(require_role(["TEACHER", "ADMIN"])),
    db: AsyncSession = Depends(get_db),
):
    service = AnalyticsService(db)
    return await service.get_teacher_metrics(_user_id(current_user))

@router.get("/student", response_model=StudentMetricsResponse)
async def get_student_dashboard(
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = AnalyticsService(db)
    return await service.get_student_metrics(_user_id(current_user))


@router.get("/class-performance", response_model=Dict[str, Any])
async def get_class_performance_analytics(
    class_id: Optional[int] = Query(None),
    current_user: Any = Depends(require_role(["DEAN_STUDIES", "PRINCIPAL", "ADMIN"])),
    db: AsyncSession = Depends(get_db),
):
    service = AnalyticsService(db)
    return await service.get_class_performance_analytics(class_id=class_id)
