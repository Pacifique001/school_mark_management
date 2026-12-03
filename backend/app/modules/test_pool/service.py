from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List, Optional, Any
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.audit import log_audit_event
from app.core.errors import NotFoundError, ConflictError, ValidationError
from .schemas import ExtraTestCreate, ExtraTestUpdate, ApplySelectionToReportRequest


class TestPoolService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _resolve_teacher_assignment(self, class_id: int, subject_id: int, user_id: str) -> uuid.UUID:
        # Prefer the current user's own teacher assignment if they teach this class/subject
        ta_id = (
            await self.db.execute(
                text("""
                    SELECT ta.id
                    FROM people.teacher_assignments ta
                    JOIN people.teachers t ON t.id = ta.teacher_id
                    WHERE ta.class_id = :cid AND ta.subject_id = :sid AND t.user_id = :uid
                    LIMIT 1
                """),
                {"cid": class_id, "sid": subject_id, "uid": uuid.UUID(user_id)},
            )
        ).scalar()
        if ta_id:
            return ta_id

        # Fallback: any active teacher assignment for this class + subject (e.g. when DOS/Admin records)
        ta_id = (
            await self.db.execute(
                text("""
                    SELECT id
                    FROM people.teacher_assignments
                    WHERE class_id = :cid AND subject_id = :sid
                    LIMIT 1
                """),
                {"cid": class_id, "sid": subject_id},
            )
        ).scalar()
        if not ta_id:
            raise ValidationError(
                "No teacher assignment found for this class and subject. Assign a teacher first."
            )
        return ta_id

    async def list_extra_tests(
        self,
        class_id: int,
        subject_id: int,
        period_id: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        where_period = "AND a.assessment_period_id = :pid" if period_id is not None else ""
        params: Dict[str, Any] = {"cid": class_id, "sid": subject_id}
        if period_id is not None:
            params["pid"] = period_id

        query = text(f"""
            SELECT a.id,
                   a.class_id,
                   a.subject_id,
                   a.assessment_period_id,
                   a.term_id,
                   a.title,
                   a.assessment_type::text AS assessment_type,
                   a.origin::text AS origin,
                   CAST(a.max_mark AS FLOAT) AS max_mark,
                   a.held_on,
                   a.conducted_at,
                   a.state::text AS state,
                   a.created_at,
                   (
                       SELECT count(*)
                       FROM assess.marks m
                       WHERE m.assessment_id = a.id AND m.score IS NOT NULL
                   ) AS marks_count,
                   (
                       SELECT count(*)
                       FROM people.enrollments e
                       WHERE e.class_id = a.class_id AND e.status = 'ACTIVE'
                   ) AS enrolled_count
            FROM assess.assessments a
            WHERE a.class_id = :cid
              AND a.subject_id = :sid
              AND a.origin = 'TEACHER_ADDED'
              AND a.assessment_type != 'PERIODIC'
              {where_period}
            ORDER BY COALESCE(a.conducted_at, a.created_at) DESC, a.created_at DESC
        """)
        res = await self.db.execute(query, params)
        return [dict(r) for r in res.mappings().all()]

    async def create_extra_test(self, req: ExtraTestCreate, author_id: str) -> Dict[str, Any]:
        p_row = (
            await self.db.execute(
                text("SELECT id, term_id FROM acad.assessment_periods WHERE id = :pid"),
                {"pid": req.period_id},
            )
        ).mappings().first()
        if not p_row:
            raise NotFoundError(f"Assessment period {req.period_id} not found")

        ta_id = await self._resolve_teacher_assignment(req.class_id, req.subject_id, author_id)
        conducted = req.conducted_at or datetime.now(timezone.utc)
        held_on = conducted.date()
        test_id = uuid.uuid4()
        uid = uuid.UUID(author_id)

        ins_stmt = text("""
            INSERT INTO assess.assessments (
                id, origin, assessment_type, title, class_id, term_id,
                assessment_period_id, subject_id, teacher_assignment_id,
                held_on, conducted_at, max_mark, state, created_by
            ) VALUES (
                :id, 'TEACHER_ADDED', CAST(:atype AS assess.assessment_type), :title,
                :cid, :tid, :pid, :sid, :taid,
                :held_on, :conducted_at, :max_mark, 'DRAFT', :uid
            )
            RETURNING id, class_id, subject_id, assessment_period_id, term_id,
                      title, assessment_type::text AS assessment_type, origin::text AS origin,
                      CAST(max_mark AS FLOAT) AS max_mark, held_on, conducted_at,
                      state::text AS state, created_at
        """)
        row = (
            await self.db.execute(
                ins_stmt,
                {
                    "id": test_id,
                    "atype": req.assessment_type,
                    "title": req.title.strip(),
                    "cid": req.class_id,
                    "tid": p_row["term_id"],
                    "pid": req.period_id,
                    "sid": req.subject_id,
                    "taid": ta_id,
                    "held_on": held_on,
                    "conducted_at": conducted,
                    "max_mark": req.max_mark,
                    "uid": uid,
                },
            )
        ).mappings().one()

        enrolled_count = (
            await self.db.execute(
                text("SELECT count(*) FROM people.enrollments WHERE class_id = :cid AND status = 'ACTIVE'"),
                {"cid": req.class_id},
            )
        ).scalar() or 0

        await log_audit_event(
            self.db,
            user_id=uid,
            action="EXTRA_TEST_CREATED",
            resource_type="assess.assessments",
            resource_id=str(test_id),
            payload_after={"title": req.title, "type": req.assessment_type, "max_mark": float(req.max_mark)},
        )

        await self.db.commit()
        out = dict(row)
        out["marks_count"] = 0
        out["enrolled_count"] = enrolled_count
        return out

    async def update_extra_test(
        self, assessment_id: uuid.UUID, req: ExtraTestUpdate, author_id: str
    ) -> Dict[str, Any]:
        existing = (
            await self.db.execute(
                text("""
                    SELECT id, origin::text AS origin, state::text AS state, class_id
                    FROM assess.assessments
                    WHERE id = :aid
                """),
                {"aid": assessment_id},
            )
        ).mappings().first()
        if not existing:
            raise NotFoundError("Quiz/Test not found")
        if existing["origin"] != "TEACHER_ADDED":
            raise ConflictError("Only teacher-recorded quizzes/tests can be edited here")
        if existing["state"] in ("VERIFIED", "APPROVED", "PUBLISHED"):
            raise ConflictError(f"Cannot edit a quiz/test in '{existing['state']}' state")

        sets = []
        params: Dict[str, Any] = {"aid": assessment_id}
        if req.title is not None:
            sets.append("title = :title")
            params["title"] = req.title.strip()
        if req.assessment_type is not None:
            sets.append("assessment_type = CAST(:atype AS assess.assessment_type)")
            params["atype"] = req.assessment_type
        if req.max_mark is not None:
            sets.append("max_mark = :max_mark")
            params["max_mark"] = req.max_mark
        if req.conducted_at is not None:
            sets.append("conducted_at = :conducted_at")
            sets.append("held_on = :held_on")
            params["conducted_at"] = req.conducted_at
            params["held_on"] = req.conducted_at.date()

        if sets:
            await self.db.execute(
                text(f"UPDATE assess.assessments SET {', '.join(sets)} WHERE id = :aid"),
                params,
            )
            await self.db.commit()

        res = (
            await self.db.execute(
                text("""
                    SELECT a.id, a.class_id, a.subject_id, a.assessment_period_id, a.term_id,
                           a.title, a.assessment_type::text AS assessment_type, a.origin::text AS origin,
                           CAST(a.max_mark AS FLOAT) AS max_mark, a.held_on, a.conducted_at,
                           a.state::text AS state, a.created_at,
                           (SELECT count(*) FROM assess.marks m WHERE m.assessment_id = a.id AND m.score IS NOT NULL) AS marks_count,
                           (SELECT count(*) FROM people.enrollments e WHERE e.class_id = a.class_id AND e.status = 'ACTIVE') AS enrolled_count
                    FROM assess.assessments a
                    WHERE a.id = :aid
                """),
                {"aid": assessment_id},
            )
        ).mappings().one()
        return dict(res)

    async def delete_extra_test(self, assessment_id: uuid.UUID, author_id: str) -> Dict[str, str]:
        existing = (
            await self.db.execute(
                text("SELECT id, origin::text AS origin, state::text AS state FROM assess.assessments WHERE id = :aid"),
                {"aid": assessment_id},
            )
        ).mappings().first()
        if not existing:
            raise NotFoundError("Quiz/Test not found")
        if existing["origin"] != "TEACHER_ADDED":
            raise ConflictError("Only teacher-recorded quizzes/tests can be deleted")
        if existing["state"] in ("VERIFIED", "APPROVED", "PUBLISHED"):
            raise ConflictError(f"Cannot delete a quiz/test in '{existing['state']}' state")

        await self.db.execute(
            text("DELETE FROM assess.final_mark_selection_items WHERE assessment_id = :aid"),
            {"aid": assessment_id},
        )
        await self.db.execute(text("DELETE FROM assess.assessments WHERE id = :aid"), {"aid": assessment_id})
        await log_audit_event(
            self.db,
            user_id=uuid.UUID(author_id),
            action="EXTRA_TEST_DELETED",
            resource_type="assess.assessments",
            resource_id=str(assessment_id),
        )
        await self.db.commit()
        return {"status": "deleted", "id": str(assessment_id)}

    async def apply_selection_to_report(
        self, req: ApplySelectionToReportRequest, author_id: str
    ) -> Dict[str, Any]:
        uid = uuid.UUID(author_id)

        # 1. Resolve period & term
        p_row = (
            await self.db.execute(
                text("SELECT id, term_id, label FROM acad.assessment_periods WHERE id = :pid"),
                {"pid": req.period_id},
            )
        ).mappings().first()
        if not p_row:
            raise NotFoundError(f"Assessment period {req.period_id} not found")

        s_row = (
            await self.db.execute(
                text("SELECT id, code, name FROM acad.subjects WHERE id = :sid"),
                {"sid": req.subject_id},
            )
        ).mappings().first()
        if not s_row:
            raise NotFoundError(f"Subject {req.subject_id} not found")

        # 2. Fetch selected quizzes/tests
        a_rows = (
            await self.db.execute(
                text("""
                    SELECT id, CAST(max_mark AS FLOAT) AS max_mark
                    FROM assess.assessments
                    WHERE id = ANY(:aids) AND class_id = :cid AND subject_id = :sid
                """),
                {"aids": req.assessment_ids, "cid": req.class_id, "sid": req.subject_id},
            )
        ).mappings().all()
        if not a_rows:
            raise ValidationError("No matching quizzes/tests found for this class and subject")

        max_by_aid = {str(r["id"]): float(r["max_mark"]) for r in a_rows}

        # 3. Ensure target Period Report assessment exists
        report_row = (
            await self.db.execute(
                text("""
                    SELECT id, title, state::text AS state, CAST(max_mark AS FLOAT) AS max_mark
                    FROM assess.assessments
                    WHERE class_id = :cid AND subject_id = :sid AND assessment_period_id = :pid
                      AND (origin = 'TEMPLATE' OR assessment_type = 'PERIODIC')
                    ORDER BY (origin = 'TEMPLATE') DESC, created_at ASC
                    LIMIT 1
                """),
                {"cid": req.class_id, "sid": req.subject_id, "pid": req.period_id},
            )
        ).mappings().first()

        if report_row:
            if report_row["state"] in ("VERIFIED", "APPROVED", "PUBLISHED"):
                raise ConflictError(
                    f"Period report assessment is already '{report_row['state']}' and cannot be overwritten."
                )
            report_id = report_row["id"]
            report_title = report_row["title"]
            report_max = float(report_row["max_mark"])
        else:
            col_row = (
                await self.db.execute(
                    text("""
                        SELECT tc.id AS template_column_id,
                               COALESCE(tpo.max_mark, tc.max_mark) AS max_mark,
                               tc.entry_max
                        FROM assess.class_templates ct
                        JOIN assess.template_columns tc ON tc.template_id = ct.template_id
                        LEFT JOIN assess.template_period_overrides tpo
                               ON tpo.template_column_id = tc.id AND tpo.assessment_period_id = :pid
                        WHERE ct.class_id = :cid AND tc.subject_id = :sid
                        LIMIT 1
                    """),
                    {"cid": req.class_id, "sid": req.subject_id, "pid": req.period_id},
                )
            ).mappings().first()

            report_id = uuid.uuid4()
            report_title = f"{s_row['code']} — {p_row['label']}"
            report_max_dec = Decimal(str(col_row["max_mark"])) if col_row else Decimal("100.00")
            report_max = float(report_max_dec)

            if col_row:
                await self.db.execute(
                    text("""
                        INSERT INTO assess.assessments (
                            id, origin, assessment_type, title, class_id, term_id,
                            assessment_period_id, template_column_id, subject_id,
                            max_mark, entry_max, state, created_by
                        ) VALUES (
                            :id, 'TEMPLATE', 'PERIODIC', :title, :cid, :tid,
                            :pid, :tcid, :sid, :max_mark, :entry_max, 'DRAFT', :uid
                        )
                    """),
                    {
                        "id": report_id,
                        "title": report_title,
                        "cid": req.class_id,
                        "tid": p_row["term_id"],
                        "pid": req.period_id,
                        "tcid": col_row["template_column_id"],
                        "sid": req.subject_id,
                        "max_mark": report_max_dec,
                        "entry_max": col_row["entry_max"],
                        "uid": uid,
                    },
                )
            else:
                ta_id = await self._resolve_teacher_assignment(req.class_id, req.subject_id, author_id)
                await self.db.execute(
                    text("""
                        INSERT INTO assess.assessments (
                            id, origin, assessment_type, title, class_id, term_id,
                            assessment_period_id, subject_id, teacher_assignment_id,
                            max_mark, state, created_by
                        ) VALUES (
                            :id, 'TEACHER_ADDED', 'PERIODIC', :title, :cid, :tid,
                            :pid, :sid, :taid, :max_mark, 'DRAFT', :uid
                        )
                    """),
                    {
                        "id": report_id,
                        "title": report_title,
                        "cid": req.class_id,
                        "tid": p_row["term_id"],
                        "pid": req.period_id,
                        "sid": req.subject_id,
                        "taid": ta_id,
                        "max_mark": report_max_dec,
                        "uid": uid,
                    },
                )

        # 4. Fetch enrolled students and their marks across selected quizzes
        enrollments = (
            await self.db.execute(
                text("""
                    SELECT id AS enrollment_id
                    FROM people.enrollments
                    WHERE class_id = :cid AND status = 'ACTIVE'
                """),
                {"cid": req.class_id},
            )
        ).mappings().all()

        mark_rows = (
            await self.db.execute(
                text("""
                    SELECT m.enrollment_id, m.assessment_id,
                           CAST(m.score AS FLOAT) AS score,
                           m.flag::text AS flag
                    FROM assess.marks m
                    WHERE m.assessment_id = ANY(:aids)
                """),
                {"aids": req.assessment_ids},
            )
        ).mappings().all()

        marks_by_enr: Dict[str, List[Dict[str, Any]]] = {}
        for mr in mark_rows:
            eid = str(mr["enrollment_id"])
            marks_by_enr.setdefault(eid, []).append(dict(mr))

        updated_count = 0
        for enr in enrollments:
            eid = enr["enrollment_id"]
            entries = marks_by_enr.get(str(eid), [])
            valid = [
                e for e in entries
                if e["score"] is not None and e["flag"] not in ("EXCUSED", "EXEMPT")
            ]
            if not valid:
                continue

            pcts = []
            raw_sum = 0.0
            max_sum = 0.0
            for v in valid:
                aid_str = str(v["assessment_id"])
                mmax = max_by_aid.get(aid_str, 100.0) or 100.0
                pct = (float(v["score"]) / mmax) * 100.0
                pcts.append((aid_str, pct))
                raw_sum += float(v["score"])
                max_sum += mmax

            if req.method == "SINGLE":
                avg_pct = pcts[0][1]
            elif req.method == "BEST_N":
                n = req.best_n or 2
                top_pcts = sorted((p for _, p in pcts), reverse=True)[:n]
                avg_pct = sum(top_pcts) / len(top_pcts)
            elif req.method == "WEIGHTED" and req.weights:
                w_total = 0.0
                w_sum = 0.0
                for aid_str, p in pcts:
                    w = float(req.weights.get(aid_str, 1.0))
                    w_sum += p * w
                    w_total += w
                avg_pct = (w_sum / w_total) if w_total > 0 else (sum(p for _, p in pcts) / len(pcts))
            elif req.method == "SUM":
                avg_pct = (raw_sum / max_sum * 100.0) if max_sum > 0 else 0.0
            else:
                avg_pct = sum(p for _, p in pcts) / len(pcts)

            computed_score = round((avg_pct / 100.0) * report_max, 2)
            computed_dec = Decimal(str(computed_score)).quantize(Decimal("0.001"))

            await self.db.execute(
                text("""
                    INSERT INTO assess.marks (
                        assessment_id, enrollment_id, entered_value, score,
                        flag, comment, entered_by, updated_at
                    ) VALUES (
                        :aid, :eid, :eval, :score,
                        'PRESENT', :comment, :uid, NOW()
                    )
                    ON CONFLICT (assessment_id, enrollment_id)
                    DO UPDATE SET
                        entered_value = EXCLUDED.entered_value,
                        score = EXCLUDED.score,
                        flag = 'PRESENT',
                        comment = EXCLUDED.comment,
                        entered_by = EXCLUDED.entered_by,
                        updated_at = NOW()
                """),
                {
                    "aid": report_id,
                    "eid": eid,
                    "eval": computed_dec,
                    "score": computed_dec,
                    "comment": f"Computed via {req.method} from {len(valid)} quiz/test(s)",
                    "uid": uid,
                },
            )
            updated_count += 1

        # 5. Update report state (DRAFT or SUBMITTED to DOS)
        new_state = "SUBMITTED" if req.submit_to_dos else "DRAFT"
        if req.submit_to_dos:
            await self.db.execute(
                text("""
                    UPDATE assess.assessments
                    SET state = 'SUBMITTED', submitted_at = NOW(), row_version = row_version + 1
                    WHERE id = :rid
                """),
                {"rid": report_id},
            )
        else:
            await self.db.execute(
                text("UPDATE assess.assessments SET state = 'DRAFT' WHERE id = :rid AND state = 'NOT_ENTERED'"),
                {"rid": report_id},
            )

        # 6. Persist audit trail in final_mark_selections & final_mark_selection_items
        ta_id = await self._resolve_teacher_assignment(req.class_id, req.subject_id, author_id)
        sel_id = (
            await self.db.execute(
                text("""
                    INSERT INTO assess.final_mark_selections (
                        class_id, term_id, subject_id, teacher_assignment_id,
                        method, best_n, contributes_max, state, submitted_at
                    ) VALUES (
                        :cid, :tid, :sid, :taid,
                        CAST(:method AS assess.selection_method), :best_n, :cmax,
                        CAST(:sstate AS assess.workflow_state),
                        CASE WHEN :submit THEN NOW() ELSE NULL END
                    )
                    ON CONFLICT (class_id, term_id, subject_id)
                    DO UPDATE SET
                        teacher_assignment_id = EXCLUDED.teacher_assignment_id,
                        method = EXCLUDED.method,
                        best_n = EXCLUDED.best_n,
                        contributes_max = EXCLUDED.contributes_max,
                        state = EXCLUDED.state,
                        submitted_at = COALESCE(EXCLUDED.submitted_at, assess.final_mark_selections.submitted_at),
                        row_version = assess.final_mark_selections.row_version + 1
                    RETURNING id
                """),
                {
                    "cid": req.class_id,
                    "tid": p_row["term_id"],
                    "sid": req.subject_id,
                    "taid": ta_id,
                    "method": req.method,
                    "best_n": req.best_n if req.method == "BEST_N" else None,
                    "cmax": Decimal(str(report_max)),
                    "sstate": new_state,
                    "submit": req.submit_to_dos,
                },
            )
        ).scalar_one()

        await self.db.execute(
            text("DELETE FROM assess.final_mark_selection_items WHERE selection_id = :sel_id"),
            {"sel_id": sel_id},
        )
        for aid in req.assessment_ids:
            w = None
            if req.weights and str(aid) in req.weights:
                w = Decimal(str(req.weights[str(aid)]))
            await self.db.execute(
                text("""
                    INSERT INTO assess.final_mark_selection_items (selection_id, assessment_id, weight)
                    VALUES (:sel_id, :aid, :w)
                    ON CONFLICT (selection_id, assessment_id) DO NOTHING
                """),
                {"sel_id": sel_id, "aid": aid, "w": w},
            )

        await log_audit_event(
            self.db,
            user_id=uid,
            action="SELECTION_APPLIED_TO_REPORT",
            resource_type="assess.assessments",
            resource_id=str(report_id),
            payload_after={
                "period_id": req.period_id,
                "method": req.method,
                "quizzes_used": len(req.assessment_ids),
                "students_updated": updated_count,
                "submit_to_dos": req.submit_to_dos,
            },
        )

        await self.db.commit()
        return {
            "report_assessment_id": report_id,
            "report_title": report_title,
            "report_max_mark": report_max,
            "report_state": new_state,
            "students_updated": updated_count,
            "quizzes_used": len(req.assessment_ids),
            "method": req.method,
        }
