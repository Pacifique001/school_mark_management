"""
TTC SAVE Academic Marks Management System
CLI Tool: seed_marks_demo.py

Seeds distinct anonymised student rosters for all classes across Years 1-3,
and populates distinct, varied marks per class, subject, and period
(Periodic Report 1, Periodic Report 2, Periodic Report 3, and End-of-Term Exam)
so switching classes, subjects, or periods visibly changes both students and marks.
"""

import asyncio
import hashlib
import os
import sys
import uuid
from decimal import Decimal
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.core.db import AsyncSessionLocal


FIRST_NAMES = [
    ("UWASE", "F"),
    ("MUGISHA", "M"),
    ("INGABIRE", "F"),
    ("HABIMANA", "M"),
    ("MUTUYIMANA", "F"),
    ("NIYOMUGABO", "M"),
]

GIVEN_NAMES = ["Alice", "Jean", "Claire", "Eric", "Chantal", "Olivier"]


def _deterministic_score(class_id: int, subject_id: int, period_id: int, stu_idx: int, max_mark: float) -> Decimal:
    seed_str = f"{class_id}:{subject_id}:{period_id}:{stu_idx}".encode("utf-8")
    digest = int(hashlib.sha256(seed_str).hexdigest()[:8], 16)
    # Produce varied scores between 48% and 96% of max_mark
    pct = 0.48 + (digest % 49) / 100.0
    raw = round(max_mark * pct, 1)
    if raw > max_mark:
        raw = max_mark
    return Decimal(str(raw))


async def seed_demo():
    print("Seeding distinct anonymised student rosters across Years 1-3 and varied period marks...")
    async with AsyncSessionLocal() as session:
        p_rows = (
            await session.execute(text("SELECT id, term_id, label, sequence FROM acad.assessment_periods ORDER BY id"))
        ).mappings().all()
        if not p_rows:
            raise RuntimeError("No assessment periods found. Run `python -m app.cli.seed_dev` first.")

        classes = (
            await session.execute(text("SELECT id, display_name, level_id FROM acad.classes ORDER BY level_id, id"))
        ).mappings().all()

        class_enrollments = {}
        students_created = 0

        for c in classes:
            cid = c["id"]
            cname = c["display_name"]
            existing_enr = (
                await session.execute(
                    text("SELECT id FROM people.enrollments WHERE class_id = :cid AND status = 'ACTIVE' ORDER BY joined_on, id"),
                    {"cid": cid},
                )
            ).scalars().all()

            enr_ids = list(existing_enr)
            if len(enr_ids) < 5:
                for idx in range(len(enr_ids), 5):
                    surname, gender = FIRST_NAMES[(cid + idx) % len(FIRST_NAMES)]
                    given = GIVEN_NAMES[(cid * 2 + idx) % len(GIVEN_NAMES)]
                    adm = f"TTC/{cname.replace(' ', '')}/{idx + 1:03d}"
                    full_name = f"{surname} {given} ({cname})"

                    sid = (
                        await session.execute(text("SELECT id FROM people.students WHERE admission_no = :adm"), {"adm": adm})
                    ).scalar()
                    if not sid:
                        sid = uuid.uuid4()
                        await session.execute(
                            text("""
                                INSERT INTO people.students (id, admission_no, full_name, surname, given_names, gender, status)
                                VALUES (:id, :adm, :fn, :sur, :giv, :gen, 'ACTIVE')
                            """),
                            {"id": sid, "adm": adm, "fn": full_name, "sur": surname, "giv": given, "gen": gender},
                        )
                        students_created += 1

                    eid = (
                        await session.execute(
                            text("SELECT id FROM people.enrollments WHERE student_id = :sid AND class_id = :cid"),
                            {"sid": sid, "cid": cid},
                        )
                    ).scalar()
                    if not eid:
                        eid = uuid.uuid4()
                        await session.execute(
                            text("""
                                INSERT INTO people.enrollments (id, student_id, class_id, status, joined_on)
                                VALUES (:id, :sid, :cid, 'ACTIVE', CURRENT_DATE)
                            """),
                            {"id": eid, "sid": sid, "cid": cid},
                        )
                    enr_ids.append(eid)

            class_enrollments[cid] = enr_ids

        # Seed varied marks for every teacher assignment across all periods
        assignments = (
            await session.execute(
                text("""
                    SELECT DISTINCT ON (ta.class_id, ta.subject_id)
                           ta.id AS ta_id, ta.class_id, ta.subject_id, s.code AS subject_code
                    FROM people.teacher_assignments ta
                    JOIN acad.subjects s ON s.id = ta.subject_id
                    ORDER BY ta.class_id, ta.subject_id
                """)
            )
        ).mappings().all()

        marks_upserted = 0
        for a in assignments:
            cid = a["class_id"]
            sid = a["subject_id"]
            enr_ids = class_enrollments.get(cid, [])
            if not enr_ids:
                continue

            # Pick a realistic max_mark by subject code
            scode = a["subject_code"]
            if scode in ("MATH", "PHY", "CHEM", "BIO"):
                max_mark = 70.0
            elif scode in ("FOE", "SOS", "HIST", "GEO", "ECON"):
                max_mark = 50.0
            elif scode in ("ENT", "PES", "REL"):
                max_mark = 20.0
            else:
                max_mark = 40.0

            for p in p_rows:
                pid = p["id"]
                aid = (
                    await session.execute(
                        text("""
                            SELECT id FROM assess.assessments
                            WHERE class_id = :cid AND subject_id = :sid AND assessment_period_id = :pid
                            LIMIT 1
                        """),
                        {"cid": cid, "sid": sid, "pid": pid},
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
                            "title": f"{scode} — {p['label']}",
                            "cid": cid,
                            "tid": p["term_id"],
                            "pid": pid,
                            "sid": sid,
                            "taid": a["ta_id"],
                            "max_mark": Decimal(str(max_mark)),
                        },
                    )

                for idx_s, eid in enumerate(enr_ids):
                    # Leave 1 occasional absent student in PR2 for realism
                    if p["sequence"] == 2 and idx_s == 4 and (cid + sid) % 3 == 0:
                        await session.execute(
                            text("""
                                INSERT INTO assess.marks (assessment_id, enrollment_id, entered_value, score, flag)
                                VALUES (:aid, :eid, NULL, NULL, 'ABSENT')
                                ON CONFLICT (assessment_id, enrollment_id) DO NOTHING
                            """),
                            {"aid": aid, "eid": eid},
                        )
                    else:
                        val = _deterministic_score(cid, sid, pid, idx_s, max_mark)
                        await session.execute(
                            text("""
                                INSERT INTO assess.marks (assessment_id, enrollment_id, entered_value, score, flag)
                                VALUES (:aid, :eid, :val, :val, 'PRESENT')
                                ON CONFLICT (assessment_id, enrollment_id) DO NOTHING
                            """),
                            {"aid": aid, "eid": eid, "val": val},
                        )
                    marks_upserted += 1

        await session.commit()
        print(f"Done! Classes populated: {len(classes)}, New students created: {students_created}, Period marks ensured: {marks_upserted}")


if __name__ == "__main__":
    asyncio.run(seed_demo())
