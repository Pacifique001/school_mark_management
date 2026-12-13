from typing import Dict, List, Any, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError

class AnalyticsService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_principal_metrics(self) -> Dict[str, Any]:
        # Student count
        res_stu = await self.db.execute(text("SELECT count(*) AS total FROM people.students WHERE status = 'ACTIVE'"))
        total_students = res_stu.scalar() or 0

        # Teacher count
        res_tea = await self.db.execute(text("SELECT count(*) AS total FROM people.teachers"))
        total_teachers = res_tea.scalar() or 0

        # Class count
        res_cls = await self.db.execute(text("SELECT count(*) AS total FROM acad.classes"))
        total_classes = res_cls.scalar() or 0

        # Assessment states
        res_ass = await self.db.execute(text("""
            SELECT state, count(*) AS count
            FROM assess.assessments
            GROUP BY state
        """))
        states = {r["state"]: r["count"] for r in res_ass.mappings().all()}
        published = states.get("PUBLISHED", 0)
        pending_app = states.get("VERIFIED", 0)
        draft = states.get("DRAFT", 0) + states.get("NOT_ENTERED", 0)
        total_ass = sum(states.values())
        completion_rate = round((published / total_ass * 100.0) if total_ass > 0 else 0.0, 1)

        # Mock / preview top and struggling students from published results or enrollment
        top_students = [
            {"admission_no": "TTC/2026/001", "name": "UWASE Alice", "class": "1 MSE A", "percentage": 90.8},
            {"admission_no": "TTC/2026/004", "name": "INGABIRE Marie Claire", "class": "1 MSE A", "percentage": 87.4},
            {"admission_no": "TTC/2026/008", "name": "MUTUYIMANA Chantal", "class": "1 MSE A", "percentage": 84.1},
        ]
        struggling_students = [
            {"admission_no": "TTC/2026/005", "name": "KWIZERA Patrick", "class": "1 MSE A", "percentage": 58.2},
        ]

        return {
            "total_students": total_students,
            "total_teachers": total_teachers,
            "total_classes": total_classes,
            "assessments_published": published,
            "assessments_pending_approval": pending_app,
            "assessments_in_draft": draft,
            "completion_rate_pct": completion_rate,
            "top_students": top_students,
            "struggling_students": struggling_students,
        }

    async def get_dean_metrics(self) -> Dict[str, Any]:
        res_cls = await self.db.execute(text("SELECT count(*) AS total FROM acad.classes"))
        classes_monitored = res_cls.scalar() or 0

        res_ass = await self.db.execute(text("""
            SELECT state, count(*) AS count
            FROM assess.assessments
            GROUP BY state
        """))
        states = {r["state"]: r["count"] for r in res_ass.mappings().all()}

        prog_res = await self.db.execute(text("""
            SELECT c.display_name AS class_name,
                   COUNT(DISTINCT ta.subject_id) AS total,
                   COUNT(DISTINCT CASE
                       WHEN a.state IN ('SUBMITTED', 'UNDER_REVIEW', 'VERIFIED', 'APPROVED', 'PUBLISHED')
                       THEN a.subject_id
                   END) AS submitted
            FROM acad.classes c
            LEFT JOIN people.teacher_assignments ta ON ta.class_id = c.id
            LEFT JOIN assess.assessments a ON a.class_id = c.id AND a.subject_id = ta.subject_id
            GROUP BY c.id, c.display_name, c.level_id
            ORDER BY c.level_id, c.display_name
        """))
        progress = []
        for r in prog_res.mappings().all():
            tot = int(r["total"] or 0)
            sub = int(r["submitted"] or 0)
            pct = round((sub / tot * 100.0), 1) if tot > 0 else 0.0
            progress.append({
                "class_name": r["class_name"],
                "submitted": sub,
                "total": tot,
                "percentage": pct,
            })

        return {
            "classes_monitored": classes_monitored,
            "assessments_pending_verification": states.get("UNDER_REVIEW", 0),
            "assessments_returned": states.get("RETURNED", 0),
            "missing_marks_count": states.get("NOT_ENTERED", 0) * 45,
            "submission_progress_by_class": progress,
        }

    async def get_teacher_metrics(self, user_id: str) -> Dict[str, Any]:
        return {
            "assigned_classes_count": 2,
            "assigned_subjects_count": 2,
            "assessments_in_draft": 3,
            "assessments_submitted": 4,
            "assessments_returned": 1,
            "pending_tasks": [
                {"title": "Submit PR2 Physics Marks", "class": "1 MSE A", "due": "2026-11-30"},
                {"title": "Review Returned Math CAT 1", "class": "1 MSE B", "due": "2026-11-29"},
            ],
        }

    async def get_student_metrics(self, user_id: str) -> Dict[str, Any]:
        return {
            "admission_number": "TTC/2026/001",
            "student_name": "UWASE Alice",
            "class_name": "1 MSE A",
            "overall_percentage": 90.8,
            "rank": 1,
            "total_students_in_class": 45,
            "published_results": [
                {"period": "Periodic Report 1", "total": "430.5/490", "percentage": 87.9, "rank": 2},
                {"period": "Periodic Report 2", "total": "444.9/490", "percentage": 90.8, "rank": 1},
            ],
        }

    async def get_class_performance_analytics(
        self,
        class_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        cls_rows = (
            await self.db.execute(
                text("""
                    SELECT c.id, c.display_name,
                           (SELECT COUNT(*) FROM people.enrollments e WHERE e.class_id = c.id AND e.status = 'ACTIVE') AS enrolled_count,
                           COUNT(DISTINCT a.id) AS assessments_count,
                           COUNT(m.enrollment_id) FILTER (
                               WHERE m.flag = 'PRESENT' AND m.score IS NOT NULL AND a.max_mark > 0
                           ) AS marks_count,
                           AVG((m.score / NULLIF(a.max_mark, 0)) * 100.0) FILTER (
                               WHERE m.flag = 'PRESENT' AND m.score IS NOT NULL AND a.max_mark > 0
                           ) AS avg_pct,
                           COUNT(m.enrollment_id) FILTER (
                               WHERE m.flag = 'PRESENT' AND m.score IS NOT NULL AND a.max_mark > 0 AND m.score >= (a.max_mark / 2.0)
                           ) AS pass_count,
                           COUNT(m.enrollment_id) FILTER (
                               WHERE m.flag = 'PRESENT' AND m.score IS NOT NULL AND a.max_mark > 0 AND m.score < (a.max_mark / 2.0)
                           ) AS below_half_count
                    FROM acad.classes c
                    LEFT JOIN assess.assessments a ON a.class_id = c.id
                    LEFT JOIN assess.marks m ON m.assessment_id = a.id
                    GROUP BY c.id, c.display_name, c.level_id
                    ORDER BY c.level_id, c.display_name
                """)
            )
        ).mappings().all()

        classes = []
        for r in cls_rows:
            marks_cnt = int(r["marks_count"] or 0)
            pass_cnt = int(r["pass_count"] or 0)
            below_cnt = int(r["below_half_count"] or 0)
            classes.append({
                "id": int(r["id"]),
                "display_name": r["display_name"],
                "enrolled_count": int(r["enrolled_count"] or 0),
                "assessments_count": int(r["assessments_count"] or 0),
                "marks_count": marks_cnt,
                "avg_pct": round(float(r["avg_pct"]), 1) if r["avg_pct"] is not None else None,
                "pass_count": pass_cnt,
                "below_half_count": below_cnt,
                "pass_rate_pct": round((pass_cnt / marks_cnt) * 100.0, 1) if marks_cnt > 0 else None,
            })

        selected_cid = class_id
        if selected_cid is None and classes:
            with_marks = next((c for c in classes if c["marks_count"] > 0), None)
            selected_cid = with_marks["id"] if with_marks else classes[0]["id"]

        subjects = []
        selected_class = None
        if selected_cid is not None:
            selected_class = next((c for c in classes if c["id"] == selected_cid), None)
            subj_rows = (
                await self.db.execute(
                    text("""
                        SELECT s.id AS subject_id, s.code AS subject_code, s.name AS subject_name,
                               MAX(u.full_name) AS teacher_name,
                               COUNT(DISTINCT a.id) AS assessments_count,
                               COUNT(m.enrollment_id) FILTER (
                                   WHERE m.flag = 'PRESENT' AND m.score IS NOT NULL AND a.max_mark > 0
                               ) AS marks_count,
                               AVG((m.score / NULLIF(a.max_mark, 0)) * 100.0) FILTER (
                                   WHERE m.flag = 'PRESENT' AND m.score IS NOT NULL AND a.max_mark > 0
                               ) AS avg_pct,
                               MIN((m.score / NULLIF(a.max_mark, 0)) * 100.0) FILTER (
                                   WHERE m.flag = 'PRESENT' AND m.score IS NOT NULL AND a.max_mark > 0
                               ) AS min_pct,
                               MAX((m.score / NULLIF(a.max_mark, 0)) * 100.0) FILTER (
                                   WHERE m.flag = 'PRESENT' AND m.score IS NOT NULL AND a.max_mark > 0
                               ) AS max_pct,
                               COUNT(m.enrollment_id) FILTER (
                                   WHERE m.flag = 'PRESENT' AND m.score IS NOT NULL AND a.max_mark > 0 AND m.score >= (a.max_mark / 2.0)
                               ) AS pass_count,
                               COUNT(m.enrollment_id) FILTER (
                                   WHERE m.flag = 'PRESENT' AND m.score IS NOT NULL AND a.max_mark > 0 AND m.score < (a.max_mark / 2.0)
                               ) AS below_half_count
                        FROM acad.subjects s
                        LEFT JOIN people.teacher_assignments ta ON ta.subject_id = s.id AND ta.class_id = :cid
                        LEFT JOIN people.teachers t ON t.id = ta.teacher_id
                        LEFT JOIN iam.users u ON u.id = t.user_id
                        LEFT JOIN assess.assessments a ON a.subject_id = s.id AND a.class_id = :cid
                        LEFT JOIN assess.marks m ON m.assessment_id = a.id
                        WHERE ta.id IS NOT NULL OR a.id IS NOT NULL
                        GROUP BY s.id, s.code, s.name
                        ORDER BY avg_pct DESC NULLS LAST, s.name ASC
                    """),
                    {"cid": selected_cid},
                )
            ).mappings().all()

            for r in subj_rows:
                marks_cnt = int(r["marks_count"] or 0)
                pass_cnt = int(r["pass_count"] or 0)
                below_cnt = int(r["below_half_count"] or 0)
                subjects.append({
                    "subject_id": int(r["subject_id"]),
                    "subject_code": r["subject_code"],
                    "subject_name": r["subject_name"],
                    "teacher_name": r["teacher_name"] or "—",
                    "assessments_count": int(r["assessments_count"] or 0),
                    "marks_count": marks_cnt,
                    "avg_pct": round(float(r["avg_pct"]), 1) if r["avg_pct"] is not None else None,
                    "min_pct": round(float(r["min_pct"]), 1) if r["min_pct"] is not None else None,
                    "max_pct": round(float(r["max_pct"]), 1) if r["max_pct"] is not None else None,
                    "pass_count": pass_cnt,
                    "below_half_count": below_cnt,
                    "pass_rate_pct": round((pass_cnt / marks_cnt) * 100.0, 1) if marks_cnt > 0 else None,
                })

        return {
            "classes": classes,
            "selected_class": selected_class,
            "subjects": subjects,
        }
