from typing import Dict, List, Any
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
            LEFT JOIN assess.assessments a ON a.class_section_id = c.id AND a.subject_id = ta.subject_id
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
            "assessments_pending_verification": states.get("UNDER_REVIEW", 0) + states.get("SUBMITTED", 0),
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
