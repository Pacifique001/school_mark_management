from typing import Dict, List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError
from app.core.audit import log_audit_event
from .schemas import AttendanceRecordCreate, DisciplineRecordCreate

class DisciplineService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def upsert_attendance(self, req: AttendanceRecordCreate, user_id: str) -> Dict:
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        stmt = text("""
            INSERT INTO people.attendance (
                enrollment_id, assessment_period_id, days_present, days_absent, recorded_by
            ) VALUES (
                :eid, :pid, :dp, :da, :uid
            )
            ON CONFLICT (enrollment_id, assessment_period_id)
            DO UPDATE SET
                days_present = EXCLUDED.days_present,
                days_absent = EXCLUDED.days_absent,
                recorded_by = EXCLUDED.recorded_by
            RETURNING enrollment_id, assessment_period_id, days_present, days_absent
        """)
        res = await self.db.execute(
            stmt,
            {
                "eid": req.enrollment_id,
                "pid": req.assessment_period_id,
                "dp": req.days_present,
                "da": req.days_absent,
                "uid": uid,
            },
        )
        row = res.mappings().one()

        await log_audit_event(
            self.db,
            user_id=uid,
            action="ATTENDANCE_RECORDED",
            resource_type="people.attendance",
            resource_id=str(req.enrollment_id),
            payload_after={"period_id": req.assessment_period_id, "present": req.days_present, "absent": req.days_absent},
        )

        await self.db.commit()
        return dict(row)

    async def get_class_attendance(self, class_section_id: uuid.UUID, assessment_period_id: int) -> List[Dict]:
        stmt = text("""
            SELECT a.enrollment_id, a.assessment_period_id, a.days_present, a.days_absent,
                   s.full_name AS student_name, s.admission_number
            FROM people.attendance a
            JOIN people.enrollments e ON e.id = a.enrollment_id
            JOIN people.students s ON s.id = e.student_id
            WHERE e.class_section_id = :cid AND a.assessment_period_id = :pid
            ORDER BY s.full_name ASC
        """)
        res = await self.db.execute(stmt, {"cid": class_section_id, "pid": assessment_period_id})
        return [dict(r) for r in res.mappings().all()]

    async def create_discipline_record(self, req: DisciplineRecordCreate, user_id: str) -> Dict:
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        record_id = uuid.uuid4()
        stmt = text("""
            INSERT INTO people.discipline_records (
                id, enrollment_id, occurred_on, category, description, action_taken, recorded_by, created_at
            ) VALUES (
                :id, :eid, :occurred_on, :category, :description, :action_taken, :uid, NOW()
            )
            RETURNING id, enrollment_id, occurred_on, category, description, action_taken, recorded_by, created_at
        """)
        res = await self.db.execute(
            stmt,
            {
                "id": record_id,
                "eid": req.enrollment_id,
                "occurred_on": req.occurred_on,
                "category": req.category,
                "description": req.description,
                "action_taken": req.action_taken,
                "uid": uid,
            },
        )
        row = res.mappings().one()

        await log_audit_event(
            self.db,
            user_id=uid,
            action="DISCIPLINE_RECORD_CREATED",
            resource_type="people.discipline_records",
            resource_id=str(record_id),
            payload_after={"category": req.category, "enrollment_id": str(req.enrollment_id)},
        )

        await self.db.commit()
        return dict(row)

    async def get_student_discipline_records(self, enrollment_id: uuid.UUID) -> List[Dict]:
        stmt = text("""
            SELECT d.id, d.enrollment_id, d.occurred_on, d.category, d.description,
                   d.action_taken, d.recorded_by, d.created_at,
                   s.full_name AS student_name, s.admission_number
            FROM people.discipline_records d
            JOIN people.enrollments e ON e.id = d.enrollment_id
            JOIN people.students s ON s.id = e.student_id
            WHERE d.enrollment_id = :eid
            ORDER BY d.occurred_on DESC
        """)
        res = await self.db.execute(stmt, {"eid": enrollment_id})
        return [dict(r) for r in res.mappings().all()]
