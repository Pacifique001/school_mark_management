from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, require, require_any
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


@router.get("/students-template")
async def download_students_excel_template(
    current_user: CurrentUser = Depends(require_any(["students.manage", "teachers.assign"])),
):
    content = ImportService.build_excel_template()
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=ttc_save_student_roster_template.xlsx"},
    )


@router.post("/students-excel", response_model=Dict[str, Any], status_code=status.HTTP_200_OK)
async def import_students_excel(
    file: UploadFile = File(...),
    class_id: Optional[int] = Form(None),
    current_user: CurrentUser = Depends(require_any(["students.manage", "teachers.assign"])),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    service = ImportService(db)
    return await service.import_students_file(
        filename=file.filename or "roster.xlsx",
        content=content,
        class_id=class_id,
        author_id=str(current_user.id),
    )
