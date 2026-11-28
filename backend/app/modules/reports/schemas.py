from datetime import date
from typing import Optional, List
import uuid
from decimal import Decimal
from pydantic import BaseModel

class SubjectReportRow(BaseModel):
    subject_code: str
    subject_name: str
    ca_score: Optional[Decimal] = None
    ca_max: Decimal
    exam_score: Optional[Decimal] = None
    exam_max: Decimal
    total_score: Optional[Decimal] = None
    total_max: Decimal
    percentage: Optional[Decimal] = None
    grade: Optional[str] = None
    remarks: Optional[str] = None

class StudentReportCardResponse(BaseModel):
    school_name: str
    school_code: str
    academic_year: str
    term_name: str
    student_name: str
    admission_number: str
    class_name: str
    roll_number: Optional[int] = None
    subjects: List[SubjectReportRow] = []
    total_obtained: Optional[Decimal] = None
    total_possible: Decimal
    overall_percentage: Optional[Decimal] = None
    overall_grade: Optional[str] = None
    class_rank: Optional[int] = None
    total_students: int
    conduct_remarks: Optional[str] = "Good conduct and disciplined participation."
    principal_remarks: Optional[str] = "Promising academic performance. Encouraged to maintain efforts."
    issue_date: date
