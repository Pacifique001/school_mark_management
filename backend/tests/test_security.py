import pytest
import uuid
from datetime import datetime, timezone
import jwt
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.core.config import settings

def test_password_hashing():
    raw_pass = "TTC_Save_Secret#2026"
    hashed = hash_password(raw_pass)
    assert hashed != raw_pass
    assert hashed.startswith("$argon2id$")
    assert verify_password(raw_pass, hashed) is True
    assert verify_password("WrongPassword!", hashed) is False

def test_jwt_access_token_creation_and_decoding():
    user_id = uuid.uuid4()
    roles = ["TEACHER", "DOS"]
    perms = ["assess:marks:read", "assess:marks:write", "assess:marks:verify"]
    
    token = create_access_token(user_id, roles, perms)
    assert isinstance(token, str)
    
    payload = decode_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["roles"] == roles
    assert payload["permissions"] == perms
    assert payload["type"] == "access"
    assert "exp" in payload

def test_jwt_refresh_token():
    user_id = uuid.uuid4()
    family_id = str(uuid.uuid4())
    
    token, expires_at = create_refresh_token(user_id, family_id)
    assert isinstance(token, str)
    assert expires_at > datetime.now(timezone.utc)
    
    payload = decode_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["family_id"] == family_id
    assert payload["type"] == "refresh"

def test_invalid_token_fails():
    with pytest.raises(jwt.PyJWTError):
        decode_token("not-a-valid-token")
