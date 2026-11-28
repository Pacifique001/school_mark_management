from decimal import Decimal
from typing import Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError


class TemplatesService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_templates(self) -> List[Dict]:
        stmt = text("""
            SELECT id, academic_year_id, level_id, combination_id, name, period_kind, version, is_locked
            FROM assess.assessment_templates
            ORDER BY level_id ASC, name ASC
        """)
        res = await self.db.execute(stmt)
        templates = [dict(r) for r in res.mappings().all()]
        for t in templates:
            t["columns"] = await self.get_columns(t["id"])
        return templates

    async def get_template(self, template_id: int) -> Dict:
        stmt = text("""
            SELECT id, academic_year_id, level_id, combination_id, name, period_kind, version, is_locked
            FROM assess.assessment_templates
            WHERE id = :id
        """)
        res = await self.db.execute(stmt, {"id": template_id})
        row = res.mappings().first()
        if not row:
            raise NotFoundError("AssessmentTemplate", template_id)
        t = dict(row)
        t["columns"] = await self.get_columns(template_id)
        return t

    async def get_columns(self, template_id: int) -> List[Dict]:
        stmt = text("""
            SELECT tc.id, tc.subject_id, s.code AS subject_code, tc.sheet_header,
                   tc.max_mark, tc.entry_max, tc.sort_order, tc.is_optional,
                   tc.counts_in_total, tc.weight
            FROM assess.template_columns tc
            JOIN acad.subjects s ON s.id = tc.subject_id
            WHERE tc.template_id = :template_id
            ORDER BY tc.sort_order ASC
        """)
        res = await self.db.execute(stmt, {"template_id": template_id})
        return [dict(r) for r in res.mappings().all()]

    async def validate_template(self, template_id: int) -> Dict:
        template = await self.get_template(template_id)
        columns = template["columns"]

        computed_sum = sum((c["max_mark"] for c in columns if c["counts_in_total"]), Decimal("0"))
        warnings = []

        # Check for potential anomalies
        for col in columns:
            header = col["sheet_header"]
            max_mark = col["max_mark"]
            if "/" in header:
                try:
                    denom_str = header.split("/")[-1].strip()
                    # Check if number
                    denom_val = Decimal(denom_str)
                    if denom_val != max_mark:
                        warnings.append({
                            "subject_code": col["subject_code"],
                            "warning_type": "HEADER_MAX_MISMATCH",
                            "message": f"Header '{header}' indicates max {denom_val}, but column max is set to {max_mark}",
                        })
                except Exception:
                    pass

        return {
            "template_id": template_id,
            "name": template["name"],
            "total_columns": len(columns),
            "computed_sum_max_mark": computed_sum,
            "warnings": warnings,
            "is_valid": True,
        }
