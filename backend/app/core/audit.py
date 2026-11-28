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
            id, user_id, action, resource_type, resource_id,
            payload_before, payload_after, ip_address, created_at
        ) VALUES (
            gen_random_uuid(), :user_id, :action, :resource_type, :resource_id,
            CAST(:payload_before AS jsonb), CAST(:payload_after AS jsonb), :ip_address, NOW()
        )
    """)

    await session.execute(
        stmt,
        {
            "user_id": user_id,
            "action": action,
            "resource_type": resource_type,
            "resource_id": str(resource_id) if resource_id else None,
            "payload_before": json.dumps(payload_before) if payload_before else None,
            "payload_after": json.dumps(payload_after) if payload_after else None,
            "ip_address": ip_address,
        },
    )
