from typing import Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.pagination import PageParams, PaginatedResponse


class AuditService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_audit_logs(
        self, params: PageParams, entity: Optional[str] = None
    ) -> PaginatedResponse[Dict]:
        where = "WHERE 1=1"
        binds = {"limit": params.page_size, "offset": params.offset}
        if entity:
            where += " AND entity = :entity"
            binds["entity"] = entity

        count_stmt = text(f"SELECT COUNT(*) FROM ops.audit_logs {where}")
        c_res = await self.db.execute(count_stmt, binds)
        total = c_res.scalar() or 0

        stmt = text(f"""
            SELECT id, at, actor_id, actor_role, host(ip) as ip, action, entity, entity_id, before, after, reason
            FROM ops.audit_logs
            {where}
            ORDER BY at DESC
            LIMIT :limit OFFSET :offset
        """)
        res = await self.db.execute(stmt, binds)
        rows = [dict(r) for r in res.mappings().all()]
        return PaginatedResponse.create(rows, total, params)
