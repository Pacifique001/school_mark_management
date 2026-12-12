import pytest
from unittest.mock import AsyncMock, MagicMock
import uuid
from datetime import date, datetime
from app.modules.workflow.service import WorkflowService
from app.modules.discipline.service import DisciplineService
from app.modules.notifications.service import NotificationService
from app.modules.analytics.service import AnalyticsService
from app.modules.discipline.schemas import AttendanceRecordCreate, DisciplineRecordCreate
from app.core.errors import ConflictError, ForbiddenError

def make_mock_result(row=None, rows=None, scalar_val=None):
    res = MagicMock()
    mapping_mock = MagicMock()
    mapping_mock.first.return_value = row
    mapping_mock.one.return_value = row
    mapping_mock.all.return_value = rows if rows is not None else ([row] if row else [])
    res.mappings.return_value = mapping_mock
    res.first.return_value = (row["id"],) if (row and "id" in row) else None
    res.scalar.return_value = scalar_val
    return res

@pytest.mark.asyncio
async def test_workflow_state_transition_valid_submission():
    mock_db = AsyncMock()
    aid = uuid.uuid4()
    uid = uuid.uuid4()

    mock_row = {
        "id": aid,
        "class_section_id": 1,
        "subject_id": 1,
        "name": "Math Test 1",
        "state": "DRAFT",
        "row_version": 1,
    }
    submitted_row = {
        "id": aid,
        "name": "Math Test 1",
        "state": "SUBMITTED",
        "row_version": 1,
    }

    mock_db.execute.side_effect = [
        make_mock_result(row=mock_row),       # _get_assessment
        make_mock_result(row=submitted_row),  # update
        make_mock_result(),                   # _record_approval
        make_mock_result(),                   # log_audit_event
    ]

    service = WorkflowService(mock_db)
    res = await service.transition_assessment(
        assessment_id=aid,
        target_state="SUBMITTED",
        user_id=str(uid),
        user_roles=["TEACHER"],
        comment="Submitted on time",
    )
    assert res["state"] == "SUBMITTED"
    assert mock_db.commit.called

@pytest.mark.asyncio
async def test_workflow_state_transition_invalid_role_forbidden():
    mock_db = AsyncMock()
    aid = uuid.uuid4()
    uid = uuid.uuid4()

    mock_row = {
        "id": aid,
        "class_section_id": 1,
        "subject_id": 1,
        "name": "Math Test 1",
        "state": "SUBMITTED",
        "row_version": 1,
    }
    mock_db.execute.return_value = make_mock_result(row=mock_row)

    service = WorkflowService(mock_db)
    # Student cannot verify marks
    with pytest.raises(ForbiddenError):
        await service.transition_assessment(
            assessment_id=aid,
            target_state="VERIFIED",
            user_id=str(uid),
            user_roles=["STUDENT"],
        )

@pytest.mark.asyncio
async def test_workflow_reopen_requires_valid_state_and_authorized_role():
    mock_db = AsyncMock()
    aid = uuid.uuid4()
    uid = uuid.uuid4()

    mock_row = {
        "id": aid,
        "class_section_id": 1,
        "subject_id": 1,
        "name": "Math Test 1",
        "state": "PUBLISHED",
        "row_version": 3,
    }
    reopened_row = {
        "id": aid,
        "name": "Math Test 1",
        "state": "DRAFT",
        "row_version": 4,
    }

    mock_db.execute.side_effect = [
        make_mock_result(row=mock_row),      # _get_assessment
        make_mock_result(row=reopened_row),  # update
        make_mock_result(),                  # _record_approval
        make_mock_result(),                  # log_audit_event
    ]

    service = WorkflowService(mock_db)
    res = await service.reopen_assessment(
        assessment_id=aid,
        reason="Grade dispute resolved by academic committee",
        user_id=str(uid),
        user_roles=["PRINCIPAL"],
    )
    assert res["state"] == "DRAFT"
    assert res["row_version"] == 4

@pytest.mark.asyncio
async def test_discipline_and_attendance_service():
    mock_db = AsyncMock()
    eid = uuid.uuid4()
    uid = uuid.uuid4()

    att_row = {
        "enrollment_id": eid,
        "assessment_period_id": 1,
        "days_present": 48,
        "days_absent": 2,
    }
    mock_db.execute.side_effect = [
        make_mock_result(row=att_row),  # insert attendance
        make_mock_result(),             # log audit
    ]

    service = DisciplineService(mock_db)
    att_req = AttendanceRecordCreate(
        enrollment_id=eid,
        assessment_period_id=1,
        days_present=48,
        days_absent=2,
    )
    att_res = await service.upsert_attendance(att_req, str(uid))
    assert att_res["days_present"] == 48
    assert att_res["days_absent"] == 2

    # Discipline record
    did = uuid.uuid4()
    disc_row = {
        "id": did,
        "enrollment_id": eid,
        "occurred_on": date(2026, 10, 15),
        "category": "Punctuality",
        "description": "Late arrival",
        "action_taken": "Verbal warning",
        "recorded_by": uid,
        "created_at": datetime.now(),
    }
    mock_db.execute.side_effect = [
        make_mock_result(row=disc_row),  # insert discipline
        make_mock_result(),              # log audit
    ]

    disc_req = DisciplineRecordCreate(
        enrollment_id=eid,
        occurred_on=date(2026, 10, 15),
        category="Punctuality",
        description="Late arrival",
        action_taken="Verbal warning",
    )
    disc_res = await service.create_discipline_record(disc_req, str(uid))
    assert disc_res["category"] == "Punctuality"

@pytest.mark.asyncio
async def test_notification_and_analytics_services():
    mock_db = AsyncMock()
    uid = uuid.uuid4()
    nid = uuid.uuid4()

    notif_row = {
        "id": nid,
        "user_id": uid,
        "kind": "MARKS_SUBMITTED",
        "payload": '{"message": "Test"}',
        "read_at": None,
        "created_at": datetime.now(),
    }
    mock_db.execute.return_value = make_mock_result(row=notif_row)

    notif_service = NotificationService(mock_db)
    n_res = await notif_service.create_notification(uid, "MARKS_SUBMITTED", {"message": "Test"})
    assert n_res["kind"] == "MARKS_SUBMITTED"

    # Analytics service
    analytics_service = AnalyticsService(mock_db)
    mock_db.execute.side_effect = [
        make_mock_result(scalar_val=520),  # students count
        make_mock_result(scalar_val=34),   # teachers count
        make_mock_result(scalar_val=13),   # classes count
        make_mock_result(rows=[            # assessments group by state
            {"state": "PUBLISHED", "count": 10},
            {"state": "DRAFT", "count": 2},
        ]),
        make_mock_result(scalar_val=13),   # dean classes count
        make_mock_result(rows=[            # dean assessments group by state
            {"state": "UNDER_REVIEW", "count": 5},
            {"state": "RETURNED", "count": 1},
        ]),
        make_mock_result(rows=[            # dean submission_progress_by_class
            {"class_name": "1 MSE A", "total": 10, "submitted": 5},
        ]),
    ]

    p_metrics = await analytics_service.get_principal_metrics()
    assert p_metrics["total_students"] == 520
    assert p_metrics["completion_rate_pct"] == 83.3

    d_metrics = await analytics_service.get_dean_metrics()
    assert d_metrics["classes_monitored"] == 13
    assert d_metrics["assessments_pending_verification"] == 5
