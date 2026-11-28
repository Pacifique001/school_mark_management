from typing import Dict, List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError, ConflictError
from app.core.audit import log_audit_event
from .schemas import EnrollmentCreateRequest, BatchEnrollmentRequest

class EnrollmentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def enroll_student(self, req: EnrollmentCreateRequest, author_id: Optional[str] = None) -> Dict:
        # Check student exists
        s_chk = text("SELECT id FROM people.students WHERE id = :sid")
        s_res = await self.db.execute(s_chk, {"sid": req.student_id})
        if not s_res.first():
            raise NotFoundError(f"Student '{req.student_id}' not found")

        # Check for existing enrollment in the same academic year
        chk_stmt = text("""
            SELECT id FROM acad.enrollments
            WHERE student_id = :student_id AND academic_year_id = :year_id
        """)
        res = await self.db.execute(
            chk_stmt,
            {"student_id": req.student_id, "year_id": req.academic_year_id},
        )
        if res.first():
            raise ConflictError("Student is already enrolled in a class for this academic year")

        enrollment_id = uuid.uuid4()
        insert_stmt = text("""
            INSERT INTO acad.enrollments (
                id, student_id, class_section_id, academic_year_id,
                roll_number, status, enrolled_at, created_at, updated_at
            ) VALUES (
                :id, :student_id, :class_id, :year_id,
                :roll_number, :status, CURRENT_DATE, NOW(), NOW()
            )
            RETURNING id, student_id, class_section_id, academic_year_id,
                      roll_number, status, enrolled_at, created_at, updated_at
        """)
        ins_res = await self.db.execute(
            insert_stmt,
            {
                "id": enrollment_id,
                "student_id": req.student_id,
                "class_id": req.class_section_id,
                "year_id": req.academic_year_id,
                "roll_number": req.roll_number,
                "status": req.status,
            },
        )
        row = ins_res.mappings().one()

        if author_id:
            await log_audit_event(
                self.db,
                user_id=author_id,
                action="ENROLLMENT_CREATED",
                entity_type="acad.enrollments",
                entity_id=enrollment_id,
                details={
                    "student_id": str(req.student_id),
                    "class_section_id": str(req.class_section_id),
                    "academic_year_id": str(req.academic_year_id),
                },
            )

        await self.db.commit()
        return dict(row)

    async def batch_enroll(self, req: BatchEnrollmentRequest, author_id: Optional[str] = None) -> List[Dict]:
        results = []
        for item in req.students:
            # Check existing
            chk_stmt = text("""
                SELECT id FROM acad.enrollments
                WHERE student_id = :student_id AND academic_year_id = :year_id
            """)
            res = await self.db.execute(chk_stmt, {"student_id": item.student_id, "year_id": req.academic_year_id})
            existing = res.first()
            if existing:
                continue

            enrollment_id = uuid.uuid4()
            insert_stmt = text("""
                INSERT INTO acad.enrollments (
                    id, student_id, class_section_id, academic_year_id,
                    roll_number, status, enrolled_at, created_at, updated_at
                ) VALUES (
                    :id, :student_id, :class_id, :year_id,
                    :roll_number, 'ACTIVE', CURRENT_DATE, NOW(), NOW()
                )
                RETURNING id, student_id, class_section_id, academic_year_id,
                          roll_number, status, enrolled_at, created_at, updated_at
            """)
            ins_res = await self.db.execute(
                insert_stmt,
                {
                    "id": enrollment_id,
                    "student_id": item.student_id,
                    "class_id": req.class_section_id,
                    "year_id": req.academic_year_id,
                    "roll_number": item.roll_number,
                },
            )
            results.append(dict(ins_res.mappings().one()))

        await self.db.commit()
        return results

    async def list_class_enrollments(self, class_section_id: uuid.UUID) -> List[Dict]:
        query = text("""
            SELECT e.id, e.student_id, e.class_section_id, e.academic_year_id,
                   e.roll_number, e.status, e.enrolled_at, e.created_at, e.updated_at,
                   s.admission_number, s.first_name, s.last_name, s.gender
            FROM acad.enrollments e
            JOIN people.students s ON s.id = e.student_id
            WHERE e.class_section_id = :class_id
            ORDER BY e.roll_number ASC NULLS LAST, s.last_name ASC, s.first_name ASC
        """)
        res = await self.db.execute(query, {"class_id": class_section_id})
        return [dict(r) for r in res.mappings().all()]
