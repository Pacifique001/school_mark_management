from typing import Dict, List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError, ConflictError
from app.core.audit import log_audit_event
from .schemas import TeacherAssignmentCreate

class AssignmentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def assign_teacher(self, req: TeacherAssignmentCreate, author_id: Optional[str] = None) -> Dict:
        # Check duplicate assignment
        chk_stmt = text("""
            SELECT id FROM acad.teacher_assignments
            WHERE teacher_id = :teacher_id AND class_section_id = :class_id
              AND subject_id = :subject_id AND academic_year_id = :year_id
        """)
        res = await self.db.execute(
            chk_stmt,
            {
                "teacher_id": req.teacher_id,
                "class_id": req.class_section_id,
                "subject_id": req.subject_id,
                "year_id": req.academic_year_id,
            },
        )
        if res.first():
            raise ConflictError("Teacher is already assigned to this class and subject for the academic year")

        assignment_id = uuid.uuid4()
        insert_stmt = text("""
            INSERT INTO acad.teacher_assignments (
                id, teacher_id, class_section_id, subject_id,
                academic_year_id, is_primary, created_at
            ) VALUES (
                :id, :teacher_id, :class_id, :subject_id,
                :year_id, :is_primary, NOW()
            )
            RETURNING id, teacher_id, class_section_id, subject_id,
                      academic_year_id, is_primary, created_at
        """)
        ins_res = await self.db.execute(
            insert_stmt,
            {
                "id": assignment_id,
                "teacher_id": req.teacher_id,
                "class_id": req.class_section_id,
                "subject_id": req.subject_id,
                "year_id": req.academic_year_id,
                "is_primary": req.is_primary,
            },
        )
        row = ins_res.mappings().one()

        if author_id:
            await log_audit_event(
                self.db,
                user_id=author_id,
                action="TEACHER_ASSIGNED",
                entity_type="acad.teacher_assignments",
                entity_id=assignment_id,
                details={
                    "teacher_id": str(req.teacher_id),
                    "class_section_id": str(req.class_section_id),
                    "subject_id": str(req.subject_id),
                },
            )

        await self.db.commit()
        return dict(row)

    async def get_teacher_assignments(self, teacher_id: uuid.UUID) -> List[Dict]:
        stmt = text("""
            SELECT ta.id, ta.teacher_id, ta.class_section_id, ta.subject_id,
                   ta.academic_year_id, ta.is_primary, ta.created_at,
                   CONCAT(t.first_name, ' ', t.last_name) AS teacher_name,
                   t.teacher_code,
                   CONCAT(l.code, ' ', c.code, ' ', cs.stream) AS class_code,
                   s.code AS subject_code, s.name AS subject_name
            FROM acad.teacher_assignments ta
            JOIN people.teachers t ON t.id = ta.teacher_id
            JOIN acad.class_sections cs ON cs.id = ta.class_section_id
            JOIN acad.levels l ON l.id = cs.level_id
            JOIN acad.combinations c ON c.id = cs.combination_id
            JOIN acad.subjects s ON s.id = ta.subject_id
            WHERE ta.teacher_id = :teacher_id
            ORDER BY class_code ASC, s.code ASC
        """)
        res = await self.db.execute(stmt, {"teacher_id": teacher_id})
        return [dict(r) for r in res.mappings().all()]

    async def list_assignments_for_class(self, class_section_id: uuid.UUID) -> List[Dict]:
        stmt = text("""
            SELECT ta.id, ta.teacher_id, ta.class_section_id, ta.subject_id,
                   ta.academic_year_id, ta.is_primary, ta.created_at,
                   CONCAT(t.first_name, ' ', t.last_name) AS teacher_name,
                   t.teacher_code,
                   CONCAT(l.code, ' ', c.code, ' ', cs.stream) AS class_code,
                   s.code AS subject_code, s.name AS subject_name
            FROM acad.teacher_assignments ta
            JOIN people.teachers t ON t.id = ta.teacher_id
            JOIN acad.class_sections cs ON cs.id = ta.class_section_id
            JOIN acad.levels l ON l.id = cs.level_id
            JOIN acad.combinations c ON c.id = cs.combination_id
            JOIN acad.subjects s ON s.id = ta.subject_id
            WHERE ta.class_section_id = :class_id
            ORDER BY s.code ASC
        """)
        res = await self.db.execute(stmt, {"class_id": class_section_id})
        return [dict(r) for r in res.mappings().all()]
