from typing import List, Dict, Any, Optional
import io
import uuid
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import get_current_user, require_permission, CurrentUser
from .schemas import WorkflowActionRequest, WorkflowReopenRequest, ApprovalRecordResponse
from .service import WorkflowService

router = APIRouter(prefix="/workflow", tags=["Workflow"])

def _user_id_and_roles(user: Any):
    if hasattr(user, "id"):
        return str(user.id), getattr(user, "roles", [])
    if isinstance(user, dict):
        return str(user.get("id") or user.get("user_id")), user.get("roles", [])
    return str(user), []

@router.post("/assessments/{id}/submit", response_model=Dict[str, Any])
async def submit_assessment(
    id: uuid.UUID,
    body: WorkflowActionRequest = WorkflowActionRequest(),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    return await service.transition_assessment(
        assessment_id=id,
        target_state="SUBMITTED",
        user_id=uid,
        user_roles=roles,
        comment=body.comment,
    )

@router.post("/assessments/{id}/return", response_model=Dict[str, Any])
async def return_assessment(
    id: uuid.UUID,
    body: WorkflowActionRequest,
    current_user: Any = Depends(require_permission("marks.verify")),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    return await service.transition_assessment(
        assessment_id=id,
        target_state="RETURNED",
        user_id=uid,
        user_roles=roles,
        comment=body.comment,
    )

@router.post("/assessments/{id}/verify", response_model=Dict[str, Any])
async def verify_assessment(
    id: uuid.UUID,
    body: WorkflowActionRequest = WorkflowActionRequest(),
    current_user: Any = Depends(require_permission("marks.verify")),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    return await service.transition_assessment(
        assessment_id=id,
        target_state="VERIFIED",
        user_id=uid,
        user_roles=roles,
        comment=body.comment,
    )

@router.post("/assessments/{id}/approve", response_model=Dict[str, Any])
async def approve_assessment(
    id: uuid.UUID,
    body: WorkflowActionRequest = WorkflowActionRequest(),
    current_user: Any = Depends(require_permission("results.publish")),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    return await service.transition_assessment(
        assessment_id=id,
        target_state="APPROVED",
        user_id=uid,
        user_roles=roles,
        comment=body.comment,
    )

@router.post("/assessments/{id}/reopen", response_model=Dict[str, Any])
async def reopen_assessment(
    id: uuid.UUID,
    body: WorkflowReopenRequest,
    current_user: Any = Depends(require_permission("results.reopen")),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    return await service.reopen_assessment(
        assessment_id=id,
        reason=body.reason,
        user_id=uid,
        user_roles=roles,
    )

@router.get("/assessments/{id}/history", response_model=List[ApprovalRecordResponse])
async def get_assessment_history(
    id: uuid.UUID,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = WorkflowService(db)
    return await service.get_history(id)

@router.get("/class-teacher/assessments", response_model=Dict[str, Any])
async def get_class_teacher_assessments(
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    return await service.get_class_teacher_assessments(uid, roles)

@router.get("/class-teacher/assessments/{id}/marks", response_model=Dict[str, Any])
async def get_class_teacher_assessment_marks(
    id: uuid.UUID,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    assessment = await service._get_assessment(id)
    await service._verify_class_teacher_access(assessment["class_section_id"], uuid.UUID(uid), roles)
    return await service.get_dos_assessment_marks(assessment_id=id)

@router.post("/assessments/{id}/class-teacher-approve", response_model=Dict[str, Any])
async def class_teacher_approve_assessment(
    id: uuid.UUID,
    body: WorkflowActionRequest = WorkflowActionRequest(),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    return await service.class_teacher_approve(
        assessment_id=id,
        user_id=uid,
        user_roles=roles,
        comment=body.comment,
    )

@router.post("/assessments/{id}/class-teacher-return", response_model=Dict[str, Any])
async def class_teacher_return_assessment(
    id: uuid.UUID,
    body: WorkflowActionRequest,
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    return await service.class_teacher_return(
        assessment_id=id,
        user_id=uid,
        user_roles=roles,
        comment=body.comment or "Returned by Class Teacher for missing/incomplete marks",
    )

@router.get("/dos/assessments", response_model=Dict[str, Any])
async def get_dos_assessments(
    class_id: int | None = None,
    current_user: Any = Depends(require_permission("marks.verify")),
    db: AsyncSession = Depends(get_db),
):
    service = WorkflowService(db)
    return await service.get_dos_assessments(class_id=class_id)

@router.get("/dos/assessments/{id}/marks", response_model=Dict[str, Any])
async def get_dos_assessment_marks(
    id: uuid.UUID,
    current_user: Any = Depends(require_permission("marks.verify")),
    db: AsyncSession = Depends(get_db),
):
    service = WorkflowService(db)
    return await service.get_dos_assessment_marks(assessment_id=id)

@router.post("/assessments/{id}/request-change", response_model=Dict[str, Any])
async def dos_request_change(
    id: uuid.UUID,
    body: WorkflowActionRequest,
    current_user: Any = Depends(require_permission("marks.verify")),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    return await service.dos_request_change(
        assessment_id=id,
        user_id=uid,
        user_roles=roles,
        comment=body.comment or "Change requested by DOS due to student claim / discrepancy",
    )

@router.get("/class-teacher/classes/{class_id}/periodic-report", response_model=Dict[str, Any])
async def get_class_teacher_periodic_report(
    class_id: int,
    term_id: Optional[int] = Query(None),
    period_id: Optional[int] = Query(None),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    return await service.get_class_teacher_periodic_report(
        class_id=class_id,
        user_id=uid,
        user_roles=roles,
        term_id=term_id,
        period_id=period_id,
    )

@router.get("/class-teacher/classes/{class_id}/marks-excel")
async def download_class_teacher_marks_excel(
    class_id: int,
    term_id: Optional[int] = Query(None),
    period_id: Optional[int] = Query(None),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    content, filename = await service.export_class_teacher_marks_excel(
        class_id=class_id,
        user_id=uid,
        user_roles=roles,
        term_id=term_id,
        period_id=period_id,
    )
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

@router.get("/below-half-marks", response_model=Dict[str, Any])
async def get_below_half_marks(
    class_id: Optional[int] = Query(None),
    assessment_type: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: Any = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    uid, roles = _user_id_and_roles(current_user)
    service = WorkflowService(db)
    return await service.get_below_half_marks(
        user_id=uid,
        user_roles=roles,
        class_id=class_id,
        assessment_type=assessment_type,
        search=search,
    )
