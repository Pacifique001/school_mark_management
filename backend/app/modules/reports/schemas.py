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


class TermMarkCell(BaseModel):
    ts: Optional[float] = None
    ex: Optional[float] = None
    tot: Optional[float] = None
    gr: str = "-"


class ProgressiveSubjectRow(BaseModel):
    subject_id: int
    code: str
    name: str
    section: str = "core"  # "core" | "optional"
    max_ts: float
    max_ex: float
    max_tot: float
    max_gr: int = 6
    term1: TermMarkCell
    term2: TermMarkCell
    term3: TermMarkCell
    annual_tot: Optional[float] = None
    annual_max: float
    annual_pct: Optional[float] = None
    annual_gr: str = "-"
    second_sitting: str = ""


class ProgressiveTotals(BaseModel):
    max_ts: float
    max_ex: float
    max_tot: float
    max_gr: int
    t1_ts: Optional[float] = None
    t1_ex: Optional[float] = None
    t1_tot: Optional[float] = None
    t1_gr: Optional[int] = None
    t1_pct: str = "-"
    t1_pos: str = "-"
    t2_ts: Optional[float] = None
    t2_ex: Optional[float] = None
    t2_tot: Optional[float] = None
    t2_gr: Optional[int] = None
    t2_pct: str = "-"
    t2_pos: str = "-"
    t3_ts: Optional[float] = None
    t3_ex: Optional[float] = None
    t3_tot: Optional[float] = None
    t3_gr: Optional[int] = None
    t3_pct: str = "-"
    t3_pos: str = "-"
    ann_tot: Optional[float] = None
    ann_max: float
    ann_pct: str = "-"
    ann_gr: Optional[int] = None
    ann_pos: str = "-"


class ProgressiveReportResponse(BaseModel):
    academic_year: str
    class_id: int
    class_name: str
    student_id: str
    enrollment_id: str
    student_name: str
    registration_number: str
    subjects: List[ProgressiveSubjectRow]
    totals: ProgressiveTotals
    first_decision: str = ""
    final_decision: str = ""
    date_str: str
    headmaster: str = "Br Gaston NZASABIMFURA"


class ClassStudentOption(BaseModel):
    enrollment_id: str
    student_id: str
    full_name: str
    admission_no: Optional[str] = None


class ReportClassOption(BaseModel):
    id: int
    display_name: str
