import pytest
from unittest.mock import AsyncMock, MagicMock
import uuid
from app.modules.students.service import StudentService
from app.modules.students.schemas import StudentCreateRequest
from app.modules.enrollment.service import EnrollmentService
from app.modules.enrollment.schemas import EnrollmentCreateRequest
from app.modules.imports.service import ImportService
from app.modules.imports.schemas import RosterImportRequest, RosterRowItem
from app.core.errors import ConflictError, NotFoundError

@pytest.mark.asyncio
async def test_student_duplicate_admission_number_raises_conflict():
    mock_db = AsyncMock()
    service = StudentService(mock_db)

    # Mock query returns an existing row for this admission number
    mock_res = MagicMock()
    mock_res.first.return_value = (uuid.uuid4(),)
    mock_db.execute.return_value = mock_res

    req = StudentCreateRequest(
        admission_number="TTC/2026/001",
        first_name="Jean",
        last_name="Mugisha",
        gender="M",
    )

    with pytest.raises(ConflictError) as exc:
        await service.create_student(req)

    assert "already exists" in str(exc.value.message)

@pytest.mark.asyncio
async def test_enrollment_duplicate_same_year_raises_conflict():
    mock_db = AsyncMock()
    service = EnrollmentService(mock_db)

    # Student exists check succeeds
    mock_s_res = MagicMock()
    mock_s_res.first.return_value = (uuid.uuid4(),)

    # Existing enrollment check finds an existing enrollment
    mock_e_res = MagicMock()
    mock_e_res.first.return_value = (uuid.uuid4(),)

    mock_db.execute.side_effect = [mock_s_res, mock_e_res]

    req = EnrollmentCreateRequest(
        student_id=uuid.uuid4(),
        class_section_id=uuid.uuid4(),
        academic_year_id=uuid.uuid4(),
    )

    with pytest.raises(ConflictError) as exc:
        await service.enroll_student(req)

    assert "already enrolled" in str(exc.value.message)

def make_mock_result(row=None):
    res = MagicMock()
    mapping_mock = MagicMock()
    mapping_mock.first.return_value = row
    res.mappings.return_value = mapping_mock
    res.first.return_value = (row["id"],) if row else None
    return res

@pytest.mark.asyncio
async def test_roster_import_handles_new_and_existing_students():
    mock_db = AsyncMock()
    service = ImportService(mock_db)

    # 1. Row 1: student exists -> returns student row
    res1_student = make_mock_result({"id": uuid.uuid4()})
    # 2. Row 1: enrollment check -> not enrolled yet
    res1_enroll = make_mock_result(None)
    # 3. Row 1: insert enrollment
    res1_ins = make_mock_result(None)

    # 4. Row 2: student doesn't exist -> None
    res2_student = make_mock_result(None)
    # 5. Row 2: insert student
    res2_ins_s = make_mock_result(None)
    # 6. Row 2: enrollment check -> not enrolled yet
    res2_enroll = make_mock_result(None)
    # 7. Row 2: insert enrollment
    res2_ins_e = make_mock_result(None)

    mock_db.execute.side_effect = [
        res1_student, res1_enroll, res1_ins,
        res2_student, res2_ins_s, res2_enroll, res2_ins_e,
    ]

    req = RosterImportRequest(
        class_section_id=uuid.uuid4(),
        academic_year_id=uuid.uuid4(),
        rows=[
            RosterRowItem(
                roll_number=1,
                admission_number="TTC/2026/001",
                first_name="Alice",
                last_name="Uwase",
                gender="F",
            ),
            RosterRowItem(
                roll_number=2,
                admission_number="TTC/2026/002",
                first_name="Bob",
                last_name="Habimana",
                gender="M",
            ),
        ],
    )

    report = await service.import_roster(req)
    assert report.total_processed == 2
    assert report.existing_students == 1
    assert report.created_students == 1
    assert report.enrolled_students == 2
    assert len(report.errors) == 0
