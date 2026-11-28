from typing import Dict, List, Optional
import uuid
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from ttc_engine.profile import get_default_inferred_grading_scale, get_default_inferred_profile

class GradingService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_active_grading_scale(self) -> Dict:
        # Check DB grading_scales
        stmt = text("""
            SELECT id, code, name, is_confirmed
            FROM result.grading_scales
            WHERE is_active = TRUE
            LIMIT 1
        """)
        res = await self.db.execute(stmt)
        scale = res.mappings().first()

        if scale:
            b_stmt = text("""
                SELECT grade, min_percentage, max_percentage, description, gpa_points
                FROM result.grade_boundaries
                WHERE grading_scale_id = :sid
                ORDER BY min_percentage DESC
            """)
            b_res = await self.db.execute(b_stmt, {"sid": scale["id"]})
            boundaries = [dict(b) for b in b_res.mappings().all()]
            return {**dict(scale), "boundaries": boundaries}

        # Fallback to pure engine inferred default
        default_scale = get_default_inferred_grading_scale()
        return {
            "id": uuid.uuid4(),
            "code": default_scale.name,
            "name": default_scale.name,
            "is_confirmed": default_scale.is_confirmed,
            "boundaries": [
                {
                    "grade": b.grade,
                    "min_percentage": b.min_percentage,
                    "max_percentage": b.max_percentage,
                    "description": b.description,
                    "gpa_points": None,
                }
                for b in default_scale.boundaries
            ],
        }

    async def get_active_profile(self) -> Dict:
        stmt = text("""
            SELECT id, code, name, missing_policy, rank_method, rank_basis,
                   round_decimals, is_confirmed
            FROM result.calculation_profiles
            WHERE is_active = TRUE
            LIMIT 1
        """)
        res = await self.db.execute(stmt)
        row = res.mappings().first()
        if row:
            return dict(row)

        engine_prof = get_default_inferred_profile()
        return {
            "id": uuid.uuid4(),
            "code": engine_prof.name,
            "name": engine_prof.name,
            "missing_policy": engine_prof.missing_policy.value,
            "rank_method": engine_prof.rank_method.value,
            "rank_basis": engine_prof.rank_basis.value,
            "round_decimals": engine_prof.rounding_dp,
            "is_confirmed": engine_prof.is_confirmed,
        }
