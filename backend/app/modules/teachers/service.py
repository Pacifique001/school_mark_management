from typing import Dict, List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError, ConflictError
from app.core.audit import log_audit_event
from .schemas import TeacherCreateRequest, TeacherUpdateRequest

class TeacherService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_teacher(self, req: TeacherCreateRequest, author_id: Optional[str] = None) -> Dict:
        chk_stmt = text("SELECT id FROM people.teachers WHERE teacher_code = :code")
        res = await self.db.execute(chk_stmt, {"code": req.teacher_code})
        if res.first():
            raise ConflictError(f"Teacher with code '{req.teacher_code}' already exists")

        teacher_id = uuid.uuid4()
        insert_stmt = text("""
            INSERT INTO people.teachers (
                id, user_id, teacher_code, first_name, last_name,
                email, phone, specialization, is_active,
                created_at, updated_at
            ) VALUES (
                :id, :user_id, :teacher_code, :first_name, :last_name,
                :email, :phone, :specialization, :is_active,
                NOW(), NOW()
            )
            RETURNING id, user_id, teacher_code, first_name, last_name,
                      email, phone, specialization, is_active,
                      created_at, updated_at
        """)
        ins_res = await self.db.execute(
            insert_stmt,
            {
                "id": teacher_id,
                "user_id": req.user_id,
                "teacher_code": req.teacher_code.strip(),
                "first_name": req.first_name.strip(),
                "last_name": req.last_name.strip(),
                "email": str(req.email) if req.email else None,
                "phone": req.phone.strip() if req.phone else None,
                "specialization": req.specialization.strip() if req.specialization else None,
                "is_active": req.is_active,
            },
        )
        row = ins_res.mappings().one()

        if author_id:
            await log_audit_event(
                self.db,
                user_id=author_id,
                action="TEACHER_CREATED",
                entity_type="people.teachers",
                entity_id=teacher_id,
                details={"teacher_code": req.teacher_code},
            )

        await self.db.commit()
        return dict(row)

    async def get_teacher(self, teacher_id: uuid.UUID) -> Dict:
        stmt = text("""
            SELECT id, user_id, teacher_code, first_name, last_name,
                   email, phone, specialization, is_active,
                   created_at, updated_at
            FROM people.teachers
            WHERE id = :id
        """)
        res = await self.db.execute(stmt, {"id": teacher_id})
        row = res.mappings().first()
        if not row:
            raise NotFoundError(f"Teacher '{teacher_id}' not found")
        return dict(row)

    async def list_teachers(self, active_only: bool = True) -> List[Dict]:
        query = """
            SELECT id, user_id, teacher_code, first_name, last_name,
                   email, phone, specialization, is_active,
                   created_at, updated_at
            FROM people.teachers
        """
        if active_only:
            query += " WHERE is_active = TRUE"
        query += " ORDER BY last_name ASC, first_name ASC"

        res = await self.db.execute(text(query))
        return [dict(r) for r in res.mappings().all()]
