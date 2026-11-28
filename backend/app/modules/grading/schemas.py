from typing import List, Optional
import uuid
from decimal import Decimal
from pydantic import BaseModel, ConfigDict

class GradeBoundaryResponse(BaseModel):
    grade: str
    min_percentage: Decimal
    max_percentage: Decimal
    description: Optional[str] = None
    gpa_points: Optional[Decimal] = None

class GradingScaleResponse(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    is_confirmed: bool
    boundaries: List[GradeBoundaryResponse] = []

    model_config = ConfigDict(from_attributes=True)

class CalculationProfileResponse(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    missing_policy: str
    rank_method: str
    rank_basis: str
    round_decimals: int
    is_confirmed: bool

    model_config = ConfigDict(from_attributes=True)
