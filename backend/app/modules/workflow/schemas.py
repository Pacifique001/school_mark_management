from typing import Optional, List
from datetime import datetime
import uuid
from pydantic import BaseModel, ConfigDict, Field

class WorkflowActionRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    comment: Optional[str] = None

class WorkflowReopenRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    reason: str = Field(..., min_length=5, description="Audited formal justification for reopening marks")

class ApprovalRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    assessment_id: Optional[uuid.UUID] = None
    class_id: Optional[int] = None
    from_state: str
    to_state: str
    changed_by: uuid.UUID
    changer_name: Optional[str] = None
    comment: Optional[str] = None
    created_at: datetime
