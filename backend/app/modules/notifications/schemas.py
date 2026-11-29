from typing import Optional, Dict, Any
from datetime import datetime
import uuid
from pydantic import BaseModel, ConfigDict

class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    user_id: uuid.UUID
    kind: str
    payload: Dict[str, Any]
    read_at: Optional[datetime] = None
    created_at: datetime
