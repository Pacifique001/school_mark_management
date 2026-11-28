from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel


class TemplateColumnResponse(BaseModel):
    id: int
    subject_id: int
    subject_code: str
    sheet_header: str
    max_mark: Decimal
    entry_max: Optional[Decimal] = None
    sort_order: int
    is_optional: bool = False
    counts_in_total: bool = True
    weight: Optional[Decimal] = None


class TemplateResponse(BaseModel):
    id: int
    academic_year_id: int
    level_id: int
    combination_id: int
    name: str
    period_kind: str
    version: int
    is_locked: bool
    columns: List[TemplateColumnResponse] = []


class TemplateValidationWarning(BaseModel):
    subject_code: str
    warning_type: str
    message: str


class TemplateValidateResponse(BaseModel):
    template_id: int
    name: str
    total_columns: int
    computed_sum_max_mark: Decimal
    warnings: List[TemplateValidationWarning] = []
    is_valid: bool = True
