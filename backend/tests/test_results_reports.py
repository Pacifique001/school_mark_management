import pytest
from unittest.mock import AsyncMock, MagicMock
import uuid
from decimal import Decimal
from app.modules.results.service import ResultService
from app.modules.results.schemas import ResultRunCreate
from app.modules.reports.service import ReportService

def make_mock_result(row=None, rows=None):
    res = MagicMock()
    mapping_mock = MagicMock()
    mapping_mock.first.return_value = row
    mapping_mock.one.return_value = row
    mapping_mock.all.return_value = rows if rows is not None else ([row] if row else [])
    res.mappings.return_value = mapping_mock
    res.first.return_value = (row["id"],) if (row and "id" in row) else None
    return res

@pytest.mark.asyncio
async def test_run_term_calculations_generates_rankings():
    mock_db = AsyncMock()
    service = ResultService(mock_db)

    class_id = uuid.uuid4()
    term_id = uuid.uuid4()

    # 1. Class info
    class_row = {
        "id": class_id,
        "level_id": uuid.uuid4(),
        "combination_id": uuid.uuid4(),
        "academic_year_id": uuid.uuid4(),
        "level_code": "Year 1",
        "comb_code": "MSE",
    }

    # 2. Enrolled students (2 students)
    students_rows = [
        {
            "enrollment_id": uuid.uuid4(),
            "student_id": uuid.uuid4(),
            "admission_number": "TTC/2026/001",
            "student_name": "Alice Uwase",
            "roll_number": 1,
        },
        {
            "enrollment_id": uuid.uuid4(),
            "student_id": uuid.uuid4(),
            "admission_number": "TTC/2026/002",
            "student_name": "Bob Habimana",
            "roll_number": 2,
        },
    ]

    # 3. Subjects (1 subject: MAT)
    subjects_rows = [
        {
            "subject_id": uuid.uuid4(),
            "subject_code": "MAT",
            "subject_name": "Mathematics",
        }
    ]

    res_cls = make_mock_result(class_row)
    res_enr = make_mock_result(rows=students_rows)
    res_sub = make_mock_result(rows=subjects_rows)
    res_audit = make_mock_result(None)

    mock_db.execute.side_effect = [res_cls, res_enr, res_sub, res_audit]

    req = ResultRunCreate(class_section_id=class_id, term_id=term_id)
    output = await service.run_term_calculations(req, author_id=str(uuid.uuid4()))

    assert output["run"]["total_students"] == 2
    assert len(output["results"]) == 2
    # Verify rankings are assigned
    assert output["results"][0]["rank"] in (1, 2)
    assert output["results"][0]["total_possible"] > Decimal("0")

@pytest.mark.asyncio
async def test_student_report_card_structure():
    mock_db = AsyncMock()
    service = ReportService(mock_db)

    enrollment_id = uuid.uuid4()
    term_id = uuid.uuid4()

    student_row = {
        "enrollment_id": enrollment_id,
        "roll_number": 1,
        "student_id": uuid.uuid4(),
        "admission_number": "TTC/2026/001",
        "student_name": "Alice Uwase",
        "class_name": "1 MSE A",
        "term_name": "Term 1",
    }
    mock_db.execute.return_value = make_mock_result(student_row)

    report_card = await service.get_student_report_card(enrollment_id, term_id)

    assert report_card.school_code == "221311"
    assert report_card.student_name == "Alice Uwase"
    assert report_card.class_name == "1 MSE A"
    assert report_card.term_name == "Term 1"
    assert isinstance(report_card.subjects, list)
