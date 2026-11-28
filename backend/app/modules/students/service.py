from typing import Dict, List, Optional, Tuple
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError, ConflictError
from app.core.audit import log_audit_event
from .schemas import StudentCreateRequest, StudentUpdateRequest, StudentResponse

class StudentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_student(self, req: StudentCreateRequest, author_id: Optional[str] = None) -> Dict:
        # Check duplicate admission number
        chk_stmt = text("SELECT id FROM people.students WHERE admission_number = :adm")
        res = await self.db.execute(chk_stmt, {"adm": req.admission_number})
        if res.first():
            raise ConflictError(f"Student with admission number '{req.admission_number}' already exists")

        student_id = uuid.uuid4()
        insert_stmt = text("""
            INSERT INTO people.students (
                id, admission_number, first_name, last_name, gender,
                date_of_birth, guardian_name, guardian_phone, is_active,
                created_at, updated_at
            ) VALUES (
                :id, :admission_number, :first_name, :last_name, :gender,
                :date_of_birth, :guardian_name, :guardian_phone, :is_active,
                NOW(), NOW()
            )
            RETURNING id, admission_number, first_name, last_name, gender,
                      date_of_birth, guardian_name, guardian_phone, is_active,
                      created_at, updated_at
        """)
        ins_res = await self.db.execute(
            insert_stmt,
            {
                "id": student_id,
                "admission_number": req.admission_number.strip(),
                "first_name": req.first_name.strip(),
                "last_name": req.last_name.strip(),
                "gender": req.gender,
                "date_of_birth": req.date_of_birth,
                "guardian_name": req.guardian_name.strip() if req.guardian_name else None,
                "guardian_phone": req.guardian_phone.strip() if req.guardian_phone else None,
                "is_active": req.is_active,
            },
        )
        row = ins_res.mappings().one()

        if author_id:
            await log_audit_event(
                self.db,
                user_id=author_id,
                action="STUDENT_CREATED",
                entity_type="people.students",
                entity_id=student_id,
                details={"admission_number": req.admission_number},
            )

        await self.db.commit()
        return dict(row)

    async def get_student(self, student_id: uuid.UUID) -> Dict:
        stmt = text("""
            SELECT id, admission_number, first_name, last_name, gender,
                   date_of_birth, guardian_name, guardian_phone, is_active,
                   created_at, updated_at
            FROM people.students
            WHERE id = :id
        """)
        res = await self.db.execute(stmt, {"id": student_id})
        row = res.mappings().first()
        if not row:
            raise NotFoundError(f"Student '{student_id}' not found")
        return dict(row)

    async def list_students(
        self,
        class_section_id: Optional[uuid.UUID] = None,
        academic_year_id: Optional[uuid.UUID] = None,
        search: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Dict], int]:
        if class_section_id:
            # Query enrolled students in this class
            where_clauses = ["e.class_section_id = :class_id"]
            params: Dict = {"class_id": class_section_id, "limit": limit, "offset": offset}
            if academic_year_id:
                where_clauses.append("e.academic_year_id = :year_id")
                params["year_id"] = academic_year_id
            if search:
                where_clauses.append("(s.first_name ILIKE :search OR s.last_name ILIKE :search OR s.admission_number ILIKE :search)")
                params["search"] = f"%{search}%"

            where_str = " AND ".join(where_clauses)
            query = f"""
                SELECT s.id, s.admission_number, s.first_name, s.last_name, s.gender,
                       s.date_of_birth, s.guardian_name, s.guardian_phone, s.is_active,
                       s.created_at, s.updated_at,
                       e.roll_number, e.status AS enrollment_status
                FROM people.students s
                JOIN acad.enrollments e ON e.student_id = s.id
                WHERE {where_str}
                ORDER BY e.roll_number ASC NULLS LAST, s.last_name ASC, s.first_name ASC
                LIMIT :limit OFFSET :offset
            """
            count_query = f"""
                SELECT COUNT(*) FROM people.students s
                JOIN acad.enrollments e ON e.student_id = s.id
                WHERE {where_str}
            """
        else:
            where_clauses = ["1=1"]
            params = {"limit": limit, "offset": offset}
            if search:
                where_clauses.append("(s.first_name ILIKE :search OR s.last_name ILIKE :search OR s.admission_number ILIKE :search)")
                params["search"] = f"%{search}%"
            where_str = " AND ".join(where_clauses)
            query = f"""
                SELECT s.id, s.admission_number, s.first_name, s.last_name, s.gender,
                       s.date_of_birth, s.guardian_name, s.guardian_phone, s.is_active,
                       s.created_at, s.updated_at
                FROM people.students s
                WHERE {where_str}
                ORDER BY s.last_name ASC, s.first_name ASC
                LIMIT :limit OFFSET :offset
            """
            count_query = f"SELECT COUNT(*) FROM people.students s WHERE {where_str}"

        res = await self.db.execute(text(query), params)
        rows = [dict(r) for r in res.mappings().all()]
        count_res = await self.db.execute(text(count_query), {k: v for k, v in params.items() if k not in ("limit", "offset")})
        total = count_res.scalar_one()

        return rows, total
