from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.config import settings
from app.core.security import (
    verify_password,
    hash_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.core.errors import UnauthorizedError, ConflictError
from app.core.audit import log_audit_event


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def authenticate_user(
        self, username_or_email: str, password: str, ip_address: Optional[str] = None
    ) -> Tuple[Dict, str, str]:
        """
        Authenticates user with lockout protection (5 failed attempts -> 15 min lock).
        Returns (user_dict, access_token, refresh_token).
        """
        now = datetime.now(timezone.utc)

        # 1. Fetch user
        stmt = text("""
            SELECT id, username, email, full_name, password_hash, is_active,
                   must_change_password, failed_logins, locked_until
            FROM iam.users
            WHERE username = :val OR email = :val
        """)
        res = await self.db.execute(stmt, {"val": username_or_email})
        user = res.mappings().first()

        if not user:
            # Record failed login attempt
            await self._record_attempt(username_or_email, ip_address, success=False)
            raise UnauthorizedError("Invalid username or password")

        # 2. Check lockout status
        if user["locked_until"] and user["locked_until"] > now:
            minutes_left = int((user["locked_until"] - now).total_seconds() // 60) + 1
            raise UnauthorizedError(
                f"Account is temporarily locked due to failed login attempts. Try again in {minutes_left} minutes."
            )

        if not user["is_active"]:
            raise UnauthorizedError("User account is disabled")

        # 3. Verify password
        is_valid = verify_password(password, user["password_hash"])
        if not is_valid:
            failed_count = user["failed_logins"] + 1
            locked_until = None
            if failed_count >= settings.MAX_LOGIN_ATTEMPTS:
                locked_until = now + timedelta(minutes=settings.LOCKOUT_MINUTES)

            update_stmt = text("""
                UPDATE iam.users
                SET failed_logins = :failed_count, locked_until = :locked_until, updated_at = NOW()
                WHERE id = :user_id
            """)
            await self.db.execute(
                update_stmt,
                {"user_id": user["id"], "failed_count": failed_count, "locked_until": locked_until},
            )
            await self._record_attempt(username_or_email, ip_address, success=False)
            await self.db.commit()

            if locked_until:
                raise UnauthorizedError(
                    f"Too many failed login attempts. Account locked for {settings.LOCKOUT_MINUTES} minutes."
                )
            raise UnauthorizedError("Invalid username or password")

        # 4. Successful login: reset failed_logins & update last_login_at
        reset_stmt = text("""
            UPDATE iam.users
            SET failed_logins = 0, locked_until = NULL, last_login_at = NOW(), updated_at = NOW()
            WHERE id = :user_id
        """)
        await self.db.execute(reset_stmt, {"user_id": user["id"]})
        await self._record_attempt(username_or_email, ip_address, success=True)

        # 5. Load user roles & permissions
        roles, permissions = await self._get_roles_and_permissions(user["id"])

        # 6. Generate tokens
        access_token = create_access_token(user["id"], roles, permissions)
        family_id = str(uuid.uuid4())
        refresh_token, expires_at = create_refresh_token(user["id"], family_id)

        # Store refresh token
        store_stmt = text("""
            INSERT INTO iam.refresh_tokens (id, user_id, token_hash, family_id, expires_at, created_at)
            VALUES (gen_random_uuid(), :user_id, :token_hash, :family_id, :expires_at, NOW())
        """)
        await self.db.execute(
            store_stmt,
            {
                "user_id": user["id"],
                "token_hash": refresh_token[-32:],  # store slice or hash
                "family_id": family_id,
                "expires_at": expires_at,
            },
        )

        await self.db.commit()

        user_data = dict(user)
        user_data["roles"] = roles
        user_data["permissions"] = permissions

        return user_data, access_token, refresh_token

    async def refresh_tokens(self, refresh_token: str) -> Tuple[str, str]:
        """Rotates refresh token and issues a new access token."""
        try:
            payload = decode_token(refresh_token)
            if payload.get("type") != "refresh":
                raise UnauthorizedError("Invalid token type")
            user_id = uuid.UUID(payload.get("sub"))
            family_id = payload.get("family_id")
        except Exception:
            raise UnauthorizedError("Invalid or expired refresh token")

        # Check token in db
        stmt = text("""
            SELECT id, is_revoked, expires_at
            FROM iam.refresh_tokens
            WHERE token_hash = :hash AND user_id = :user_id
        """)
        res = await self.db.execute(stmt, {"hash": refresh_token[-32:], "user_id": user_id})
        token_row = res.mappings().first()

        if not token_row or token_row["is_revoked"] or token_row["expires_at"] < datetime.now(timezone.utc):
            # Token reuse detected: revoke family!
            if family_id:
                revoke_family = text("UPDATE iam.refresh_tokens SET is_revoked = TRUE WHERE family_id = :family_id")
                await self.db.execute(revoke_family, {"family_id": family_id})
                await self.db.commit()
            raise UnauthorizedError("Revoked or expired refresh token")

        # Revoke current refresh token
        revoke_current = text("UPDATE iam.refresh_tokens SET is_revoked = TRUE WHERE id = :id")
        await self.db.execute(revoke_current, {"id": token_row["id"]})

        # Issue new pair
        roles, permissions = await self._get_roles_and_permissions(user_id)
        new_access_token = create_access_token(user_id, roles, permissions)
        new_refresh_token, new_expires = create_refresh_token(user_id, family_id)

        store_new = text("""
            INSERT INTO iam.refresh_tokens (id, user_id, token_hash, family_id, expires_at, created_at)
            VALUES (gen_random_uuid(), :user_id, :token_hash, :family_id, :expires_at, NOW())
        """)
        await self.db.execute(
            store_new,
            {
                "user_id": user_id,
                "token_hash": new_refresh_token[-32:],
                "family_id": family_id,
                "expires_at": new_expires,
            },
        )
        await self.db.commit()

        return new_access_token, new_refresh_token

    async def change_password(
        self, user_id: uuid.UUID, old_password: str, new_password: str
    ) -> None:
        """Changes user password after old password verification."""
        stmt = text("SELECT password_hash FROM iam.users WHERE id = :user_id")
        res = await self.db.execute(stmt, {"user_id": user_id})
        user = res.mappings().first()
        if not user or not verify_password(old_password, user["password_hash"]):
            raise UnauthorizedError("Incorrect current password")

        new_hash = hash_password(new_password)
        update_stmt = text("""
            UPDATE iam.users
            SET password_hash = :new_hash, must_change_password = FALSE, updated_at = NOW()
            WHERE id = :user_id
        """)
        await self.db.execute(update_stmt, {"new_hash": new_hash, "user_id": user_id})
        await self.db.commit()

    async def _get_roles_and_permissions(self, user_id: uuid.UUID) -> Tuple[List[str], List[str]]:
        role_stmt = text("""
            SELECT r.code
            FROM iam.roles r
            JOIN iam.user_roles ur ON ur.role_id = r.id
            WHERE ur.user_id = :user_id
        """)
        role_res = await self.db.execute(role_stmt, {"user_id": user_id})
        roles = [r["code"] for r in role_res.mappings().all()]

        perm_stmt = text("""
            SELECT DISTINCT p.code
            FROM iam.permissions p
            JOIN iam.role_permissions rp ON rp.permission_id = p.id
            JOIN iam.user_roles ur ON ur.role_id = rp.role_id
            WHERE ur.user_id = :user_id
        """)
        perm_res = await self.db.execute(perm_stmt, {"user_id": user_id})
        permissions = [p["code"] for p in perm_res.mappings().all()]

        return roles, permissions

    async def _record_attempt(self, username: str, ip: Optional[str], success: bool) -> None:
        stmt = text("""
            INSERT INTO iam.login_attempts (username, ip, success, attempted_at)
            VALUES (:username, :ip, :success, NOW())
        """)
        await self.db.execute(stmt, {"username": username, "ip": ip or "127.0.0.1", "success": success})
