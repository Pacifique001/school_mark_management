from typing import Any, Dict, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text


async def log_audit_event(
    session: AsyncSession,
    user_id: Optional[uuid.UUID],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    payload_before: Optional[Dict[str, Any]] = None,
    payload_after: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> None:
    """
    Writes an append-only audit log entry into ops.audit_logs.
    """
    import json

    stmt = text("""
        INSERT INTO ops.audit_logs (
            actor_id, ip, action, entity, entity_id,
            before, after, at
        ) VALUES (
            :actor_id, CAST(:ip AS inet), :action, :entity, :entity_id,
            CAST(:before AS jsonb), CAST(:after AS jsonb), NOW()
        )
    """)

    await session.execute(
        stmt,
        {
            "actor_id": user_id,
            "ip": ip_address,
            "action": action,
            "entity": resource_type,
            "entity_id": str(resource_id) if resource_id else None,
            "before": json.dumps(payload_before, default=str) if payload_before else None,
            "after": json.dumps(payload_after, default=str) if payload_after else None,
        },
    )
