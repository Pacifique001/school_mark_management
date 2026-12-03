"""
TTC SAVE Academic Marks Management System
CLI Tool: seed_marks_demo.py

Seeds anonymised sample students into 1 MSE A and 2 LE A, plus sample marks across
Periodic Report 1, Periodic Report 2, Periodic Report 3, and End-of-Term Exam so
teachers and DOS can test period-based marks loading, editing, and filtering.
"""

import asyncio
import os
import sys
import uuid
from decimal import Decimal
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.core.db import AsyncSessionLocal


SAMPLE_STUDENTS_1_MSE_A = [
    ("TTC/DEMO/101", "STUDENT Demo 01", "F"),
    ("TTC/DEMO/102", "STUDENT Demo 02", "M"),
    ("TTC/DEMO/103", "STUDENT Demo 03", "M"),
    ("TTC/DEMO/104", "STUDENT Demo 04", "F"),
    ("TTC/DEMO/105", "STUDENT Demo 05", "M"),
    ("TTC/DEMO/106", "STUDENT Demo 06", "F"),
    ("TTC/DEMO/107", "STUDENT Demo 07", "M"),
    ("TTC/DEMO/108", "STUDENT Demo 08", "F"),
]

SAMPLE_STUDENTS_2_LE_A = [
    ("TTC/DEMO/201", "STUDENT Demo 09", "F"),
    ("TTC/DEMO/202", "STUDENT Demo 10", "M"),
    ("TTC/DEMO/203", "STUDENT Demo 11", "F"),
    ("TTC/DEMO/204", "STUDENT Demo 12", "M"),
    ("TTC/DEMO/205", "STUDENT Demo 13", "F"),
]


async def seed_demo():
    print("Seeding anonymised demo students and period marks...")
    async with AsyncSessionLocal() as session:
        # Resolve periods
        p_rows = (
            await session.execute(text("SELECT id, term_id, label FROM acad.assessment_periods ORDER BY id"))
        ).mappings().all()
        if not p_rows:
            raise RuntimeError("No assessment periods found. Run `python -m app.cli.seed_dev` first.")

        # Resolve classes
        c_1mse = (
            await session.execute(text("SELECT id FROM acad.classes WHERE display_name = '1 MSE A' LIMIT 1"))
        ).scalar()
        c_2le = (
            await session.execute(text("SELECT id FROM acad.classes WHERE display_name = '2 LE A' LIMIT 1"))
        ).scalar()

        # Resolve subjects
        s_math = (await session.execute(text("SELECT id FROM acad.subjects WHERE code = 'MATH' LIMIT 1"))).scalar()
        s_crep = (await session.execute(text("SELECT id FROM acad.subjects WHERE code = 'CREP_MUSIC' LIMIT 1"))).scalar()

        async def ensure_students(class_id: int, items):
            enr_ids = []
            for adm, fname, gen in items:
                sid = (
                    await session.execute(text("SELECT id FROM people.students WHERE admission_no = :adm"), {"adm": adm})
                ).scalar()
                if not sid:
                    sid = uuid.uuid4()
                    await session.execute(
                        text("""
                            INSERT INTO people.students (id, admission_no, full_name, gender, status)
                            VALUES (:id, :adm, :fn, :gen, 'ACTIVE')
                        """),
                        {"id": sid, "adm": adm, "fn": fname, "gen": gen},
                    )
                eid = (
                    await session.execute(
                        text("SELECT id FROM people.enrollments WHERE student_id = :sid AND class_id = :cid"),
                        {"sid": sid, "cid": class_id},
                    )
                ).scalar()
                if not eid:
                    eid = uuid.uuid4()
                    await session.execute(
                        text("""
                            INSERT INTO people.enrollments (id, student_id, class_id, status, joined_on)
                            VALUES (:id, :sid, :cid, 'ACTIVE', CURRENT_DATE)
                        """),
                        {"id": eid, "sid": sid, "cid": class_id},
                    )
                enr_ids.append(eid)
            return enr_ids

        async def seed_period_marks(class_id: int, subject_id: int, enr_ids, base_score: float, max_mark: float):
            ta_id = (
                await session.execute(
                    text("SELECT id FROM people.teacher_assignments WHERE class_id = :cid AND subject_id = :sid LIMIT 1"),
                    {"cid": class_id, "sid": subject_id},
                )
            ).scalar()
            if not ta_id:
                return

            for idx_p, p in enumerate(p_rows):
                aid = (
                    await session.execute(
                        text("""
                            SELECT id FROM assess.assessments
                            WHERE class_id = :cid AND subject_id = :sid AND assessment_period_id = :pid
                            LIMIT 1
                        """),
                        {"cid": class_id, "sid": subject_id, "pid": p["id"]},
                    )
                ).scalar()
                if not aid:
                    aid = uuid.uuid4()
                    await session.execute(
                        text("""
                            INSERT INTO assess.assessments (
                                id, origin, assessment_type, title, class_id, term_id,
                                assessment_period_id, subject_id, teacher_assignment_id,
                                max_mark, state
                            ) VALUES (
                                :id, 'TEACHER_ADDED', 'PERIODIC', :title, :cid, :tid,
                                :pid, :sid, :taid, :max_mark, 'DRAFT'
                            )
                        """),
                        {
                            "id": aid,
                            "title": f"{p['label']}",
                            "cid": class_id,
                            "tid": p["term_id"],
                            "pid": p["id"],
                            "sid": subject_id,
                            "taid": ta_id,
                            "max_mark": Decimal(str(max_mark)),
                        },
                    )

                for idx_s, eid in enumerate(enr_ids):
                    val = Decimal(str(round(min(max_mark, base_score + idx_p * 2.5 - idx_s * 1.5), 1)))
                    await session.execute(
                        text("""
                            INSERT INTO assess.marks (assessment_id, enrollment_id, entered_value, score, flag)
                            VALUES (:aid, :eid, :val, :val, 'PRESENT')
                            ON CONFLICT (assessment_id, enrollment_id) DO NOTHING
                        """),
                        {"aid": aid, "eid": eid, "val": val},
                    )

        if c_1mse and s_math:
            e1 = await ensure_students(c_1mse, SAMPLE_STUDENTS_1_MSE_A)
            await seed_period_marks(c_1mse, s_math, e1, base_score=54.0, max_mark=70.0)

        if c_2le and s_crep:
            e2 = await ensure_students(c_2le, SAMPLE_STUDENTS_2_LE_A)
            await seed_period_marks(c_2le, s_crep, e2, base_score=32.0, max_mark=40.0)

        await session.commit()
        print("Done! Anonymised demo students and period marks seeded.")


if __name__ == "__main__":
    asyncio.run(seed_demo())
