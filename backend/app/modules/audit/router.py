from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from app.core.pagination import PageParams, PaginatedResponse
from .schemas import AuditLogResponse
from .service import AuditService

router = APIRouter(prefix="/audit-logs", tags=["Audit Log"])


@router.get("", response_model=PaginatedResponse[AuditLogResponse])
async def list_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    entity: Optional[str] = None,
    current_user: CurrentUser = Depends(require("audit.view")),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve immutable audit trail entries."""
    service = AuditService(db)
    params = PageParams(page=page, page_size=page_size)
    return await service.list_audit_logs(params, entity)
