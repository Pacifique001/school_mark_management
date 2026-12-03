from typing import Dict, List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError, ConflictError
from app.core.security import hash_password
from app.core.audit import log_audit_event
from .schemas import TeacherCreateRequest, TeacherUpdateRequest


class TeacherService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_teacher(self, req: TeacherCreateRequest, author_id: Optional[str] = None) -> Dict:
        username_clean = req.username.strip().lower()
        email_clean = str(req.email).strip().lower() if req.email else None
        staff_clean = req.staff_no.strip() if req.staff_no and req.staff_no.strip() else None

        # Check username/email conflict
        chk_user = await self.db.execute(
            text("SELECT id FROM iam.users WHERE username = :u"),
            {"u": username_clean},
        )
        if chk_user.first():
            raise ConflictError(f"User with username '{username_clean}' already exists")

        if email_clean:
            chk_email = await self.db.execute(
                text("SELECT id FROM iam.users WHERE email = :e"),
                {"e": email_clean},
            )
            if chk_email.first():
                raise ConflictError(f"User with email '{email_clean}' already exists")

        if staff_clean:
            chk_staff = await self.db.execute(
                text("SELECT id FROM people.teachers WHERE staff_no = :s"),
                {"s": staff_clean},
            )
            if chk_staff.first():
                raise ConflictError(f"Teacher with staff number '{staff_clean}' already exists")

        user_id = uuid.uuid4()
        teacher_id = uuid.uuid4()
        pw_hash = hash_password(req.password)

        await self.db.execute(
            text("""
                INSERT INTO iam.users (id, username, email, phone, full_name, password_hash, is_active, must_change_password)
                VALUES (:id, :username, :email, :phone, :full_name, :pw, :active, TRUE)
            """),
            {
                "id": user_id,
                "username": username_clean,
                "email": email_clean,
                "phone": req.phone.strip() if req.phone else None,
                "full_name": req.full_name.strip(),
                "pw": pw_hash,
                "active": req.is_active,
            },
        )

        # Assign TEACHER role
        role_res = await self.db.execute(text("SELECT id FROM iam.roles WHERE code = 'TEACHER'"))
        role_id = role_res.scalar()
        if role_id:
            await self.db.execute(
                text("INSERT INTO iam.user_roles (user_id, role_id) VALUES (:uid, :rid) ON CONFLICT DO NOTHING"),
                {"uid": user_id, "rid": role_id},
            )

        await self.db.execute(
            text("""
                INSERT INTO people.teachers (id, user_id, staff_no, is_active)
                VALUES (:id, :uid, :staff_no, :active)
            """),
            {
                "id": teacher_id,
                "uid": user_id,
                "staff_no": staff_clean,
                "active": req.is_active,
            },
        )

        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="TEACHER_CREATED",
                resource_type="people.teachers",
                resource_id=str(teacher_id),
                payload_after={"username": username_clean, "staff_no": staff_clean, "full_name": req.full_name.strip()},
            )

        await self.db.commit()
        return await self.get_teacher(teacher_id)

    async def get_teacher(self, teacher_id: uuid.UUID) -> Dict:
        stmt = text("""
            SELECT t.id, t.user_id, t.staff_no, u.username, u.full_name, u.email, u.phone, t.is_active
            FROM people.teachers t
            JOIN iam.users u ON u.id = t.user_id
            WHERE t.id = :id
        """)
        res = await self.db.execute(stmt, {"id": teacher_id})
        row = res.mappings().first()
        if not row:
            raise NotFoundError(f"Teacher '{teacher_id}' not found")
        return dict(row)

    async def list_teachers(self, active_only: bool = True) -> List[Dict]:
        query = """
            SELECT t.id, t.user_id, t.staff_no, u.username, u.full_name, u.email, u.phone, t.is_active
            FROM people.teachers t
            JOIN iam.users u ON u.id = t.user_id
        """
        if active_only:
            query += " WHERE t.is_active = TRUE"
        query += " ORDER BY u.full_name ASC"

        res = await self.db.execute(text(query))
        return [dict(r) for r in res.mappings().all()]

    async def update_teacher(
        self, teacher_id: uuid.UUID, req: TeacherUpdateRequest, author_id: Optional[str] = None
    ) -> Dict:
        current = await self.get_teacher(teacher_id)
        user_id = current["user_id"]

        if req.staff_no is not None:
            staff_clean = req.staff_no.strip() or None
            if staff_clean and staff_clean != current["staff_no"]:
                chk = await self.db.execute(
                    text("SELECT id FROM people.teachers WHERE staff_no = :s AND id != :id"),
                    {"s": staff_clean, "id": teacher_id},
                )
                if chk.first():
                    raise ConflictError(f"Staff number '{staff_clean}' is already in use")
            await self.db.execute(
                text("UPDATE people.teachers SET staff_no = :s WHERE id = :id"),
                {"s": staff_clean, "id": teacher_id},
            )

        if req.is_active is not None:
            await self.db.execute(
                text("UPDATE people.teachers SET is_active = :a WHERE id = :id"),
                {"a": req.is_active, "id": teacher_id},
            )
            await self.db.execute(
                text("UPDATE iam.users SET is_active = :a, updated_at = NOW() WHERE id = :uid"),
                {"a": req.is_active, "uid": user_id},
            )

        user_updates = []
        user_params: Dict = {"uid": user_id}
        if req.full_name is not None:
            user_updates.append("full_name = :fn")
            user_params["fn"] = req.full_name.strip()
        if req.email is not None:
            user_updates.append("email = :em")
            user_params["em"] = str(req.email).strip().lower()
        if req.phone is not None:
            user_updates.append("phone = :ph")
            user_params["ph"] = req.phone.strip() or None

        if user_updates:
            user_updates.append("updated_at = NOW()")
            await self.db.execute(
                text(f"UPDATE iam.users SET {', '.join(user_updates)} WHERE id = :uid"),
                user_params,
            )

        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="TEACHER_UPDATED",
                resource_type="people.teachers",
                resource_id=str(teacher_id),
                payload_after=req.model_dump(exclude_none=True),
            )

        await self.db.commit()
        return await self.get_teacher(teacher_id)

    async def delete_teacher(self, teacher_id: uuid.UUID, author_id: Optional[str] = None) -> None:
        current = await self.get_teacher(teacher_id)
        user_id = current["user_id"]

        await self.db.execute(
            text("DELETE FROM people.teacher_assignments WHERE teacher_id = :tid"),
            {"tid": teacher_id},
        )
        await self.db.execute(
            text("UPDATE acad.classes SET class_teacher_id = NULL WHERE class_teacher_id = :tid"),
            {"tid": teacher_id},
        )
        await self.db.execute(
            text("DELETE FROM people.teachers WHERE id = :tid"),
            {"tid": teacher_id},
        )
        await self.db.execute(
            text("UPDATE iam.users SET is_active = FALSE, updated_at = NOW() WHERE id = :uid"),
            {"uid": user_id},
        )

        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="TEACHER_DELETED",
                resource_type="people.teachers",
                resource_id=str(teacher_id),
                payload_before={"full_name": current["full_name"], "staff_no": current["staff_no"]},
            )
        await self.db.commit()
