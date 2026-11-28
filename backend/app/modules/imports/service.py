from typing import Dict, List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.audit import log_audit_event
from .schemas import RosterImportRequest, RosterImportReport

class ImportService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def import_roster(self, req: RosterImportRequest, author_id: Optional[str] = None) -> RosterImportReport:
        report = RosterImportReport(
            total_processed=len(req.rows),
            created_students=0,
            existing_students=0,
            enrolled_students=0,
            skipped_duplicates=0,
            errors=[],
        )

        for idx, row in enumerate(req.rows, start=1):
            adm = row.admission_number.strip()
            if not adm:
                report.errors.append(f"Row {idx}: Admission number is required")
                continue

            # Lookup student by admission number
            s_stmt = text("SELECT id FROM people.students WHERE admission_number = :adm")
            s_res = await self.db.execute(s_stmt, {"adm": adm})
            s_row = s_res.mappings().first()

            if s_row:
                student_id = s_row["id"]
                report.existing_students += 1
            else:
                student_id = uuid.uuid4()
                ins_s = text("""
                    INSERT INTO people.students (
                        id, admission_number, first_name, last_name, gender,
                        guardian_phone, is_active, created_at, updated_at
                    ) VALUES (
                        :id, :adm, :fname, :lname, :gender,
                        :phone, TRUE, NOW(), NOW()
                    )
                """)
                await self.db.execute(
                    ins_s,
                    {
                        "id": student_id,
                        "adm": adm,
                        "fname": row.first_name.strip(),
                        "lname": row.last_name.strip(),
                        "gender": row.gender,
                        "phone": row.guardian_phone.strip() if row.guardian_phone else None,
                    },
                )
                report.created_students += 1

            # Check enrollment
            e_chk = text("""
                SELECT id FROM acad.enrollments
                WHERE student_id = :sid AND academic_year_id = :yid
            """)
            e_res = await self.db.execute(e_chk, {"sid": student_id, "yid": req.academic_year_id})
            e_row = e_res.mappings().first()

            if e_row:
                report.skipped_duplicates += 1
            else:
                ins_e = text("""
                    INSERT INTO acad.enrollments (
                        id, student_id, class_section_id, academic_year_id,
                        roll_number, status, enrolled_at, created_at, updated_at
                    ) VALUES (
                        :id, :sid, :cid, :yid,
                        :roll, 'ACTIVE', CURRENT_DATE, NOW(), NOW()
                    )
                """)
                await self.db.execute(
                    ins_e,
                    {
                        "id": uuid.uuid4(),
                        "sid": student_id,
                        "cid": req.class_section_id,
                        "yid": req.academic_year_id,
                        "roll": row.roll_number,
                    },
                )
                report.enrolled_students += 1

        if author_id:
            await log_audit_event(
                self.db,
                user_id=author_id,
                action="ROSTER_IMPORTED",
                entity_type="acad.enrollments",
                entity_id=req.class_section_id,
                details={
                    "total": report.total_processed,
                    "created": report.created_students,
                    "enrolled": report.enrolled_students,
                },
            )

        await self.db.commit()
        return report
