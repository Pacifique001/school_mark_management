from typing import Dict, List, Optional
import uuid
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from ttc_engine.selection import apply_selection
from ttc_engine.models import (
    AssessmentScoreItem,
    SelectionMethod,
)
from app.core.errors import NotFoundError, ConflictError, ValidationError, ForbiddenError
from app.core.audit import log_audit_event
from .schemas import (
    FinalMarkSelectionCreate,
    SelectionPreviewResponse,
    SelectionStudentPreview,
)

class SelectionService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_or_update_selection(
        self,
        req: FinalMarkSelectionCreate,
        author_id: str,
    ) -> Dict:
        # 1. Check existing selection for (class_section_id, subject_id, term_id)
        chk_stmt = text("""
            SELECT id, state FROM assess.final_mark_selections
            WHERE class_section_id = :class_id AND subject_id = :subject_id AND term_id = :term_id
        """)
        res = await self.db.execute(
            chk_stmt,
            {"class_id": req.class_section_id, "subject_id": req.subject_id, "term_id": req.term_id},
        )
        existing = res.mappings().first()

        if existing:
            selection_id = existing["id"]
            if existing["state"] in ("VERIFIED", "APPROVED"):
                raise ConflictError("Cannot modify a VERIFIED or APPROVED selection. Formal reopen is required.")
            # Update header
            upd_stmt = text("""
                UPDATE assess.final_mark_selections
                SET method = :method, best_n_count = :best_n, contributes_max = :contributes_max,
                    justification = :justification, updated_at = NOW()
                WHERE id = :id
            """)
            await self.db.execute(
                upd_stmt,
                {
                    "id": selection_id,
                    "method": req.method,
                    "best_n": req.best_n_count,
                    "contributes_max": req.contributes_max,
                    "justification": req.justification,
                },
            )
            # Delete old items to overwrite
            await self.db.execute(
                text("DELETE FROM assess.selection_items WHERE selection_id = :sid"),
                {"sid": selection_id},
            )
        else:
            selection_id = uuid.uuid4()
            ins_stmt = text("""
                INSERT INTO assess.final_mark_selections (
                    id, class_section_id, subject_id, term_id, method,
                    best_n_count, contributes_max, justification, state,
                    created_at, updated_at
                ) VALUES (
                    :id, :class_id, :subject_id, :term_id, :method,
                    :best_n, :contributes_max, :justification, 'DRAFT',
                    NOW(), NOW()
                )
            """)
            await self.db.execute(
                ins_stmt,
                {
                    "id": selection_id,
                    "class_id": req.class_section_id,
                    "subject_id": req.subject_id,
                    "term_id": req.term_id,
                    "method": req.method,
                    "best_n": req.best_n_count,
                    "contributes_max": req.contributes_max,
                    "justification": req.justification,
                },
            )

        # 2. Insert items
        for item in req.items:
            item_id = uuid.uuid4()
            ins_item = text("""
                INSERT INTO assess.selection_items (
                    id, selection_id, assessment_id, weight, sequence_order
                ) VALUES (
                    :id, :sid, :aid, :weight, :seq
                )
            """)
            await self.db.execute(
                ins_item,
                {
                    "id": item_id,
                    "sid": selection_id,
                    "aid": item.assessment_id,
                    "weight": item.weight,
                    "seq": item.sequence_order,
                },
            )

        await log_audit_event(
            self.db,
            user_id=uuid.UUID(author_id) if author_id else None,
            action="SELECTION_SAVED",
            resource_type="assess.final_mark_selections",
            resource_id=str(selection_id),
            payload_after={"method": req.method, "item_count": len(req.items)},
        )

        await self.db.commit()
        return await self.get_selection(selection_id)

    async def get_selection(self, selection_id: uuid.UUID) -> Dict:
        stmt = text("""
            SELECT id, class_section_id, subject_id, term_id, method,
                   best_n_count, contributes_max, justification, state,
                   created_at, updated_at
            FROM assess.final_mark_selections
            WHERE id = :id
        """)
        res = await self.db.execute(stmt, {"id": selection_id})
        sel = res.mappings().first()
        if not sel:
            raise NotFoundError(f"Selection '{selection_id}' not found")

        # Fetch items
        items_stmt = text("""
            SELECT si.id, si.selection_id, si.assessment_id, si.weight, si.sequence_order,
                   a.name AS assessment_name, a.max_mark AS assessment_max, a.state AS assessment_state
            FROM assess.selection_items si
            JOIN assess.assessments a ON a.id = si.assessment_id
            WHERE si.selection_id = :sid
            ORDER BY si.sequence_order ASC
        """)
        items_res = await self.db.execute(items_stmt, {"sid": selection_id})
        items = [dict(r) for r in items_res.mappings().all()]

        result = dict(sel)
        result["items"] = items
        return result

    async def get_selection_by_class_subject(
        self,
        class_section_id: uuid.UUID,
        subject_id: uuid.UUID,
        term_id: uuid.UUID,
    ) -> Optional[Dict]:
        stmt = text("""
            SELECT id FROM assess.final_mark_selections
            WHERE class_section_id = :class_id AND subject_id = :subject_id AND term_id = :term_id
        """)
        res = await self.db.execute(
            stmt,
            {"class_id": class_section_id, "subject_id": subject_id, "term_id": term_id},
        )
        row = res.mappings().first()
        if not row:
            return None
        return await self.get_selection(row["id"])

    async def transition_state(
        self,
        selection_id: uuid.UUID,
        target_state: str,
        user_id: str,
        user_roles: List[str],
    ) -> Dict:
        selection = await self.get_selection(selection_id)
        curr_state = selection["state"]

        if target_state == "SUBMITTED":
            if curr_state != "DRAFT":
                raise ConflictError(f"Cannot submit selection from '{curr_state}' state")
            if not selection["items"]:
                raise ValidationError("Cannot submit selection with no assessment items")

        elif target_state == "VERIFIED":
            if curr_state not in ("SUBMITTED", "UNDER_REVIEW"):
                raise ConflictError(f"Cannot verify selection from '{curr_state}' state")
            if "DEAN_STUDIES" not in user_roles and "ADMIN" not in user_roles:
                raise ForbiddenError("Only the Dean of Studies can verify mark selections")

            # DB Trigger / Integrity rule enforcement:
            # All selected items must be VERIFIED before the selection itself can be verified!
            for item in selection["items"]:
                if item["assessment_state"] != "VERIFIED":
                    raise ConflictError(
                        f"Cannot verify selection: Assessment '{item['assessment_name']}' is currently in '{item['assessment_state']}' state (must be VERIFIED)."
                    )

        upd = text("""
            UPDATE assess.final_mark_selections
            SET state = :state, updated_at = NOW()
            WHERE id = :id
            RETURNING id, state, updated_at
        """)
        await self.db.execute(upd, {"id": selection_id, "state": target_state})

        await log_audit_event(
            self.db,
            user_id=uuid.UUID(user_id) if user_id else None,
            action="SELECTION_STATE_CHANGED",
            resource_type="assess.final_mark_selections",
            resource_id=str(selection_id),
            payload_before={"state": curr_state},
            payload_after={"state": target_state},
        )

        await self.db.commit()
        return await self.get_selection(selection_id)

    async def preview_selection(self, selection_id: uuid.UUID) -> SelectionPreviewResponse:
        """Runs the deterministic calculation engine to simulate selection outcome for all enrolled students."""
        selection = await self.get_selection(selection_id)
        method = SelectionMethod(selection["method"])
        contributes_max = Decimal(str(selection["contributes_max"]))
        best_n_count = selection["best_n_count"]

        # 1. Fetch class students
        students_query = text("""
            SELECT e.id AS enrollment_id, s.admission_number,
                   CONCAT(s.first_name, ' ', s.last_name) AS student_name, e.roll_number
            FROM acad.enrollments e
            JOIN people.students s ON s.id = e.student_id
            WHERE e.class_section_id = :class_id
            ORDER BY e.roll_number ASC NULLS LAST, s.last_name ASC
        """)
        s_res = await self.db.execute(students_query, {"class_id": selection["class_section_id"]})
        students = s_res.mappings().all()

        # 2. Fetch marks for all items in selection
        item_assessment_ids = [item["assessment_id"] for item in selection["items"]]
        if not item_assessment_ids:
            return SelectionPreviewResponse(
                selection_id=selection_id,
                method=selection["method"],
                contributes_max=contributes_max,
                students=[],
            )

        marks_query = text("""
            SELECT m.enrollment_id, m.assessment_id, m.score, m.flag,
                   a.name AS assessment_name, a.max_mark
            FROM assess.marks m
            JOIN assess.assessments a ON a.id = m.assessment_id
            WHERE m.assessment_id = ANY(:aids)
        """)
        m_res = await self.db.execute(marks_query, {"aids": item_assessment_ids})
        all_marks = m_res.mappings().all()

        # Map by enrollment_id -> list of AssessmentScoreItem
        student_items_map: Dict[uuid.UUID, List[AssessmentScoreItem]] = {}
        for r in all_marks:
            eid = r["enrollment_id"]
            if eid not in student_items_map:
                student_items_map[eid] = []

            # Find item weight
            matched_item = next(it for it in selection["items"] if it["assessment_id"] == r["assessment_id"])
            weight = Decimal(str(matched_item["weight"]))
            max_m = Decimal(str(r["max_mark"]))
            score_dec = Decimal(str(r["score"])) if r["score"] is not None else Decimal("0")

            student_items_map[eid].append(
                AssessmentScoreItem(
                    assessment_id=str(r["assessment_id"]),
                    title=r["assessment_name"],
                    score=score_dec,
                    max_mark=max_m,
                    weight=weight,
                )
            )

        # 3. Compute using pure engine
        preview_students = []
        for s in students:
            eid = s["enrollment_id"]
            avail_items = student_items_map.get(eid, [])
            if not avail_items:
                preview_students.append(
                    SelectionStudentPreview(
                        enrollment_id=eid,
                        student_name=s["student_name"],
                        admission_number=s["admission_number"],
                        computed_score=None,
                        contributes_max=contributes_max,
                        percentage=None,
                        contributing_item_names=[],
                    )
                )
                continue

            res = apply_selection(
                subject_code="CA",
                chosen=avail_items,
                method=method,
                contributes_max=contributes_max,
                best_n_count=best_n_count,
            )

            preview_students.append(
                SelectionStudentPreview(
                    enrollment_id=eid,
                    student_name=s["student_name"],
                    admission_number=s["admission_number"],
                    computed_score=res.final_score,
                    contributes_max=res.contributes_max,
                    percentage=res.percentage,
                    contributing_item_names=[it.title for it in avail_items],
                )
            )

        return SelectionPreviewResponse(
            selection_id=selection_id,
            method=selection["method"],
            contributes_max=contributes_max,
            students=preview_students,
        )
