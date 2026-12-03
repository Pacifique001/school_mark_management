from datetime import datetime
from typing import Optional, List, Dict, Any
import uuid
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict

class MarkCellInput(BaseModel):
    enrollment_id: uuid.UUID
    entered_value: Optional[str] = Field(None, description="Raw entered string e.g. '28,43' or '65'")
    flag: str = Field("PRESENT", pattern="^(PRESENT|ABSENT|EXCUSED|EXEMPT|MALPRACTICE)$")
    remarks: Optional[str] = None

class BatchMarksInput(BaseModel):
    assessment_id: uuid.UUID
    marks: List[MarkCellInput]

class MarkCellResponse(BaseModel):
    assessment_id: uuid.UUID
    enrollment_id: uuid.UUID
    entered_value: Optional[str] = None
    score: Optional[Decimal] = None
    flag: str
    remarks: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class StudentMarkRow(BaseModel):
    enrollment_id: uuid.UUID
    student_id: uuid.UUID
    admission_number: str
    student_name: str
    roll_number: Optional[int] = None
    marks: Dict[str, Optional[MarkCellResponse]] = {}
