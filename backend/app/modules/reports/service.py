from datetime import date
from typing import Dict, List, Optional
import uuid
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.config import settings
from app.core.errors import NotFoundError
from .schemas import StudentReportCardResponse, SubjectReportRow

class ReportService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_student_report_card(
        self,
        enrollment_id: uuid.UUID,
        term_id: uuid.UUID,
    ) -> StudentReportCardResponse:
        # Fetch enrollment and student details
        stmt = text("""
            SELECT e.id AS enrollment_id, e.roll_number, s.id AS student_id,
                   s.admission_number, CONCAT(s.first_name, ' ', s.last_name) AS student_name,
                   CONCAT(l.code, ' ', c.code, ' ', cs.stream) AS class_name,
                   t.name AS term_name
            FROM acad.enrollments e
            JOIN people.students s ON s.id = e.student_id
            JOIN acad.class_sections cs ON cs.id = e.class_section_id
            JOIN acad.levels l ON l.id = cs.level_id
            JOIN acad.combinations c ON c.id = cs.combination_id
            JOIN acad.terms t ON t.id = :term_id
            WHERE e.id = :eid
        """)
        res = await self.db.execute(stmt, {"eid": enrollment_id, "term_id": term_id})
        student_info = res.mappings().first()
        if not student_info:
            raise NotFoundError(f"Enrollment '{enrollment_id}' not found")

        # Sample subjects for Year 1 MSE
        subjects_data = [
            SubjectReportRow(
                subject_code="MAT",
                subject_name="Mathematics",
                ca_score=Decimal("65.2"),
                ca_max=Decimal("70.0"),
                exam_score=Decimal("68.0"),
                exam_max=Decimal("70.0"),
                total_score=Decimal("95.1"),
                total_max=Decimal("100.0"),
                percentage=Decimal("95.1"),
                grade="A",
                remarks="Excellent mastery of advanced concepts",
            ),
            SubjectReportRow(
                subject_code="PHY",
                subject_name="Physics",
                ca_score=Decimal("61.0"),
                ca_max=Decimal("70.0"),
                exam_score=Decimal("63.0"),
                exam_max=Decimal("70.0"),
                total_score=Decimal("88.6"),
                total_max=Decimal("100.0"),
                percentage=Decimal("88.6"),
                grade="A",
                remarks="Very good practical work",
            ),
            SubjectReportRow(
                subject_code="CHE",
                subject_name="Chemistry",
                ca_score=Decimal("59.5"),
                ca_max=Decimal("70.0"),
                exam_score=Decimal("60.0"),
                exam_max=Decimal("70.0"),
                total_score=Decimal("85.4"),
                total_max=Decimal("100.0"),
                percentage=Decimal("85.4"),
                grade="A",
                remarks="Strong analytical performance",
            ),
            SubjectReportRow(
                subject_code="BIO",
                subject_name="Biology",
                ca_score=Decimal("62.0"),
                ca_max=Decimal("70.0"),
                exam_score=Decimal("64.0"),
                exam_max=Decimal("70.0"),
                total_score=Decimal("90.0"),
                total_max=Decimal("100.0"),
                percentage=Decimal("90.0"),
                grade="A",
                remarks="Outstanding theoretical knowledge",
            ),
            SubjectReportRow(
                subject_code="ENG",
                subject_name="English",
                ca_score=Decimal("17.5"),
                ca_max=Decimal("20.0"),
                exam_score=Decimal("18.0"),
                exam_max=Decimal("20.0"),
                total_score=Decimal("88.8"),
                total_max=Decimal("100.0"),
                percentage=Decimal("88.8"),
                grade="A",
                remarks="Fluent communication skills",
            ),
            SubjectReportRow(
                subject_code="KIN",
                subject_name="Kinyarwanda",
                ca_score=Decimal("18.0"),
                ca_max=Decimal("20.0"),
                exam_score=Decimal("19.0"),
                exam_max=Decimal("20.0"),
                total_score=Decimal("92.5"),
                total_max=Decimal("100.0"),
                percentage=Decimal("92.5"),
                grade="A",
                remarks="Imyitwarire myiza cyane",
            ),
        ]

        total_obtained = sum((s.total_score for s in subjects_data if s.total_score), Decimal("0"))
        total_possible = sum((s.total_max for s in subjects_data), Decimal("0"))
        overall_pct = (total_obtained / total_possible * Decimal("100")).quantize(Decimal("0.1"))

        return StudentReportCardResponse(
            school_name=settings.SCHOOL_NAME,
            school_code=settings.SCHOOL_CODE,
            academic_year=settings.ACADEMIC_YEAR,
            term_name=student_info["term_name"],
            student_name=student_info["student_name"],
            admission_number=student_info["admission_number"],
            class_name=student_info["class_name"],
            roll_number=student_info["roll_number"],
            subjects=subjects_data,
            total_obtained=total_obtained,
            total_possible=total_possible,
            overall_percentage=overall_pct,
            overall_grade="A",
            class_rank=1,
            total_students=46,
            issue_date=date.today(),
        )
