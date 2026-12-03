from typing import Dict, List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError, ConflictError
from app.core.audit import log_audit_event


class AcademicService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # Academic Years
    async def list_academic_years(self) -> List[Dict]:
        stmt = text("SELECT id, label, starts_on, ends_on, status FROM acad.academic_years ORDER BY starts_on DESC")
        res = await self.db.execute(stmt)
        return [dict(r) for r in res.mappings().all()]

    async def create_academic_year(self, data: Dict, user_id: Optional[uuid.UUID] = None) -> Dict:
        stmt = text("""
            INSERT INTO acad.academic_years (label, starts_on, ends_on, status)
            VALUES (:label, :starts_on, :ends_on, CAST(:status AS acad.year_status))
            RETURNING id, label, starts_on, ends_on, status
        """)
        res = await self.db.execute(stmt, data)
        await log_audit_event(self.db, user_id, "CREATE", "ACADEMIC_YEAR", str(data["label"]), payload_after=data)
        await self.db.commit()
        return dict(res.mappings().first())

    # Terms
    async def list_terms(self, year_id: Optional[int] = None) -> List[Dict]:
        where = "WHERE 1=1"
        binds = {}
        if year_id:
            where += " AND academic_year_id = :year_id"
            binds["year_id"] = year_id
        stmt = text(f"SELECT id, academic_year_id, number, name, starts_on, ends_on FROM acad.terms {where} ORDER BY number ASC")
        res = await self.db.execute(stmt, binds)
        return [dict(r) for r in res.mappings().all()]

    async def create_term(self, data: Dict, user_id: Optional[uuid.UUID] = None) -> Dict:
        stmt = text("""
            INSERT INTO acad.terms (academic_year_id, number, name, starts_on, ends_on)
            VALUES (:academic_year_id, :number, :name, :starts_on, :ends_on)
            RETURNING id, academic_year_id, number, name, starts_on, ends_on
        """)
        res = await self.db.execute(stmt, data)
        await self.db.commit()
        return dict(res.mappings().first())

    # Periods
    async def list_periods(self, term_id: Optional[int] = None) -> List[Dict]:
        where = "WHERE 1=1"
        binds = {}
        if term_id:
            where += " AND term_id = :term_id"
            binds["term_id"] = term_id
        stmt = text(f"SELECT id, term_id, kind, sequence, label, marks_deadline, status FROM acad.assessment_periods {where} ORDER BY sequence ASC")
        res = await self.db.execute(stmt, binds)
        return [dict(r) for r in res.mappings().all()]

    # Levels
    async def list_levels(self) -> List[Dict]:
        stmt = text("SELECT id, name FROM acad.levels ORDER BY id ASC")
        res = await self.db.execute(stmt)
        return [dict(r) for r in res.mappings().all()]

    # Combinations
    async def list_combinations(self) -> List[Dict]:
        stmt = text("SELECT id, code, name, is_active FROM acad.combinations ORDER BY code ASC")
        res = await self.db.execute(stmt)
        return [dict(r) for r in res.mappings().all()]

    async def create_combination(self, data: Dict, user_id: Optional[uuid.UUID] = None) -> Dict:
        stmt = text("""
            INSERT INTO acad.combinations (code, name, is_active)
            VALUES (:code, :name, :is_active)
            RETURNING id, code, name, is_active
        """)
        res = await self.db.execute(stmt, data)
        await self.db.commit()
        return dict(res.mappings().first())

    async def update_combination(self, comb_id: int, data: Dict) -> Dict:
        sets = [f"{k} = :{k}" for k, v in data.items() if v is not None]
        if sets:
            params = {k: v for k, v in data.items() if v is not None}
            params["id"] = comb_id
            res = await self.db.execute(
                text(f"UPDATE acad.combinations SET {', '.join(sets)} WHERE id = :id RETURNING id, code, name, is_active"),
                params,
            )
            row = res.mappings().first()
            if not row:
                raise NotFoundError(f"Combination {comb_id} not found")
            await self.db.commit()
            return dict(row)
        res = await self.db.execute(text("SELECT id, code, name, is_active FROM acad.combinations WHERE id = :id"), {"id": comb_id})
        row = res.mappings().first()
        if not row:
            raise NotFoundError(f"Combination {comb_id} not found")
        return dict(row)

    async def delete_combination(self, comb_id: int) -> None:
        res = await self.db.execute(text("DELETE FROM acad.combinations WHERE id = :id RETURNING id"), {"id": comb_id})
        if not res.first():
            raise NotFoundError(f"Combination {comb_id} not found")
        await self.db.commit()

    # Classes
    async def list_classes(self, year_id: Optional[int] = None) -> List[Dict]:
        where = "WHERE 1=1"
        binds = {}
        if year_id:
            where += " AND c.academic_year_id = :year_id"
            binds["year_id"] = year_id
        stmt = text(f"""
            SELECT c.id, c.academic_year_id, c.level_id, c.combination_id, c.stream, c.display_name, c.class_teacher_id
            FROM acad.classes c
            {where}
            ORDER BY c.level_id ASC, c.display_name ASC
        """)
        res = await self.db.execute(stmt, binds)
        return [dict(r) for r in res.mappings().all()]

    async def create_class(self, data: Dict, user_id: Optional[uuid.UUID] = None) -> Dict:
        stmt = text("""
            INSERT INTO acad.classes (academic_year_id, level_id, combination_id, stream, display_name, class_teacher_id)
            VALUES (:academic_year_id, :level_id, :combination_id, :stream, :display_name, :class_teacher_id)
            RETURNING id, academic_year_id, level_id, combination_id, stream, display_name, class_teacher_id
        """)
        res = await self.db.execute(stmt, data)
        await self.db.commit()
        return dict(res.mappings().first())

    async def update_class(self, class_id: int, data: Dict) -> Dict:
        sets = [f"{k} = :{k}" for k, v in data.items() if v is not None]
        if sets:
            params = {k: v for k, v in data.items() if v is not None}
            params["id"] = class_id
            res = await self.db.execute(
                text(f"UPDATE acad.classes SET {', '.join(sets)} WHERE id = :id RETURNING id, academic_year_id, level_id, combination_id, stream, display_name, class_teacher_id"),
                params,
            )
            row = res.mappings().first()
            if not row:
                raise NotFoundError(f"Class {class_id} not found")
            await self.db.commit()
            return dict(row)
        res = await self.db.execute(text("SELECT id, academic_year_id, level_id, combination_id, stream, display_name, class_teacher_id FROM acad.classes WHERE id = :id"), {"id": class_id})
        row = res.mappings().first()
        if not row:
            raise NotFoundError(f"Class {class_id} not found")
        return dict(row)

    async def delete_class(self, class_id: int) -> None:
        res = await self.db.execute(text("DELETE FROM acad.classes WHERE id = :id RETURNING id"), {"id": class_id})
        if not res.first():
            raise NotFoundError(f"Class {class_id} not found")
        await self.db.commit()

    # Subjects
    async def list_subjects(self) -> List[Dict]:
        stmt = text("SELECT id, code, name, category, is_active FROM acad.subjects ORDER BY code ASC")
        res = await self.db.execute(stmt)
        return [dict(r) for r in res.mappings().all()]

    async def create_subject(self, data: Dict, user_id: Optional[uuid.UUID] = None) -> Dict:
        stmt = text("""
            INSERT INTO acad.subjects (code, name, category, is_active)
            VALUES (:code, :name, :category, :is_active)
            RETURNING id, code, name, category, is_active
        """)
        res = await self.db.execute(stmt, data)
        await self.db.commit()
        return dict(res.mappings().first())

    async def update_subject(self, subject_id: int, data: Dict) -> Dict:
        sets = [f"{k} = :{k}" for k, v in data.items() if v is not None]
        if sets:
            params = {k: v for k, v in data.items() if v is not None}
            params["id"] = subject_id
            res = await self.db.execute(
                text(f"UPDATE acad.subjects SET {', '.join(sets)} WHERE id = :id RETURNING id, code, name, category, is_active"),
                params,
            )
            row = res.mappings().first()
            if not row:
                raise NotFoundError(f"Subject {subject_id} not found")
            await self.db.commit()
            return dict(row)
        res = await self.db.execute(text("SELECT id, code, name, category, is_active FROM acad.subjects WHERE id = :id"), {"id": subject_id})
        row = res.mappings().first()
        if not row:
            raise NotFoundError(f"Subject {subject_id} not found")
        return dict(row)

    async def delete_subject(self, subject_id: int) -> None:
        res = await self.db.execute(text("DELETE FROM acad.subjects WHERE id = :id RETURNING id"), {"id": subject_id})
        if not res.first():
            raise NotFoundError(f"Subject {subject_id} not found")
        await self.db.commit()

    # Subject Aliases
    async def list_aliases(self) -> List[Dict]:
        stmt = text("""
            SELECT sa.alias, sa.subject_id, s.code AS subject_code
            FROM acad.subject_aliases sa
            JOIN acad.subjects s ON s.id = sa.subject_id
            ORDER BY sa.alias ASC
        """)
        res = await self.db.execute(stmt)
        return [dict(r) for r in res.mappings().all()]
