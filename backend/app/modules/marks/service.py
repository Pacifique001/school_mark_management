from typing import Dict, List, Optional, Any
import uuid
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from ttc_engine.validate import validate_mark, normalise_decimal_string
from app.core.errors import NotFoundError, ConflictError, ValidationError
from app.core.audit import log_audit_event
from .schemas import BatchMarksInput


class MarkService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_marks_grid(
        self,
        class_id: int,
        subject_id: int,
        period_id: int,
        assessment_id: Optional[uuid.UUID] = None,
    ) -> Dict[str, Any]:
        # Resolve period and term
        p_row = (
            await self.db.execute(
                text("SELECT id, term_id, kind::text AS kind, label FROM acad.assessment_periods WHERE id = :pid"),
                {"pid": period_id},
            )
        ).mappings().first()
        if not p_row:
            raise NotFoundError(f"Assessment period {period_id} not found")

        # Resolve class & subject labels
        c_row = (
            await self.db.execute(
                text("SELECT id, display_name FROM acad.classes WHERE id = :cid"),
                {"cid": class_id},
            )
        ).mappings().first()
        s_row = (
            await self.db.execute(
                text("SELECT id, code, name FROM acad.subjects WHERE id = :sid"),
                {"sid": subject_id},
            )
        ).mappings().first()
        if not c_row or not s_row:
            raise NotFoundError("Class or Subject not found")

        # Find existing assessment (either specific assessment_id or main period report assessment)
        if assessment_id is not None:
            a_row = (
                await self.db.execute(
                    text("""
                        SELECT id, title, state::text AS state,
                               CAST(max_mark AS FLOAT) AS max_mark,
                               CAST(entry_max AS FLOAT) AS entry_max
                        FROM assess.assessments
                        WHERE id = :aid AND class_id = :cid AND subject_id = :sid
                        LIMIT 1
                    """),
                    {"aid": assessment_id, "cid": class_id, "sid": subject_id},
                )
            ).mappings().first()
            if not a_row:
                raise NotFoundError(f"Assessment {assessment_id} not found for this class and subject")
        else:
            a_row = (
                await self.db.execute(
                    text("""
                        SELECT id, title, state::text AS state,
                               CAST(max_mark AS FLOAT) AS max_mark,
                               CAST(entry_max AS FLOAT) AS entry_max
                        FROM assess.assessments
                        WHERE class_id = :cid AND subject_id = :sid AND assessment_period_id = :pid
                          AND (origin = 'TEMPLATE' OR assessment_type = 'PERIODIC')
                        ORDER BY (origin = 'TEMPLATE') DESC, created_at ASC
                        LIMIT 1
                    """),
                    {"cid": class_id, "sid": subject_id, "pid": period_id},
                )
            ).mappings().first()

        if not a_row:
            # Resolve template column max_mark if available, else default 100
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
                    {"cid": class_id, "sid": subject_id, "pid": period_id},
                )
            ).mappings().first()

            new_aid = uuid.uuid4()
            title = f"{s_row['code']} — {p_row['label']}"
            max_mark = col_row["max_mark"] if col_row else Decimal("100.00")
            entry_max = col_row["entry_max"] if col_row else None
            tc_id = col_row["template_column_id"] if col_row else None

            if tc_id is not None:
                await self.db.execute(
                    text("""
                        INSERT INTO assess.assessments (
                            id, origin, assessment_type, title, class_id, term_id,
                            assessment_period_id, template_column_id, subject_id,
                            max_mark, entry_max, state
                        ) VALUES (
                            :id, 'TEMPLATE', 'PERIODIC', :title, :cid, :tid,
                            :pid, :tcid, :sid, :max_mark, :entry_max, 'DRAFT'
                        )
                    """),
                    {
                        "id": new_aid,
                        "title": title,
                        "cid": class_id,
                        "tid": p_row["term_id"],
                        "pid": period_id,
                        "tcid": tc_id,
                        "sid": subject_id,
                        "max_mark": max_mark,
                        "entry_max": entry_max,
                    },
                )
            else:
                # Find any teacher assignment for this class/subject or create TEACHER_ADDED
                ta_id = (
                    await self.db.execute(
                        text("SELECT id FROM people.teacher_assignments WHERE class_id = :cid AND subject_id = :sid LIMIT 1"),
                        {"cid": class_id, "sid": subject_id},
                    )
                ).scalar()
                if ta_id:
                    await self.db.execute(
                        text("""
                            INSERT INTO assess.assessments (
                                id, origin, assessment_type, title, class_id, term_id,
                                assessment_period_id, subject_id, teacher_assignment_id,
                                max_mark, entry_max, state
                            ) VALUES (
                                :id, 'TEACHER_ADDED', 'PERIODIC', :title, :cid, :tid,
                                :pid, :sid, :taid, :max_mark, :entry_max, 'DRAFT'
                            )
                        """),
                        {
                            "id": new_aid,
                            "title": title,
                            "cid": class_id,
                            "tid": p_row["term_id"],
                            "pid": period_id,
                            "sid": subject_id,
                            "taid": ta_id,
                            "max_mark": max_mark,
                            "entry_max": entry_max,
                        },
                    )
                else:
                    return {
                        "assessment_id": None,
                        "title": title,
                        "state": "NOT_ENTERED",
                        "max_mark": float(max_mark),
                        "entry_max": float(entry_max) if entry_max else None,
                        "students": [],
                    }
            await self.db.commit()
            a_row = {
                "id": new_aid,
                "title": title,
                "state": "DRAFT",
                "max_mark": float(max_mark),
                "entry_max": float(entry_max) if entry_max else None,
            }

        # Fetch enrolled students in class_id left-joined with marks
        students = (
            await self.db.execute(
                text("""
                    SELECT e.id AS enrollment_id, s.id AS student_id,
                           s.admission_no, s.full_name,
                           CAST(m.entered_value AS TEXT) AS entered_value,
                           CAST(m.score AS FLOAT) AS score,
                           COALESCE(m.flag::text, 'PRESENT') AS flag,
                           m.comment
                    FROM people.enrollments e
                    JOIN people.students s ON s.id = e.student_id
                    LEFT JOIN assess.marks m
                           ON m.enrollment_id = e.id AND m.assessment_id = :aid
                    WHERE e.class_id = :cid AND e.status = 'ACTIVE'
                    ORDER BY s.full_name ASC
                """),
                {"cid": class_id, "aid": a_row["id"]},
            )
        ).mappings().all()

        return {
            "assessment_id": str(a_row["id"]),
            "title": a_row["title"],
            "state": a_row["state"],
            "max_mark": a_row["max_mark"],
            "entry_max": a_row["entry_max"],
            "students": [dict(r) for r in students],
        }

    async def save_marks_batch(
        self,
        req: BatchMarksInput,
        author_id: str,
    ) -> List[Dict]:
        a_stmt = text("""
            SELECT id, state::text AS state, max_mark, entry_max, class_id
            FROM assess.assessments
            WHERE id = :id
        """)
        a_res = await self.db.execute(a_stmt, {"id": req.assessment_id})
        assessment = a_res.mappings().first()
        if not assessment:
            raise NotFoundError(f"Assessment '{req.assessment_id}' not found")

        curr_state = assessment["state"]
        if curr_state in ("SUBMITTED", "UNDER_REVIEW", "VERIFIED", "APPROVED", "PUBLISHED"):
            raise ConflictError(
                f"Cannot edit marks for assessment in '{curr_state}' state. It must be formally reopened to DRAFT."
            )

        max_mark = Decimal(str(assessment["max_mark"]))
        entry_max = Decimal(str(assessment["entry_max"])) if assessment["entry_max"] is not None else None
        effective_max = entry_max if entry_max is not None else max_mark

        saved_cells = []
        uid = uuid.UUID(author_id) if isinstance(author_id, str) else author_id

        for cell in req.marks:
            score: Optional[Decimal] = None
            dec_val: Optional[Decimal] = None

            if cell.entered_value is not None and cell.entered_value.strip() != "":
                try:
                    dec_val, _ = normalise_decimal_string(cell.entered_value)
                except Exception as e:
                    raise ValidationError(f"Invalid decimal value '{cell.entered_value}': {str(e)}")

                try:
                    validate_mark(score=dec_val, max_mark=effective_max)
                except ValueError as e:
                    raise ValidationError(str(e))

                if entry_max is not None and entry_max > 0:
                    scaled = (dec_val / entry_max) * max_mark
                    score = scaled.quantize(Decimal("0.001"))
                else:
                    score = dec_val.quantize(Decimal("0.001"))

            upsert_stmt = text("""
                INSERT INTO assess.marks (
                    assessment_id, enrollment_id, entered_value, score,
                    flag, comment, entered_by, updated_at
                ) VALUES (
                    :aid, :eid, :eval, :score,
                    CAST(:flag AS assess.mark_flag), :comment, :uid, NOW()
                )
                ON CONFLICT (assessment_id, enrollment_id)
                DO UPDATE SET
                    entered_value = EXCLUDED.entered_value,
                    score = EXCLUDED.score,
                    flag = EXCLUDED.flag,
                    comment = EXCLUDED.comment,
                    entered_by = EXCLUDED.entered_by,
                    updated_at = NOW()
                RETURNING assessment_id, enrollment_id,
                          CAST(entered_value AS TEXT) AS entered_value,
                          score, flag::text AS flag, comment AS remarks,
                          updated_at AS created_at, updated_at
            """)
            res = await self.db.execute(
                upsert_stmt,
                {
                    "aid": req.assessment_id,
                    "eid": cell.enrollment_id,
                    "eval": dec_val,
                    "score": score,
                    "flag": cell.flag,
                    "comment": cell.remarks,
                    "uid": uid,
                },
            )
            saved_cells.append(dict(res.mappings().one()))

        # Ensure assessment state moves from NOT_ENTERED -> DRAFT
        if curr_state == "NOT_ENTERED":
            await self.db.execute(
                text("UPDATE assess.assessments SET state = 'DRAFT' WHERE id = :id"),
                {"id": req.assessment_id},
            )

        await log_audit_event(
            self.db,
            user_id=uid,
            action="MARKS_BATCH_SAVED",
            resource_type="assess.marks",
            resource_id=str(req.assessment_id),
            payload_after={"cells_saved": len(saved_cells)},
        )

        await self.db.commit()
        return saved_cells

    async def get_marks_for_assessment(self, assessment_id: uuid.UUID) -> List[Dict]:
        stmt = text("""
            SELECT m.assessment_id, m.enrollment_id,
                   CAST(m.entered_value AS TEXT) AS entered_value,
                   m.score, m.flag::text AS flag, m.comment AS remarks,
                   m.updated_at,
                   s.admission_no, s.full_name AS student_name
            FROM assess.marks m
            JOIN people.enrollments e ON e.id = m.enrollment_id
            JOIN people.students s ON s.id = e.student_id
            WHERE m.assessment_id = :aid
            ORDER BY s.full_name ASC
        """)
        res = await self.db.execute(stmt, {"aid": assessment_id})
        return [dict(r) for r in res.mappings().all()]

    async def export_assessment_camis_excel(self, assessment_id: uuid.UUID) -> tuple[bytes, str]:
        import io
        import re
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        from app.modules.reports.service import get_subject_curriculum_periods

        a_row = (
            await self.db.execute(
                text("""
                    SELECT a.id, a.class_id, a.subject_id, a.term_id,
                           c.display_name AS class_name, c.level_id,
                           COALESCE(cb.code, '') AS combination_code,
                           s.code AS subject_code, s.name AS subject_name,
                           t.number AS term_number, t.name AS term_name,
                           a.max_mark
                    FROM assess.assessments a
                    JOIN acad.classes c ON c.id = a.class_id
                    LEFT JOIN acad.combinations cb ON cb.id = c.combination_id
                    JOIN acad.subjects s ON s.id = a.subject_id
                    LEFT JOIN acad.terms t ON t.id = a.term_id
                    WHERE a.id = :aid
                """),
                {"aid": assessment_id},
            )
        ).mappings().first()
        if not a_row:
            raise NotFoundError(f"Assessment '{assessment_id}' not found")

        class_id = a_row["class_id"]
        subject_id = a_row["subject_id"]
        term_id = a_row["term_id"]
        level_id = int(a_row["level_id"] or 0)
        comb_code = a_row["combination_code"] or ""
        subj_code = a_row["subject_code"] or ""

        periods = get_subject_curriculum_periods(level_id, comb_code, subj_code)
        mt_max = float(periods * 10) if periods else float(a_row["max_mark"] or 20.0)
        mt_max_lbl = int(mt_max) if mt_max.is_integer() else mt_max

        # Load all non-exam assessments for this (class, subject, term) that have marks
        all_non_exam = [
            dict(r)
            for r in (
                await self.db.execute(
                    text("""
                        SELECT a.id, a.title AS assessment_title,
                               a.assessment_type::text AS assessment_type,
                               a.origin::text AS origin,
                               a.counts_in_total,
                               ap.kind::text AS period_kind,
                               COALESCE(ap.label, '') AS period_label,
                               a.max_mark
                        FROM assess.assessments a
                        LEFT JOIN acad.assessment_periods ap ON ap.id = a.assessment_period_id
                        WHERE a.class_id = :cid
                          AND a.subject_id = :sid
                          AND (:tid IS NULL OR a.term_id = :tid)
                          AND a.assessment_type != 'EXAM'
                          AND NOT (COALESCE(ap.kind::text, '') = 'END_TERM_EXAM' AND a.assessment_type::text NOT IN ('QUIZ', 'TEST'))
                          AND EXISTS (
                              SELECT 1 FROM assess.marks m
                              WHERE m.assessment_id = a.id
                                AND (m.score IS NOT NULL OR m.flag IN ('ABSENT', 'EXCUSED'))
                          )
                        ORDER BY a.created_at ASC, a.title ASC
                    """),
                    {"cid": class_id, "sid": subject_id, "tid": term_id},
                )
            ).mappings().all()
        ]

        # Match Report Card M.T rule: prefer periodic/counts_in_total assessments if any exist,
        # otherwise fall back to all non-exam assessments (e.g. quizzes/tests) with marks.
        report_eligible = [
            a for a in all_non_exam
            if a["counts_in_total"] or a["origin"] == "TEMPLATE" or a["period_kind"] == "PERIODIC"
        ]
        included = report_eligible if report_eligible else all_non_exam

        # Load active students in the class
        students = (
            await self.db.execute(
                text("""
                    SELECT e.id AS enrollment_id, st.admission_no, st.full_name
                    FROM people.enrollments e
                    JOIN people.students st ON st.id = e.student_id
                    WHERE e.class_id = :cid AND e.status = 'ACTIVE'
                    ORDER BY st.full_name ASC
                """),
                {"cid": class_id},
            )
        ).mappings().all()

        # Load marks for all included assessments
        marks_map: Dict[tuple, Dict] = {}
        if included:
            inc_ids = [a["id"] for a in included]
            m_rows = (
                await self.db.execute(
                    text("""
                        SELECT m.assessment_id, m.enrollment_id,
                               m.score, m.flag::text AS flag
                        FROM assess.marks m
                        WHERE m.assessment_id = ANY(:aids)
                    """),
                    {"aids": inc_ids},
                )
            ).mappings().all()
            for r in m_rows:
                marks_map[(r["assessment_id"], r["enrollment_id"])] = dict(r)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "CAMIS M.T Marks"

        term_lbl = a_row["term_name"] or (f"Term {a_row['term_number']}" if a_row["term_number"] else "Current Term")
        ws.append([f"TTC SAVE (221311) — CAMIS M.T Marks Export ({a_row['subject_name']})"])
        ws["A1"].font = Font(bold=True, size=13)
        ws.append([
            f"Class: {a_row['class_name']}",
            f"Subject: {a_row['subject_name']} ({subj_code})",
            f"Term: {term_lbl}",
            f"Weekly Periods: {periods if periods else '—'}",
            f"M.T Maxima: {mt_max_lbl}",
            f"Combined Assessments: {len(included)}",
        ])
        ws["A2"].font = Font(bold=True)
        ws.append([])

        headers = ["#", "Student Code", "Student Name"]
        for a in included:
            amx = float(a["max_mark"] or 0)
            amx_lbl = int(amx) if amx.is_integer() else amx
            lbl = a["period_label"] or a["assessment_title"]
            if a["assessment_title"] and a["assessment_title"] not in lbl:
                lbl = f"{lbl} - {a['assessment_title']}"
            headers.append(f"{lbl} (/{amx_lbl})")
        headers.extend([f"Total M.T (/{mt_max_lbl})", "Percentage (%)", "Status"])
        ws.append(headers)

        header_fill = PatternFill(start_color="0F4C5C", end_color="0F4C5C", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=4, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center" if col_idx != 3 else "left")

        for idx, st in enumerate(students, start=1):
            row_vals: List[Any] = [idx, st["admission_no"] or "", st["full_name"]]
            scaled_scores: List[float] = []
            any_absent = False
            for a in included:
                m = marks_map.get((a["id"], st["enrollment_id"]))
                amx = float(a["max_mark"] or 0)
                if not m:
                    row_vals.append("")
                elif m["flag"] in ("ABSENT", "EXCUSED"):
                    row_vals.append(m["flag"])
                    any_absent = True
                elif m["score"] is not None:
                    sc = float(m["score"])
                    row_vals.append(round(sc, 2))
                    if amx > 0:
                        scaled_scores.append((sc / amx) * mt_max if amx != mt_max else sc)
                else:
                    row_vals.append("")

            if scaled_scores:
                mt_val = round(sum(scaled_scores) / len(scaled_scores), 1)
                pct = round((mt_val / mt_max) * 100.0, 1) if mt_max > 0 else ""
                status_lbl = "PRESENT"
            else:
                mt_val = ""
                pct = ""
                status_lbl = "ABSENT" if any_absent else "MISSING"

            row_vals.extend([mt_val, pct, status_lbl])
            ws.append(row_vals)

        for col in ws.columns:
            max_len = 0
            col_letter = col[0].column_letter
            for cell in col:
                val = str(cell.value or "")
                if len(val) > max_len:
                    max_len = len(val)
            ws.column_dimensions[col_letter].width = min(max(max_len + 3, 10), 42)

        buf = io.BytesIO()
        wb.save(buf)
        t_tag = f"Term{a_row['term_number']}" if a_row["term_number"] else "Term"
        raw_name = f"{a_row['class_name']}_{subj_code}_{t_tag}_CAMIS_MT"
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", raw_name).strip("_") or "CAMIS_MT"
        return buf.getvalue(), f"{safe_name}.xlsx"
