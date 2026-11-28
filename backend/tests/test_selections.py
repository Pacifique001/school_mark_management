import pytest
from unittest.mock import AsyncMock, MagicMock
import uuid
from decimal import Decimal
from app.modules.selections.service import SelectionService
from app.modules.selections.schemas import FinalMarkSelectionCreate, SelectionItemCreate
from app.core.errors import ConflictError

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
async def test_selection_verify_fails_if_item_not_verified():
    mock_db = AsyncMock()
    service = SelectionService(mock_db)

    selection_id = uuid.uuid4()
    assessment_id = uuid.uuid4()

    # Selection in SUBMITTED state
    selection_row = {
        "id": selection_id,
        "class_section_id": uuid.uuid4(),
        "subject_id": uuid.uuid4(),
        "term_id": uuid.uuid4(),
        "method": "AVERAGE",
        "best_n_count": None,
        "contributes_max": Decimal("70.0"),
        "justification": "Average of PR1 and PR2",
        "state": "SUBMITTED",
        "created_at": "2026-11-28",
        "updated_at": "2026-11-28",
    }

    # Item is in DRAFT state (not VERIFIED) -> trigger check must reject
    items_rows = [
        {
            "id": uuid.uuid4(),
            "selection_id": selection_id,
            "assessment_id": assessment_id,
            "weight": Decimal("1.0"),
            "sequence_order": 1,
            "assessment_name": "PR1 Math Test",
            "assessment_max": Decimal("70.0"),
            "assessment_state": "DRAFT", # NOT VERIFIED!
        }
    ]

    res_sel = make_mock_result(selection_row)
    res_items = make_mock_result(rows=items_rows)

    mock_db.execute.side_effect = [res_sel, res_items]

    with pytest.raises(ConflictError) as exc:
        await service.transition_state(
            selection_id=selection_id,
            target_state="VERIFIED",
            user_id=str(uuid.uuid4()),
            user_roles=["DEAN_STUDIES"],
        )

    assert "must be VERIFIED" in str(exc.value.message)

@pytest.mark.asyncio
async def test_selection_verify_succeeds_when_items_are_verified():
    mock_db = AsyncMock()
    service = SelectionService(mock_db)

    selection_id = uuid.uuid4()
    assessment_id = uuid.uuid4()

    selection_row = {
        "id": selection_id,
        "class_section_id": uuid.uuid4(),
        "subject_id": uuid.uuid4(),
        "term_id": uuid.uuid4(),
        "method": "AVERAGE",
        "best_n_count": None,
        "contributes_max": Decimal("70.0"),
        "justification": "Average of PR1 and PR2",
        "state": "SUBMITTED",
        "created_at": "2026-11-28",
        "updated_at": "2026-11-28",
    }

    items_rows = [
        {
            "id": uuid.uuid4(),
            "selection_id": selection_id,
            "assessment_id": assessment_id,
            "weight": Decimal("1.0"),
            "sequence_order": 1,
            "assessment_name": "PR1 Math Test",
            "assessment_max": Decimal("70.0"),
            "assessment_state": "VERIFIED",
        }
    ]

    res_sel1 = make_mock_result(selection_row)
    res_items1 = make_mock_result(rows=items_rows)
    res_upd = make_mock_result(None)
    res_audit = make_mock_result(None)
    # Refetch
    verified_sel = {**selection_row, "state": "VERIFIED"}
    res_sel2 = make_mock_result(verified_sel)
    res_items2 = make_mock_result(rows=items_rows)

    mock_db.execute.side_effect = [
        res_sel1, res_items1,
        res_upd, res_audit,
        res_sel2, res_items2
    ]

    verified = await service.transition_state(
        selection_id=selection_id,
        target_state="VERIFIED",
        user_id=str(uuid.uuid4()),
        user_roles=["DEAN_STUDIES"],
    )

    assert verified["state"] == "VERIFIED"
