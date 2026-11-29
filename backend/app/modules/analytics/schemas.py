from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict

class PrincipalMetricsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    total_students: int
    total_teachers: int
    total_classes: int
    assessments_published: int
    assessments_pending_approval: int
    assessments_in_draft: int
    completion_rate_pct: float
    top_students: List[Dict[str, Any]]
    struggling_students: List[Dict[str, Any]]

class DeanMetricsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    classes_monitored: int
    assessments_pending_verification: int
    assessments_returned: int
    missing_marks_count: int
    submission_progress_by_class: List[Dict[str, Any]]

class TeacherMetricsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    assigned_classes_count: int
    assigned_subjects_count: int
    assessments_in_draft: int
    assessments_submitted: int
    assessments_returned: int
    pending_tasks: List[Dict[str, Any]]

class StudentMetricsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    admission_number: str
    student_name: str
    class_name: str
    overall_percentage: Optional[float] = None
    rank: Optional[int] = None
    total_students_in_class: Optional[int] = None
    published_results: List[Dict[str, Any]]
