import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timedelta, timezone
import uuid
from app.core.security import hash_password
from app.modules.auth.service import AuthService
from app.core.errors import UnauthorizedError

@pytest.mark.asyncio
async def test_auth_service_failed_attempts_increment_and_lockout():
    # Setup mock db
    mock_db = AsyncMock()
    service = AuthService(mock_db)

    user_id = uuid.uuid4()
    correct_pass = "SecurePass123!"
    hashed_pass = hash_password(correct_pass)

    # Mock user query result for attempt 1-4
    user_row = {
        "id": user_id,
        "username": "teacher1",
        "email": "teacher1@ttcsave.rw",
        "full_name": "Teacher One",
        "password_hash": hashed_pass,
        "is_active": True,
        "must_change_password": False,
        "failed_logins": 4, # 4 previous failures, this next failure makes it 5 (lockout)
        "locked_until": None,
    }

    mock_result = MagicMock()
    mock_result.mappings.return_value.first.return_value = user_row
    mock_db.execute.return_value = mock_result

    # 5th failed attempt should trigger lockout
    with pytest.raises(UnauthorizedError) as exc_info:
        await service.authenticate_user("teacher1", "WrongPassword")

    assert "locked for 15 minutes" in str(exc_info.value.message)
    assert mock_db.commit.called

@pytest.mark.asyncio
async def test_auth_service_locked_user_rejected():
    mock_db = AsyncMock()
    service = AuthService(mock_db)

    # User already locked until 10 minutes in the future
    future_time = datetime.now(timezone.utc) + timedelta(minutes=10)
    user_row = {
        "id": uuid.uuid4(),
        "username": "locked_user",
        "email": "locked@ttcsave.rw",
        "full_name": "Locked User",
        "password_hash": "hash",
        "is_active": True,
        "must_change_password": False,
        "failed_logins": 5,
        "locked_until": future_time,
    }

    mock_result = MagicMock()
    mock_result.mappings.return_value.first.return_value = user_row
    mock_db.execute.return_value = mock_result

    with pytest.raises(UnauthorizedError) as exc_info:
        await service.authenticate_user("locked_user", "AnyPassword")

    assert "Account is temporarily locked" in str(exc_info.value.message)
