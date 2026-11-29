from typing import Dict, List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError, ConflictError, ForbiddenError
from app.core.audit import log_audit_event
from .schemas import WorkflowActionRequest, WorkflowReopenRequest

VALID_TRANSITIONS = {
    "NOT_ENTERED": ["DRAFT"],
    "DRAFT": ["SUBMITTED"],
    "SUBMITTED": ["UNDER_REVIEW", "RETURNED", "VERIFIED"],
    "UNDER_REVIEW": ["RETURNED", "VERIFIED"],
    "RETURNED": ["DRAFT"],
    "VERIFIED": ["APPROVED", "PUBLISHED"],
    "APPROVED": ["PUBLISHED"],
    "PUBLISHED": [],
}

class WorkflowService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _get_assessment(self, assessment_id: uuid.UUID) -> Dict:
        stmt = text("""
            SELECT id, class_section_id, subject_id, name, state, row_version
            FROM assess.assessments
            WHERE id = :id
        """)
        res = await self.db.execute(stmt, {"id": assessment_id})
        row = res.mappings().first()
        if not row:
            raise NotFoundError(f"Assessment '{assessment_id}' not found")
        return dict(row)

    async def _record_approval(
        self,
        assessment_id: uuid.UUID,
        from_state: str,
        to_state: str,
        user_id: uuid.UUID,
        comment: Optional[str] = None,
    ):
        stmt = text("""
            INSERT INTO assess.approvals (
                assessment_id, from_state, to_state, changed_by, comment, created_at
            ) VALUES (
                :aid, :from_s, :to_s, :uid, :comment, NOW()
            )
        """)
        await self.db.execute(
            stmt,
            {
                "aid": assessment_id,
                "from_s": from_state,
                "to_s": to_state,
                "uid": user_id,
                "comment": comment,
            },
        )

    async def transition_assessment(
        self,
        assessment_id: uuid.UUID,
        target_state: str,
        user_id: str,
        user_roles: List[str],
        comment: Optional[str] = None,
    ) -> Dict:
        current = await self._get_assessment(assessment_id)
        curr_state = current["state"]

        if target_state not in VALID_TRANSITIONS.get(curr_state, []):
            raise ConflictError(
                f"Invalid workflow transition from '{curr_state}' to '{target_state}'"
            )

        # Enforce role scoping
        if target_state == "SUBMITTED" and not any(r in user_roles for r in ("TEACHER", "ADMIN")):
            raise ForbiddenError("Only teachers or administrators can submit marks")
        if target_state in ("VERIFIED", "RETURNED") and not any(r in user_roles for r in ("DEAN_STUDIES", "ADMIN")):
            raise ForbiddenError("Only Dean of Studies can verify or return marks")
        if target_state == "APPROVED" and not any(r in user_roles for r in ("PRINCIPAL", "ADMIN")):
            raise ForbiddenError("Only Principal can approve marks")
        if target_state == "PUBLISHED" and not any(r in user_roles for r in ("PRINCIPAL", "DEAN_STUDIES", "ADMIN")):
            raise ForbiddenError("Insufficient permission to publish assessment marks")

        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id

        # Update assessment state
        update_stmt = text("""
            UPDATE assess.assessments
            SET state = :state, updated_at = NOW()
            WHERE id = :id
            RETURNING id, name, state, row_version
        """)
        res = await self.db.execute(update_stmt, {"id": assessment_id, "state": target_state})
        row = res.mappings().one()

        # Record approval transition
        await self._record_approval(assessment_id, curr_state, target_state, uid, comment)

        # Audit log
        await log_audit_event(
            self.db,
            user_id=uid,
            action=f"WORKFLOW_ASSESSMENT_{target_state}",
            resource_type="assess.assessments",
            resource_id=str(assessment_id),
            payload_before={"state": curr_state},
            payload_after={"state": target_state, "comment": comment},
        )

        await self.db.commit()
        return dict(row)

    async def reopen_assessment(
        self,
        assessment_id: uuid.UUID,
        reason: str,
        user_id: str,
        user_roles: List[str],
    ) -> Dict:
        if not any(r in user_roles for r in ("PRINCIPAL", "DEAN_STUDIES", "ADMIN")):
            raise ForbiddenError("Only Principal, Dean of Studies, or Admin can authorize reopening marks")

        current = await self._get_assessment(assessment_id)
        if current["state"] not in ("VERIFIED", "APPROVED", "PUBLISHED"):
            raise ConflictError(
                f"Cannot reopen assessment in '{current['state']}' state; must be VERIFIED, APPROVED, or PUBLISHED"
            )

        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        new_version = current["row_version"] + 1

        update_stmt = text("""
            UPDATE assess.assessments
            SET state = 'DRAFT', row_version = :version, updated_at = NOW()
            WHERE id = :id
            RETURNING id, name, state, row_version
        """)
        res = await self.db.execute(update_stmt, {"id": assessment_id, "version": new_version})
        row = res.mappings().one()

        await self._record_approval(assessment_id, current["state"], "DRAFT", uid, f"REOPEN: {reason}")

        await log_audit_event(
            self.db,
            user_id=uid,
            action="WORKFLOW_ASSESSMENT_REOPENED",
            resource_type="assess.assessments",
            resource_id=str(assessment_id),
            payload_before={"state": current["state"], "row_version": current["row_version"]},
            payload_after={"state": "DRAFT", "row_version": new_version, "reason": reason},
        )

        await self.db.commit()
        return dict(row)

    async def get_history(self, assessment_id: uuid.UUID) -> List[Dict]:
        stmt = text("""
            SELECT a.id, a.assessment_id, a.class_id, a.from_state, a.to_state,
                   a.changed_by, u.full_name AS changer_name, a.comment, a.created_at
            FROM assess.approvals a
            JOIN iam.users u ON u.id = a.changed_by
            WHERE a.assessment_id = :aid
            ORDER BY a.created_at DESC
        """)
        res = await self.db.execute(stmt, {"aid": assessment_id})
        return [dict(r) for r in res.mappings().all()]
