from datetime import datetime
from typing import Optional, List, Dict
import uuid
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict

class SelectionItemCreate(BaseModel):
    assessment_id: uuid.UUID
    weight: Decimal = Field(Decimal("1.000"), gt=0, decimal_places=3)
    sequence_order: int = Field(1, ge=1)

class SelectionItemResponse(BaseModel):
    id: uuid.UUID
    selection_id: uuid.UUID
    assessment_id: uuid.UUID
    weight: Decimal
    sequence_order: int
    assessment_name: Optional[str] = None
    assessment_max: Optional[Decimal] = None
    assessment_state: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class StudentSelectionOverrideCreate(BaseModel):
    enrollment_id: uuid.UUID
    item_ids: List[uuid.UUID]
    override_reason: str = Field(..., min_length=5)

class StudentSelectionOverrideResponse(BaseModel):
    id: uuid.UUID
    selection_id: uuid.UUID
    enrollment_id: uuid.UUID
    override_reason: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class FinalMarkSelectionCreate(BaseModel):
    class_section_id: uuid.UUID
    subject_id: uuid.UUID
    term_id: uuid.UUID
    method: str = Field(..., pattern="^(SINGLE|AVERAGE|SUM|BEST_N|WEIGHTED)$")
    best_n_count: Optional[int] = Field(None, ge=1)
    contributes_max: Decimal = Field(..., gt=0, decimal_places=3)
    justification: Optional[str] = None
    items: List[SelectionItemCreate] = []

class FinalMarkSelectionResponse(BaseModel):
    id: uuid.UUID
    class_section_id: uuid.UUID
    subject_id: uuid.UUID
    term_id: uuid.UUID
    method: str
    best_n_count: Optional[int] = None
    contributes_max: Decimal
    justification: Optional[str] = None
    state: str
    created_at: datetime
    updated_at: datetime
    items: List[SelectionItemResponse] = []

    model_config = ConfigDict(from_attributes=True)

class SelectionStudentPreview(BaseModel):
    enrollment_id: uuid.UUID
    student_name: str
    admission_number: str
    computed_score: Optional[Decimal] = None
    contributes_max: Decimal
    percentage: Optional[Decimal] = None
    contributing_item_names: List[str] = []

class SelectionPreviewResponse(BaseModel):
    selection_id: uuid.UUID
    method: str
    contributes_max: Decimal
    students: List[SelectionStudentPreview] = []
