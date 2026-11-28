from datetime import datetime
from typing import Any, Dict, Optional
import uuid
from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    id: int
    at: datetime
    actor_id: Optional[uuid.UUID] = None
    actor_role: Optional[str] = None
    ip: Optional[str] = None
    action: str
    entity: str
    entity_id: Optional[str] = None
    before: Optional[Dict[str, Any]] = None
    after: Optional[Dict[str, Any]] = None
    reason: Optional[str] = None
