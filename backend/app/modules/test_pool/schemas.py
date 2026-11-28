from datetime import date, datetime
from typing import Optional
import uuid
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict

class ExtraTestCreate(BaseModel):
    class_section_id: uuid.UUID
    assessment_period_id: uuid.UUID
    subject_id: uuid.UUID
    name: str = Field(..., max_length=150, description="Name e.g. 'CAT 1', 'Quiz 2', 'Mid-Term Practice'")
    max_mark: Decimal = Field(..., gt=0, decimal_places=3)
    entry_max: Optional[Decimal] = Field(None, gt=0, decimal_places=3)
    assessment_date: Optional[date] = None

class ExtraTestResponse(BaseModel):
    id: uuid.UUID
    class_section_id: uuid.UUID
    assessment_period_id: uuid.UUID
    subject_id: uuid.UUID
    name: str
    origin: str
    max_mark: Decimal
    entry_max: Optional[Decimal] = None
    state: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
