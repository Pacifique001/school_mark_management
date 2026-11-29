from typing import Dict, List, Optional, Any
import uuid
import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError

class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_notification(
        self,
        user_id: uuid.UUID,
        kind: str,
        payload: Dict[str, Any],
    ) -> Dict:
        notif_id = uuid.uuid4()
        stmt = text("""
            INSERT INTO ops.notifications (id, user_id, kind, payload, created_at)
            VALUES (:id, :uid, :kind, :payload, NOW())
            RETURNING id, user_id, kind, payload, read_at, created_at
        """)
        res = await self.db.execute(
            stmt,
            {"id": notif_id, "uid": user_id, "kind": kind, "payload": json.dumps(payload)},
        )
        row = res.mappings().one()
        await self.db.commit()
        return dict(row)

    async def get_user_notifications(self, user_id: str, unread_only: bool = False) -> List[Dict]:
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        query = "SELECT id, user_id, kind, payload, read_at, created_at FROM ops.notifications WHERE user_id = :uid"
        if unread_only:
            query += " AND read_at IS NULL"
        query += " ORDER BY created_at DESC LIMIT 50"

        res = await self.db.execute(text(query), {"uid": uid})
        rows = res.mappings().all()
        return [dict(r) for r in rows]

    async def mark_read(self, notification_id: uuid.UUID, user_id: str) -> Dict:
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        stmt = text("""
            UPDATE ops.notifications
            SET read_at = NOW()
            WHERE id = :id AND user_id = :uid
            RETURNING id, user_id, kind, payload, read_at, created_at
        """)
        res = await self.db.execute(stmt, {"id": notification_id, "uid": uid})
        row = res.mappings().first()
        if not row:
            raise NotFoundError(f"Notification '{notification_id}' not found")
        await self.db.commit()
        return dict(row)
