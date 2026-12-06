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
from app.core.email import send_email
import jwt

DEFAULT_PASSWORDS = {"TtcSave@2026!", "Teacher@2026", "Password123!", "changeme", "12345678"}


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
            SELECT id, username, email, phone, full_name, avatar_url, password_hash, is_active,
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
            INSERT INTO iam.refresh_tokens (id, user_id, token_hash, ip, issued_at, expires_at)
            VALUES (gen_random_uuid(), :user_id, :token_hash, :ip, NOW(), :expires_at)
        """)
        await self.db.execute(
            store_stmt,
            {
                "user_id": user["id"],
                "token_hash": refresh_token[-32:],
                "ip": ip_address or "127.0.0.1",
                "expires_at": expires_at,
            },
        )

        await self.db.commit()

        user_data = dict(user)
        user_data["roles"] = roles
        user_data["permissions"] = permissions
        if password in DEFAULT_PASSWORDS:
            user_data["must_change_password"] = True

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
            SELECT id, revoked_at, expires_at
            FROM iam.refresh_tokens
            WHERE token_hash = :hash AND user_id = :user_id
        """)
        res = await self.db.execute(stmt, {"hash": refresh_token[-32:], "user_id": user_id})
        token_row = res.mappings().first()

        if not token_row or token_row["revoked_at"] is not None or token_row["expires_at"] < datetime.now(timezone.utc):
            # Token reuse detected: revoke active tokens for user
            revoke_user_tokens = text("UPDATE iam.refresh_tokens SET revoked_at = NOW() WHERE user_id = :user_id AND revoked_at IS NULL")
            await self.db.execute(revoke_user_tokens, {"user_id": user_id})
            await self.db.commit()
            raise UnauthorizedError("Revoked or expired refresh token")

        # Revoke current refresh token
        revoke_current = text("UPDATE iam.refresh_tokens SET revoked_at = NOW() WHERE id = :id")
        await self.db.execute(revoke_current, {"id": token_row["id"]})

        # Issue new pair
        roles, permissions = await self._get_roles_and_permissions(user_id)
        new_access_token = create_access_token(user_id, roles, permissions)
        new_refresh_token, new_expires = create_refresh_token(user_id, family_id)

        store_new = text("""
            INSERT INTO iam.refresh_tokens (id, user_id, token_hash, issued_at, expires_at)
            VALUES (gen_random_uuid(), :user_id, :token_hash, NOW(), :expires_at)
        """)
        await self.db.execute(
            store_new,
            {
                "user_id": user_id,
                "token_hash": new_refresh_token[-32:],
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

    async def request_password_reset(self, username_or_email: str) -> Dict:
        """Generates a 30-minute password reset token and emails it if user exists."""
        res = await self.db.execute(
            text("SELECT id, username, email, full_name, is_active FROM iam.users WHERE username = :v OR email = :v LIMIT 1"),
            {"v": username_or_email.strip()},
        )
        u = res.mappings().first()
        if not u or not u["is_active"]:
            return {
                "message": "If an active account matches that username or email, a password reset link has been sent."
            }

        now = datetime.now(timezone.utc)
        reset_token = jwt.encode(
            {
                "sub": str(u["id"]),
                "type": "password_reset",
                "exp": now + timedelta(minutes=30),
                "iat": now,
            },
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM,
        )
        reset_link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={reset_token}"
        email_sent = await send_email(
            u["email"],
            "TTC SAVE — Password Reset Request",
            (
                f"Hello {u['full_name']},\n\n"
                f"You requested a password reset for your TTC SAVE account (@{u['username']}).\n"
                f"Click the link below to set a new password (valid for 30 minutes):\n{reset_link}\n\n"
                f"Or copy this reset token: {reset_token}\n\n"
                "If you did not request this, please ignore this email."
            ),
        )
        out: Dict = {
            "message": "If an active account matches that username or email, a password reset link has been sent.",
            "email_sent": email_sent,
        }
        if not email_sent:
            # Expose token when SMTP is unconfigured so users/admins can still complete reset cleanly
            out["reset_token"] = reset_token
        return out

    async def reset_password_with_token(self, token: str, new_password: str) -> None:
        """Resets password using a valid password_reset JWT."""
        try:
            payload = decode_token(token)
            if payload.get("type") != "password_reset":
                raise UnauthorizedError("Invalid password reset token")
            user_id = uuid.UUID(payload["sub"])
        except Exception:
            raise UnauthorizedError("Invalid or expired password reset token")

        new_hash = hash_password(new_password)
        await self.db.execute(
            text("""
                UPDATE iam.users
                SET password_hash = :new_hash,
                    must_change_password = FALSE,
                    failed_logins = 0,
                    locked_until = NULL,
                    updated_at = NOW()
                WHERE id = :uid
            """),
            {"new_hash": new_hash, "uid": user_id},
        )
        await self.db.commit()

    async def get_profile(self, user_id: uuid.UUID) -> Dict:
        res = await self.db.execute(
            text("""
                SELECT id, username, email, phone, full_name, avatar_url, is_active, must_change_password
                FROM iam.users WHERE id = :uid
            """),
            {"uid": user_id},
        )
        row = res.mappings().first()
        if not row:
            raise UnauthorizedError("User not found")
        return dict(row)

    async def update_profile(self, user_id: uuid.UUID, data: Dict) -> Dict:
        updates = []
        params: Dict = {"uid": user_id}
        for field in ("full_name", "email", "phone", "avatar_url"):
            if field in data and data[field] is not None:
                updates.append(f"{field} = :{field}")
                params[field] = data[field]
        if updates:
            updates.append("updated_at = NOW()")
            sql = f"UPDATE iam.users SET {', '.join(updates)} WHERE id = :uid"
            await self.db.execute(text(sql), params)
            await self.db.commit()
        return await self.get_profile(user_id)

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
