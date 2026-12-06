from typing import Dict, List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.security import hash_password
from app.core.errors import NotFoundError, ConflictError
from app.core.pagination import PageParams, PaginatedResponse
from app.core.audit import log_audit_event


class UsersRolesService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_roles(self) -> List[Dict]:
        stmt = text("SELECT id, code, name, description FROM iam.roles ORDER BY id ASC")
        res = await self.db.execute(stmt)
        return [dict(r) for r in res.mappings().all()]

    async def list_permissions(self) -> List[Dict]:
        stmt = text("SELECT id, code, name, module, description FROM iam.permissions ORDER BY module, code ASC")
        res = await self.db.execute(stmt)
        return [dict(r) for r in res.mappings().all()]

    async def list_users(self, params: PageParams, search: Optional[str] = None) -> PaginatedResponse[Dict]:
        where_clause = "WHERE 1=1"
        binds = {"limit": params.page_size, "offset": params.offset}
        if search:
            where_clause += " AND (username ILIKE :s OR email ILIKE :s OR full_name ILIKE :s)"
            binds["s"] = f"%{search}%"

        count_stmt = text(f"SELECT COUNT(*) FROM iam.users {where_clause}")
        count_res = await self.db.execute(count_stmt, binds)
        total = count_res.scalar() or 0

        stmt = text(f"""
            SELECT u.id, u.username, u.email, u.phone, u.full_name, u.is_active, u.created_at,
                   COALESCE(array_agg(r.code) FILTER (WHERE r.code IS NOT NULL), '{{}}') AS roles
            FROM iam.users u
            LEFT JOIN iam.user_roles ur ON ur.user_id = u.id
            LEFT JOIN iam.roles r ON r.id = ur.role_id
            {where_clause}
            GROUP BY u.id
            ORDER BY u.created_at DESC
            LIMIT :limit OFFSET :offset
        """)
        res = await self.db.execute(stmt, binds)
        users = [dict(r) for r in res.mappings().all()]
        return PaginatedResponse.create(users, total, params)

    async def create_user(self, data: Dict, creator_id: Optional[uuid.UUID] = None) -> Dict:
        # Check uniqueness
        check_stmt = text("SELECT id FROM iam.users WHERE username = :u OR email = :e")
        res = await self.db.execute(check_stmt, {"u": data["username"], "e": data.get("email")})
        if res.first():
            raise ConflictError("User with this username or email already exists")

        user_id = uuid.uuid4()
        pw_hash = hash_password(data["password"])

        insert_stmt = text("""
            INSERT INTO iam.users (id, username, email, phone, full_name, password_hash, is_active, created_at, updated_at)
            VALUES (:id, :u, :e, :p, :fn, :pw, TRUE, NOW(), NOW())
        """)
        await self.db.execute(
            insert_stmt,
            {
                "id": user_id,
                "u": data["username"],
                "e": data.get("email"),
                "p": data.get("phone"),
                "fn": data["full_name"],
                "pw": pw_hash,
            },
        )

        # Assign roles
        role_codes = data.get("role_codes", [])
        if role_codes:
            for code in role_codes:
                r_stmt = text("SELECT id FROM iam.roles WHERE code = :code")
                r_res = await self.db.execute(r_stmt, {"code": code})
                role_id = r_res.scalar()
                if role_id:
                    ur_stmt = text("INSERT INTO iam.user_roles (user_id, role_id) VALUES (:uid, :rid) ON CONFLICT DO NOTHING")
                    await self.db.execute(ur_stmt, {"uid": user_id, "rid": role_id})

        await log_audit_event(
            self.db,
            user_id=creator_id,
            action="CREATE_USER",
            resource_type="USER",
            resource_id=str(user_id),
            payload_after={"username": data["username"], "roles": role_codes},
        )

        await self.db.commit()
        return await self.get_user(user_id)

    async def get_user(self, user_id: uuid.UUID) -> Dict:
        stmt = text("""
            SELECT u.id, u.username, u.email, u.phone, u.full_name, u.is_active, u.created_at,
                   COALESCE(array_agg(r.code) FILTER (WHERE r.code IS NOT NULL), '{{}}') AS roles
            FROM iam.users u
            LEFT JOIN iam.user_roles ur ON ur.user_id = u.id
            LEFT JOIN iam.roles r ON r.id = ur.role_id
            WHERE u.id = :user_id
            GROUP BY u.id
        """)
        res = await self.db.execute(stmt, {"user_id": user_id})
        row = res.mappings().first()
        if not row:
            raise NotFoundError("User", user_id)
        return dict(row)

    async def update_user(self, user_id: uuid.UUID, data: Dict) -> Dict:
        # Ensure user exists
        await self.get_user(user_id)

        if "is_active" in data and data["is_active"] is not None:
            await self.db.execute(
                text("UPDATE iam.users SET is_active = :act WHERE id = :uid"),
                {"act": bool(data["is_active"]), "uid": user_id},
            )

        if "role_codes" in data and data["role_codes"] is not None:
            await self.db.execute(
                text("DELETE FROM iam.user_roles WHERE user_id = :uid"),
                {"uid": user_id},
            )
            for code in data["role_codes"]:
                rid = (
                    await self.db.execute(
                        text("SELECT id FROM iam.roles WHERE code = :code"),
                        {"code": code},
                    )
                ).scalar()
                if rid:
                    await self.db.execute(
                        text("INSERT INTO iam.user_roles (user_id, role_id) VALUES (:uid, :rid) ON CONFLICT DO NOTHING"),
                        {"uid": user_id, "rid": rid},
                    )

        await self.db.commit()
        return await self.get_user(user_id)
