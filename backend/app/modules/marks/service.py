from typing import Dict, List, Optional
import uuid
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from ttc_engine.validate import validate_mark, normalise_decimal_string
from app.core.errors import NotFoundError, ConflictError, ValidationError
from app.core.audit import log_audit_event
from .schemas import BatchMarksInput, MarkCellResponse

class MarkService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def save_marks_batch(
        self,
        req: BatchMarksInput,
        author_id: str,
    ) -> List[Dict]:
        # 1. Fetch assessment details & state
        a_stmt = text("""
            SELECT id, state, max_mark, entry_max, class_section_id
            FROM assess.assessments
            WHERE id = :id
        """)
        a_res = await self.db.execute(a_stmt, {"id": req.assessment_id})
        assessment = a_res.mappings().first()
        if not assessment:
            raise NotFoundError(f"Assessment '{req.assessment_id}' not found")

        curr_state = assessment["state"]
        # Trigger / Business rule: Reject writes to locked assessment states unless reopened to DRAFT
        if curr_state in ("SUBMITTED", "UNDER_REVIEW", "VERIFIED", "APPROVED", "PUBLISHED"):
            raise ConflictError(
                f"Cannot edit marks for assessment in '{curr_state}' state. It must be formally reopened to DRAFT."
            )

        max_mark = Decimal(str(assessment["max_mark"]))
        entry_max = Decimal(str(assessment["entry_max"])) if assessment["entry_max"] is not None else None
        effective_max = entry_max if entry_max is not None else max_mark

        saved_cells = []

        # 2. Process each cell
        for cell in req.marks:
            score: Optional[Decimal] = None
            norm_val: Optional[str] = None

            if cell.entered_value is not None and cell.entered_value.strip() != "":
                # Normalise comma decimal e.g. "28,43" -> Decimal("28.43")
                try:
                    dec_val, _ = normalise_decimal_string(cell.entered_value)
                except Exception as e:
                    raise ValidationError(f"Invalid decimal value '{cell.entered_value}': {str(e)}")

                # Validate against max_mark / entry_max
                try:
                    validate_mark(score=dec_val, max_mark=effective_max)
                except ValueError as e:
                    raise ValidationError(str(e))

                # If entry_max is configured (e.g. BIO entered /30, recorded /70), scale to max_mark
                if entry_max is not None and entry_max > 0:
                    scaled = (dec_val / entry_max) * max_mark
                    score = scaled.quantize(Decimal("0.001"))
                else:
                    score = dec_val.quantize(Decimal("0.001"))

                norm_val = str(dec_val)

            # Upsert into assess.marks
            upsert_stmt = text("""
                INSERT INTO assess.marks (
                    assessment_id, enrollment_id, entered_value, score,
                    flag, remarks, created_at, updated_at
                ) VALUES (
                    :aid, :eid, :eval, :score,
                    :flag, :remarks, NOW(), NOW()
                )
                ON CONFLICT (assessment_id, enrollment_id)
                DO UPDATE SET
                    entered_value = EXCLUDED.entered_value,
                    score = EXCLUDED.score,
                    flag = EXCLUDED.flag,
                    remarks = EXCLUDED.remarks,
                    updated_at = NOW()
                RETURNING assessment_id, enrollment_id, entered_value, score,
                          flag, remarks, created_at, updated_at
            """)
            res = await self.db.execute(
                upsert_stmt,
                {
                    "aid": req.assessment_id,
                    "eid": cell.enrollment_id,
                    "eval": norm_val,
                    "score": score,
                    "flag": cell.flag,
                    "remarks": cell.remarks,
                },
            )
            saved_cells.append(dict(res.mappings().one()))

        # 3. If assessment was NOT_ENTERED, advance to DRAFT automatically
        if curr_state == "NOT_ENTERED":
            await self.db.execute(
                text("UPDATE assess.assessments SET state = 'DRAFT', updated_at = NOW() WHERE id = :id"),
                {"id": req.assessment_id},
            )

        # 4. Audit event
        await log_audit_event(
            self.db,
            user_id=uuid.UUID(author_id) if isinstance(author_id, str) and author_id else author_id,
            action="MARKS_BATCH_SAVED",
            resource_type="assess.marks",
            resource_id=str(req.assessment_id),
            payload_after={"count": len(saved_cells)},
        )

        await self.db.commit()
        return saved_cells

    async def get_marks_for_assessment(self, assessment_id: uuid.UUID) -> List[Dict]:
        query = text("""
            SELECT m.assessment_id, m.enrollment_id, m.entered_value, m.score,
                   m.flag, m.remarks, m.created_at, m.updated_at,
                   s.admission_number, CONCAT(s.first_name, ' ', s.last_name) AS student_name,
                   e.roll_number
            FROM assess.marks m
            JOIN acad.enrollments e ON e.id = m.enrollment_id
            JOIN people.students s ON s.id = e.student_id
            WHERE m.assessment_id = :aid
            ORDER BY e.roll_number ASC NULLS LAST, s.last_name ASC
        """)
        res = await self.db.execute(query, {"aid": assessment_id})
        return [dict(r) for r in res.mappings().all()]
