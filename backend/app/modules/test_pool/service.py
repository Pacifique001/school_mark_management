from typing import Dict, List, Optional
import uuid
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.audit import log_audit_event
from .schemas import ExtraTestCreate

class TestPoolService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_extra_test(self, req: ExtraTestCreate, author_id: str) -> Dict:
        test_id = uuid.uuid4()
        insert_stmt = text("""
            INSERT INTO assess.assessments (
                id, class_section_id, assessment_period_id, subject_id,
                template_column_id, name, origin, max_mark, entry_max,
                weight, assessment_date, state, row_version, created_at, updated_at
            ) VALUES (
                :id, :class_id, :period_id, :subject_id,
                NULL, :name, 'TEACHER_ADDED', :max_mark, :entry_max,
                1.0, :adate, 'NOT_ENTERED', 1, NOW(), NOW()
            )
            RETURNING id, class_section_id, assessment_period_id, subject_id,
                      name, origin, max_mark, entry_max, state, created_at
        """)
        ins_res = await self.db.execute(
            insert_stmt,
            {
                "id": test_id,
                "class_id": req.class_section_id,
                "period_id": req.assessment_period_id,
                "subject_id": req.subject_id,
                "name": req.name,
                "max_mark": req.max_mark,
                "entry_max": req.entry_max,
                "adate": req.assessment_date,
            },
        )
        row = ins_res.mappings().one()

        await log_audit_event(
            self.db,
            user_id=author_id,
            action="EXTRA_TEST_CREATED",
            entity_type="assess.assessments",
            entity_id=test_id,
            details={"name": req.name, "origin": "TEACHER_ADDED"},
        )

        await self.db.commit()
        return dict(row)

    async def list_extra_tests(
        self,
        class_section_id: uuid.UUID,
        subject_id: uuid.UUID,
    ) -> List[Dict]:
        query = text("""
            SELECT id, class_section_id, assessment_period_id, subject_id,
                   name, origin, max_mark, entry_max, state, created_at
            FROM assess.assessments
            WHERE class_section_id = :class_id AND subject_id = :subject_id
              AND origin = 'TEACHER_ADDED'
            ORDER BY created_at ASC
        """)
        res = await self.db.execute(query, {"class_id": class_section_id, "subject_id": subject_id})
        return [dict(r) for r in res.mappings().all()]
