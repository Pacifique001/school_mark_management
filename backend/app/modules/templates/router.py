from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from .schemas import (
    TemplateResponse,
    TemplateColumnResponse,
    TemplateValidateResponse,
)
from .service import TemplatesService

router = APIRouter(prefix="/templates", tags=["Assessment Templates"])


@router.get("", response_model=List[TemplateResponse])
async def list_templates(db: AsyncSession = Depends(get_db)):
    """List all configured assessment templates with active columns."""
    service = TemplatesService(db)
    return await service.list_templates()


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(template_id: int, db: AsyncSession = Depends(get_db)):
    """Get single assessment template details and columns."""
    service = TemplatesService(db)
    return await service.get_template(template_id)


@router.get("/{template_id}/columns", response_model=List[TemplateColumnResponse])
async def get_template_columns(template_id: int, db: AsyncSession = Depends(get_db)):
    """Get columns for an assessment template."""
    service = TemplatesService(db)
    return await service.get_columns(template_id)


@router.get("/{template_id}/validate", response_model=TemplateValidateResponse)
async def validate_template(template_id: int, db: AsyncSession = Depends(get_db)):
    """Validate assessment template, compute max mark sum, and flag header mismatches."""
    service = TemplatesService(db)
    return await service.validate_template(template_id)
