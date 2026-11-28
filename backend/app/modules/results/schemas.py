from datetime import datetime
from typing import Optional, List, Dict, Any
import uuid
from decimal import Decimal
from pydantic import BaseModel, ConfigDict

class ResultRunCreate(BaseModel):
    class_section_id: uuid.UUID
    term_id: uuid.UUID
    missing_policy: Optional[str] = "BLOCK_RESULT"

class TermSubjectScoreDetail(BaseModel):
    subject_code: str
    subject_name: Optional[str] = None
    ca_score: Optional[Decimal] = None
    ca_max: Decimal
    exam_score: Optional[Decimal] = None
    exam_max: Decimal
    final_score: Optional[Decimal] = None
    final_max: Decimal
    percentage: Optional[Decimal] = None
    grade: Optional[str] = None

class StudentTermResultResponse(BaseModel):
    enrollment_id: uuid.UUID
    student_id: uuid.UUID
    admission_number: str
    student_name: str
    roll_number: Optional[int] = None
    total_obtained: Optional[Decimal] = None
    total_possible: Decimal
    percentage: Optional[Decimal] = None
    grade: Optional[str] = None
    rank: Optional[int] = None
    completeness_status: str
    is_complete: bool
    subject_results: List[TermSubjectScoreDetail] = []

class ResultRunResponse(BaseModel):
    id: uuid.UUID
    class_section_id: uuid.UUID
    term_id: uuid.UUID
    calculation_profile_id: Optional[uuid.UUID] = None
    grading_scale_id: Optional[uuid.UUID] = None
    run_number: int
    is_live: bool
    state: str
    total_students: int
    complete_students: int
    blocked_students: int
    created_at: datetime
    published_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class ClassRankBoardResponse(BaseModel):
    run: ResultRunResponse
    results: List[StudentTermResultResponse] = []
