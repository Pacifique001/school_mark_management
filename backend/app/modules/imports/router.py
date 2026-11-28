from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, require
from .schemas import RosterImportRequest, RosterImportReport
from .service import ImportService

router = APIRouter(prefix="/imports", tags=["Imports"])

@router.post("/roster", response_model=RosterImportReport, status_code=status.HTTP_200_OK)
async def import_roster(
    req: RosterImportRequest,
    current_user: CurrentUser = Depends(require("students.manage")),
    db: AsyncSession = Depends(get_db),
):
    service = ImportService(db)
    return await service.import_roster(req, author_id=str(current_user.id))
