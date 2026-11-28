import pytest
import uuid
from fastapi import HTTPException
from app.core.deps import CurrentUser, require

@pytest.mark.asyncio
async def test_require_permission_success():
    user = CurrentUser(
        id=uuid.uuid4(),
        email="dos@ttcsave.rw",
        username="dos_officer",
        roles=["DOS"],
        permissions=["assess:marks:read", "assess:marks:verify", "report:print"],
    )
    checker = require("assess:marks:verify")
    result = await checker(current_user=user)
    assert result == user

@pytest.mark.asyncio
async def test_require_permission_forbidden():
    user = CurrentUser(
        id=uuid.uuid4(),
        email="teacher@ttcsave.rw",
        username="teacher_math",
        roles=["TEACHER"],
        permissions=["assess:marks:read", "assess:marks:write"],
    )
    # Teacher does not have publish permission
    checker = require("result:publish")
    with pytest.raises(HTTPException) as exc_info:
        await checker(current_user=user)
    assert exc_info.value.status_code == 403
    assert "result:publish" in exc_info.value.detail
