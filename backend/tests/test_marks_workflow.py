import pytest
from unittest.mock import AsyncMock, MagicMock
import uuid
from decimal import Decimal
from app.modules.marks.service import MarkService
from app.modules.marks.schemas import BatchMarksInput, MarkCellInput
from app.modules.assessments.service import AssessmentService
from app.modules.assessments.schemas import AssessmentStateTransition, ReopenAssessmentRequest
from app.core.errors import ConflictError, ValidationError

def make_mock_result(row=None):
    res = MagicMock()
    mapping_mock = MagicMock()
    mapping_mock.first.return_value = row
    mapping_mock.one.return_value = row
    res.mappings.return_value = mapping_mock
    res.first.return_value = (row["id"],) if (row and "id" in row) else None
    return res

@pytest.mark.asyncio
async def test_save_mark_exceeding_max_mark_raises_validation_error():
    mock_db = AsyncMock()
    service = MarkService(mock_db)

    # Assessment has max_mark = 70.0
    assessment_row = {
        "id": uuid.uuid4(),
        "state": "DRAFT",
        "max_mark": Decimal("70.0"),
        "entry_max": None,
        "class_section_id": uuid.uuid4(),
    }
    mock_db.execute.return_value = make_mock_result(assessment_row)

    req = BatchMarksInput(
        assessment_id=assessment_row["id"],
        marks=[
            MarkCellInput(
                enrollment_id=uuid.uuid4(),
                entered_value="93.0", # PHY 93 / 70 error from sheet!
                flag="PRESENT",
            )
        ],
    )

    with pytest.raises(ValidationError) as exc:
        await service.save_marks_batch(req, author_id=str(uuid.uuid4()))

    assert "exceeds assessment maximum mark" in str(exc.value.message)

@pytest.mark.asyncio
async def test_save_mark_locked_state_rejected():
    mock_db = AsyncMock()
    service = MarkService(mock_db)

    # Assessment is SUBMITTED
    assessment_row = {
        "id": uuid.uuid4(),
        "state": "SUBMITTED",
        "max_mark": Decimal("50.0"),
        "entry_max": None,
        "class_section_id": uuid.uuid4(),
    }
    mock_db.execute.return_value = make_mock_result(assessment_row)

    req = BatchMarksInput(
        assessment_id=assessment_row["id"],
        marks=[
            MarkCellInput(
                enrollment_id=uuid.uuid4(),
                entered_value="45",
                flag="PRESENT",
            )
        ],
    )

    with pytest.raises(ConflictError) as exc:
        await service.save_marks_batch(req, author_id=str(uuid.uuid4()))

    assert "Cannot edit marks for assessment in 'SUBMITTED' state" in str(exc.value.message)

@pytest.mark.asyncio
async def test_save_mark_comma_decimal_normalized():
    mock_db = AsyncMock()
    service = MarkService(mock_db)

    assessment_id = uuid.uuid4()
    enrollment_id = uuid.uuid4()
    assessment_row = {
        "id": assessment_id,
        "state": "DRAFT",
        "max_mark": Decimal("70.0"),
        "entry_max": None,
        "class_section_id": uuid.uuid4(),
    }

    mark_returned_row = {
        "assessment_id": assessment_id,
        "enrollment_id": enrollment_id,
        "entered_value": "28.43",
        "score": Decimal("28.430"),
        "flag": "PRESENT",
        "remarks": None,
        "created_at": "2026-11-28",
        "updated_at": "2026-11-28",
    }

    res_a = make_mock_result(assessment_row)
    res_m = make_mock_result(mark_returned_row)
    res_audit = make_mock_result(None)

    mock_db.execute.side_effect = [res_a, res_m, res_audit]

    req = BatchMarksInput(
        assessment_id=assessment_id,
        marks=[
            MarkCellInput(
                enrollment_id=enrollment_id,
                entered_value="28,43", # French comma decimal
                flag="PRESENT",
            )
        ],
    )

    saved = await service.save_marks_batch(req, author_id=str(uuid.uuid4()))
    assert len(saved) == 1
    assert saved[0]["entered_value"] == "28.43"

@pytest.mark.asyncio
async def test_assessment_reopen_bumps_version():
    mock_db = AsyncMock()
    service = AssessmentService(mock_db)

    assessment_id = uuid.uuid4()
    current_assessment = {
        "id": assessment_id,
        "state": "PUBLISHED",
        "row_version": 2,
        "class_section_id": uuid.uuid4(),
        "assessment_period_id": uuid.uuid4(),
        "subject_id": uuid.uuid4(),
        "template_column_id": None,
        "name": "Periodic Test",
        "origin": "TEMPLATE",
        "max_mark": Decimal("50.0"),
        "entry_max": None,
        "weight": Decimal("1.0"),
        "assessment_date": None,
        "created_at": "2026-11-28",
        "updated_at": "2026-11-28",
    }

    updated_assessment = {**current_assessment, "state": "DRAFT", "row_version": 3}

    res_get = make_mock_result(current_assessment)
    res_update = make_mock_result(updated_assessment)
    res_audit = make_mock_result(None)

    mock_db.execute.side_effect = [res_get, res_update, res_audit]

    req = ReopenAssessmentRequest(reason="Teacher corrected computational error in section A")
    reopened = await service.reopen_assessment(assessment_id, req, authorizer_id=str(uuid.uuid4()))

    assert reopened["state"] == "DRAFT"
    assert reopened["row_version"] == 3
