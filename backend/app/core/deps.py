from typing import Callable, List, Optional
import uuid
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.db import get_db
from app.core.security import decode_token
from app.core.errors import UnauthorizedError, ForbiddenError
from pydantic import BaseModel

security_scheme = HTTPBearer(auto_error=False)


class CurrentUser(BaseModel):
    id: uuid.UUID
    email: str
    username: str
    roles: List[str]
    permissions: List[str]
    teacher_id: Optional[uuid.UUID] = None
    student_id: Optional[uuid.UUID] = None


async def get_token_credentials(
    auth: Optional[HTTPAuthorizationCredentials] = Security(security_scheme),
) -> str:
    if not auth or not auth.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return auth.credentials


async def get_current_user(
    token: str = Depends(get_token_credentials),
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    """Validates JWT bearer token and extracts current authenticated user with roles and permissions."""
    try:
        payload = decode_token(token)
        user_id = uuid.UUID(payload.get("sub"))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Fetch user details and active status from DB
    stmt = text("""
        SELECT u.id, u.email, u.username, u.is_active, u.locked_until
        FROM iam.users u
        WHERE u.id = :user_id
    """)
    res = await db.execute(stmt, {"user_id": user_id})
    user_row = res.mappings().first()

    if not user_row or not user_row["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or not found",
        )

    roles: List[str] = payload.get("roles", [])
    permissions: List[str] = payload.get("permissions", [])

    # Check if teacher or student
    teacher_id = None
    if "TEACHER" in roles:
        t_stmt = text("SELECT id FROM people.teachers WHERE user_id = :user_id")
        t_res = await db.execute(t_stmt, {"user_id": user_id})
        t_row = t_res.mappings().first()
        if t_row:
            teacher_id = t_row["id"]

    student_id = None
    if "STUDENT" in roles:
        s_stmt = text("SELECT id FROM people.students WHERE user_id = :user_id")
        s_res = await db.execute(s_stmt, {"user_id": user_id})
        s_row = s_res.mappings().first()
        if s_row:
            student_id = s_row["id"]

    return CurrentUser(
        id=user_id,
        email=str(user_row["email"]) if user_row["email"] else "",
        username=str(user_row["username"]),
        roles=roles,
        permissions=permissions,
        teacher_id=teacher_id,
        student_id=student_id,
    )


def require(permission_code: str) -> Callable:
    """Dependency factory checking that current user has the specified permission."""
    async def permission_checker(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if "ADMIN" in current_user.roles or "PRINCIPAL" in current_user.roles:
            return current_user
        if permission_code not in current_user.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{permission_code}' is required for this action",
            )
        return current_user

    return permission_checker


require_permission = require


def require_any(permission_codes: List[str]) -> Callable:
    """Dependency factory checking that current user has at least one of the specified permissions."""
    async def permission_checker(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if "ADMIN" in current_user.roles or "PRINCIPAL" in current_user.roles:
            return current_user
        if not any(code in current_user.permissions for code in permission_codes):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"One of permissions {permission_codes} is required for this action",
            )
        return current_user

    return permission_checker


def require_role(allowed_roles: List[str]) -> Callable:
    """Dependency factory checking that current user has one of the specified roles."""
    async def role_checker(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if "PRINCIPAL" in current_user.roles and "ADMIN" in allowed_roles:
            return current_user
        if not any(r in current_user.roles for r in allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"One of the following roles is required: {', '.join(allowed_roles)}",
            )
        return current_user

    return role_checker
