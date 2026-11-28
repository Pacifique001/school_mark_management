from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from .schemas import SchoolSettingsResponse, SchoolSettingsUpdate
from .service import SettingsService

router = APIRouter(prefix="/settings", tags=["System Settings"])


@router.get("", response_model=SchoolSettingsResponse)
async def get_settings(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve school global parameters, switches, and policies."""
    service = SettingsService(db)
    return await service.get_settings()


@router.put("", response_model=SchoolSettingsResponse)
async def update_settings(
    req: SchoolSettingsUpdate,
    current_user: CurrentUser = Depends(require("settings.edit")),
    db: AsyncSession = Depends(get_db),
):
    """Update school settings and policy switches."""
    service = SettingsService(db)
    return await service.update_settings(req.model_dump(), user_id=str(current_user.id))
