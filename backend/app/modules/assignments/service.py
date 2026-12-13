from typing import Dict, List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError, ConflictError
from app.core.audit import log_audit_event
from .schemas import TeacherAssignmentCreate, TeacherAssignmentUpdate


class AssignmentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _ensure_subject_unassigned_in_class(
        self,
        class_id: int,
        subject_id: int,
        teacher_id: uuid.UUID,
        exclude_assignment_id: Optional[uuid.UUID] = None,
    ) -> None:
        stmt = text("""
            SELECT ta.id, ta.teacher_id, u.full_name AS teacher_name,
                   c.display_name AS class_name, s.name AS subject_name
            FROM people.teacher_assignments ta
            JOIN acad.subjects s ON s.id = ta.subject_id
            JOIN acad.subjects target_s ON target_s.id = :sid
            JOIN acad.classes c ON c.id = ta.class_id
            JOIN people.teachers t ON t.id = ta.teacher_id
            JOIN iam.users u ON u.id = t.user_id
            WHERE ta.class_id = :cid
              AND (ta.subject_id = :sid OR LOWER(TRIM(s.name)) = LOWER(TRIM(target_s.name)))
              AND (CAST(:exclude_id AS UUID) IS NULL OR ta.id != CAST(:exclude_id AS UUID))
            LIMIT 1
        """)
        res = await self.db.execute(
            stmt,
            {
                "cid": class_id,
                "sid": subject_id,
                "exclude_id": exclude_assignment_id,
            },
        )
        existing = res.mappings().first()
        if existing:
            if str(existing["teacher_id"]) == str(teacher_id):
                raise ConflictError(
                    f"This teacher is already assigned to {existing['subject_name']} in {existing['class_name']}"
                )
            raise ConflictError(
                f"Cannot assign {existing['subject_name']} in {existing['class_name']}: already assigned to {existing['teacher_name']}. Unassign or reassign that teacher first."
            )

    async def assign_teacher(self, req: TeacherAssignmentCreate, author_id: Optional[str] = None) -> Dict:
        await self._ensure_subject_unassigned_in_class(
            class_id=req.class_id,
            subject_id=req.subject_id,
            teacher_id=req.teacher_id,
        )

        assignment_id = uuid.uuid4()
        insert_stmt = text("""
            INSERT INTO people.teacher_assignments (
                id, teacher_id, class_id, subject_id, valid_from_period, valid_to_period
            ) VALUES (
                :id, :teacher_id, :class_id, :subject_id, :vfrom, :vto
            )
            RETURNING id, teacher_id, class_id, subject_id, valid_from_period, valid_to_period
        """)
        ins_res = await self.db.execute(
            insert_stmt,
            {
                "id": assignment_id,
                "teacher_id": req.teacher_id,
                "class_id": req.class_id,
                "subject_id": req.subject_id,
                "vfrom": req.valid_from_period,
                "vto": req.valid_to_period,
            },
        )
        row = ins_res.mappings().one()

        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="TEACHER_ASSIGNED",
                resource_type="people.teacher_assignments",
                resource_id=str(assignment_id),
                payload_after={
                    "teacher_id": str(req.teacher_id),
                    "class_id": req.class_id,
                    "subject_id": req.subject_id,
                },
            )

        await self.db.commit()
        return dict(row)

    async def list_all_assignments(self) -> List[Dict]:
        stmt = text("""
            SELECT ta.id, ta.teacher_id, ta.class_id, ta.subject_id,
                   ta.valid_from_period, ta.valid_to_period,
                   u.full_name AS teacher_name, t.staff_no,
                   c.display_name AS class_name,
                   s.code AS subject_code, s.name AS subject_name
            FROM people.teacher_assignments ta
            JOIN people.teachers t ON t.id = ta.teacher_id
            JOIN iam.users u ON u.id = t.user_id
            JOIN acad.classes c ON c.id = ta.class_id
            JOIN acad.subjects s ON s.id = ta.subject_id
            ORDER BY c.display_name ASC, s.code ASC, u.full_name ASC
        """)
        res = await self.db.execute(stmt)
        return [dict(r) for r in res.mappings().all()]

    async def get_teacher_assignments(self, teacher_id: uuid.UUID) -> List[Dict]:
        stmt = text("""
            SELECT ta.id, ta.teacher_id, ta.class_id, ta.subject_id,
                   ta.valid_from_period, ta.valid_to_period,
                   u.full_name AS teacher_name, t.staff_no,
                   c.display_name AS class_name,
                   s.code AS subject_code, s.name AS subject_name
            FROM people.teacher_assignments ta
            JOIN people.teachers t ON t.id = ta.teacher_id
            JOIN iam.users u ON u.id = t.user_id
            JOIN acad.classes c ON c.id = ta.class_id
            JOIN acad.subjects s ON s.id = ta.subject_id
            WHERE ta.teacher_id = :teacher_id
            ORDER BY c.display_name ASC, s.code ASC
        """)
        res = await self.db.execute(stmt, {"teacher_id": teacher_id})
        return [dict(r) for r in res.mappings().all()]

    async def list_assignments_for_class(self, class_id: int) -> List[Dict]:
        stmt = text("""
            SELECT ta.id, ta.teacher_id, ta.class_id, ta.subject_id,
                   ta.valid_from_period, ta.valid_to_period,
                   u.full_name AS teacher_name, t.staff_no,
                   c.display_name AS class_name,
                   s.code AS subject_code, s.name AS subject_name
            FROM people.teacher_assignments ta
            JOIN people.teachers t ON t.id = ta.teacher_id
            JOIN iam.users u ON u.id = t.user_id
            JOIN acad.classes c ON c.id = ta.class_id
            JOIN acad.subjects s ON s.id = ta.subject_id
            WHERE ta.class_id = :class_id
            ORDER BY s.code ASC
        """)
        res = await self.db.execute(stmt, {"class_id": class_id})
        return [dict(r) for r in res.mappings().all()]

    async def update_assignment(
        self, assignment_id: uuid.UUID, req: TeacherAssignmentUpdate, author_id: Optional[str] = None
    ) -> Dict:
        cur_res = await self.db.execute(
            text("SELECT id, teacher_id, class_id, subject_id, valid_from_period, valid_to_period FROM people.teacher_assignments WHERE id = :id"),
            {"id": assignment_id},
        )
        current = cur_res.mappings().first()
        if not current:
            raise NotFoundError(f"Assignment '{assignment_id}' not found")

        new_tid = req.teacher_id or current["teacher_id"]
        new_cid = req.class_id if req.class_id is not None else current["class_id"]
        new_sid = req.subject_id if req.subject_id is not None else current["subject_id"]

        await self._ensure_subject_unassigned_in_class(
            class_id=new_cid,
            subject_id=new_sid,
            teacher_id=new_tid,
            exclude_assignment_id=assignment_id,
        )

        upd = await self.db.execute(
            text("""
                UPDATE people.teacher_assignments
                SET teacher_id = :tid, class_id = :cid, subject_id = :sid
                WHERE id = :id
                RETURNING id, teacher_id, class_id, subject_id, valid_from_period, valid_to_period
            """),
            {"tid": new_tid, "cid": new_cid, "sid": new_sid, "id": assignment_id},
        )
        row = upd.mappings().one()

        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="TEACHER_ASSIGNMENT_UPDATED",
                resource_type="people.teacher_assignments",
                resource_id=str(assignment_id),
                payload_before={"teacher_id": str(current["teacher_id"]), "class_id": current["class_id"], "subject_id": current["subject_id"]},
                payload_after={"teacher_id": str(new_tid), "class_id": new_cid, "subject_id": new_sid},
            )
        await self.db.commit()
        return dict(row)

    async def remove_assignment(self, assignment_id: uuid.UUID, author_id: Optional[str] = None) -> None:
        await self.db.execute(
            text("UPDATE assess.assessments SET teacher_assignment_id = NULL WHERE teacher_assignment_id = :id"),
            {"id": assignment_id},
        )
        res = await self.db.execute(
            text("DELETE FROM people.teacher_assignments WHERE id = :id RETURNING id"),
            {"id": assignment_id},
        )
        if not res.first():
            raise NotFoundError(f"Assignment '{assignment_id}' not found")
        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="TEACHER_ASSIGNMENT_REMOVED",
                resource_type="people.teacher_assignments",
                resource_id=str(assignment_id),
            )
        await self.db.commit()
