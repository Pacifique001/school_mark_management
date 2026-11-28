from typing import Dict, List, Optional
import uuid
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError, ConflictError, ForbiddenError
from app.core.audit import log_audit_event
from .schemas import AssessmentCreateRequest, AssessmentStateTransition, ReopenAssessmentRequest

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

class AssessmentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_assessment(self, req: AssessmentCreateRequest, author_id: Optional[str] = None) -> Dict:
        assessment_id = uuid.uuid4()
        insert_stmt = text("""
            INSERT INTO assess.assessments (
                id, class_section_id, assessment_period_id, subject_id,
                template_column_id, name, origin, max_mark, entry_max,
                weight, assessment_date, state, row_version, created_at, updated_at
            ) VALUES (
                :id, :class_id, :period_id, :subject_id,
                :col_id, :name, :origin, :max_mark, :entry_max,
                :weight, :adate, 'NOT_ENTERED', 1, NOW(), NOW()
            )
            RETURNING id, class_section_id, assessment_period_id, subject_id,
                      template_column_id, name, origin, max_mark, entry_max,
                      weight, assessment_date, state, row_version, created_at, updated_at
        """)
        ins_res = await self.db.execute(
            insert_stmt,
            {
                "id": assessment_id,
                "class_id": req.class_section_id,
                "period_id": req.assessment_period_id,
                "subject_id": req.subject_id,
                "col_id": req.template_column_id,
                "name": req.name,
                "origin": req.origin,
                "max_mark": req.max_mark,
                "entry_max": req.entry_max,
                "weight": req.weight,
                "adate": req.assessment_date,
            },
        )
        row = ins_res.mappings().one()

        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) and author_id else author_id,
                action="ASSESSMENT_CREATED",
                resource_type="assess.assessments",
                resource_id=str(assessment_id),
                payload_after={"name": req.name, "max_mark": str(req.max_mark)},
            )

        await self.db.commit()
        return dict(row)

    async def get_assessment(self, assessment_id: uuid.UUID) -> Dict:
        stmt = text("""
            SELECT id, class_section_id, assessment_period_id, subject_id,
                   template_column_id, name, origin, max_mark, entry_max,
                   weight, assessment_date, state, row_version, created_at, updated_at
            FROM assess.assessments
            WHERE id = :id
        """)
        res = await self.db.execute(stmt, {"id": assessment_id})
        row = res.mappings().first()
        if not row:
            raise NotFoundError(f"Assessment '{assessment_id}' not found")
        return dict(row)

    async def list_assessments(
        self,
        class_section_id: uuid.UUID,
        assessment_period_id: uuid.UUID,
        subject_id: Optional[uuid.UUID] = None,
    ) -> List[Dict]:
        query = """
            SELECT a.id, a.class_section_id, a.assessment_period_id, a.subject_id,
                   a.template_column_id, a.name, a.origin, a.max_mark, a.entry_max,
                   a.weight, a.assessment_date, a.state, a.row_version, a.created_at, a.updated_at,
                   s.code AS subject_code, s.name AS subject_name
            FROM assess.assessments a
            JOIN acad.subjects s ON s.id = a.subject_id
            WHERE a.class_section_id = :class_id AND a.assessment_period_id = :period_id
        """
        params = {"class_id": class_section_id, "period_id": assessment_period_id}
        if subject_id:
            query += " AND a.subject_id = :subject_id"
            params["subject_id"] = subject_id
        query += " ORDER BY s.code ASC, a.name ASC"

        res = await self.db.execute(text(query), params)
        return [dict(r) for r in res.mappings().all()]

    async def transition_state(
        self,
        assessment_id: uuid.UUID,
        req: AssessmentStateTransition,
        user_id: str,
        user_roles: List[str],
    ) -> Dict:
        current = await self.get_assessment(assessment_id)
        curr_state = current["state"]
        target_state = req.new_state

        if target_state not in VALID_TRANSITIONS.get(curr_state, []):
            raise ConflictError(
                f"Invalid workflow transition from '{curr_state}' to '{target_state}'"
            )

        # Enforce role scoping on transitions
        if target_state == "SUBMITTED" and "TEACHER" not in user_roles and "ADMIN" not in user_roles:
            raise ForbiddenError("Only teachers or administrators can submit marks")
        if target_state in ("VERIFIED", "RETURNED") and "DEAN_STUDIES" not in user_roles and "ADMIN" not in user_roles:
            raise ForbiddenError("Only the Dean of Studies can verify or return marks")
        if target_state == "APPROVED" and "PRINCIPAL" not in user_roles and "ADMIN" not in user_roles:
            raise ForbiddenError("Only the College Principal can approve marks")
        if target_state == "PUBLISHED" and not any(r in user_roles for r in ("PRINCIPAL", "DEAN_STUDIES", "ADMIN")):
            raise ForbiddenError("Insufficient permissions to publish assessment marks")

        update_stmt = text("""
            UPDATE assess.assessments
            SET state = :state, updated_at = NOW()
            WHERE id = :id
            RETURNING id, class_section_id, assessment_period_id, subject_id,
                      template_column_id, name, origin, max_mark, entry_max,
                      weight, assessment_date, state, row_version, created_at, updated_at
        """)
        res = await self.db.execute(update_stmt, {"id": assessment_id, "state": target_state})
        row = res.mappings().one()

        await log_audit_event(
            self.db,
            user_id=uuid.UUID(user_id) if isinstance(user_id, str) and user_id else user_id,
            action="ASSESSMENT_STATE_CHANGED",
            resource_type="assess.assessments",
            resource_id=str(assessment_id),
            payload_before={"state": curr_state},
            payload_after={"state": target_state, "remarks": req.remarks},
        )
        await self.db.commit()
        return dict(row)

    async def reopen_assessment(
        self,
        assessment_id: uuid.UUID,
        req: ReopenAssessmentRequest,
        authorizer_id: str,
    ) -> Dict:
        """Formal audited reopening path from VERIFIED, APPROVED, or PUBLISHED state back to DRAFT."""
        current = await self.get_assessment(assessment_id)
        if current["state"] not in ("VERIFIED", "APPROVED", "PUBLISHED"):
            raise ConflictError(
                f"Cannot reopen assessment in '{current['state']}' state; reopening only applies to VERIFIED, APPROVED, or PUBLISHED assessments"
            )

        new_version = current["row_version"] + 1
        update_stmt = text("""
            UPDATE assess.assessments
            SET state = 'DRAFT', row_version = :new_version, updated_at = NOW()
            WHERE id = :id
            RETURNING id, class_section_id, assessment_period_id, subject_id,
                      template_column_id, name, origin, max_mark, entry_max,
                      weight, assessment_date, state, row_version, created_at, updated_at
        """)
        res = await self.db.execute(update_stmt, {"id": assessment_id, "new_version": new_version})
        row = res.mappings().one()

        await log_audit_event(
            self.db,
            user_id=uuid.UUID(authorizer_id) if isinstance(authorizer_id, str) and authorizer_id else authorizer_id,
            action="ASSESSMENT_REOPENED",
            resource_type="assess.assessments",
            resource_id=str(assessment_id),
            payload_before={"state": current["state"], "row_version": current["row_version"]},
            payload_after={"state": "DRAFT", "new_version": new_version, "reason": req.reason},
        )
        await self.db.commit()
        return dict(row)
