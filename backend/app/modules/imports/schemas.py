from typing import List, Optional
import uuid
from pydantic import BaseModel, Field

class RosterRowItem(BaseModel):
    roll_number: Optional[int] = None
    admission_number: str = Field(..., min_length=1, description="Student unique admission number (mandatory)")
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    gender: str = Field(..., pattern="^(M|F)$")
    guardian_phone: Optional[str] = None

class RosterImportRequest(BaseModel):
    class_section_id: uuid.UUID
    academic_year_id: uuid.UUID
    rows: List[RosterRowItem]

class RosterImportReport(BaseModel):
    total_processed: int
    created_students: int
    existing_students: int
    enrolled_students: int
    skipped_duplicates: int
    errors: List[str] = []
