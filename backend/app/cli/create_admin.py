import argparse
import asyncio
import uuid
from sqlalchemy import text
from app.core.db import AsyncSessionLocal
from app.core.security import hash_password


async def create_admin(email: str, password: str, full_name: str = "System Administrator"):
    async with AsyncSessionLocal() as session:
        # Check if user already exists
        check_stmt = text("SELECT id FROM iam.users WHERE email = :email OR username = :u")
        username = email.split("@")[0]
        res = await session.execute(check_stmt, {"email": email, "u": username})
        if res.first():
            print(f"User with email {email} already exists.")
            return

        user_id = uuid.uuid4()
        pw_hash = hash_password(password)

        insert_user = text("""
            INSERT INTO iam.users (id, username, email, full_name, password_hash, is_active, must_change_password, created_at, updated_at)
            VALUES (:id, :u, :email, :fn, :pw, TRUE, FALSE, NOW(), NOW())
        """)
        await session.execute(
            insert_user,
            {"id": user_id, "u": username, "email": email, "fn": full_name, "pw": pw_hash},
        )

        # Find ADMIN role
        role_stmt = text("SELECT id FROM iam.roles WHERE code = 'ADMIN'")
        r_res = await session.execute(role_stmt)
        role_id = r_res.scalar()
        if not role_id:
            # Create ADMIN role if not exists
            r_ins = text("INSERT INTO iam.roles (code, name, description) VALUES ('ADMIN', 'System Administrator', 'Full Admin') RETURNING id")
            r_res2 = await session.execute(r_ins)
            role_id = r_res2.scalar()

        assign_role = text("INSERT INTO iam.user_roles (user_id, role_id) VALUES (:uid, :rid) ON CONFLICT DO NOTHING")
        await session.execute(assign_role, {"uid": user_id, "rid": role_id})

        await session.commit()
        print(f"Administrator {email} successfully created (User ID: {user_id}).")


def main():
    parser = argparse.ArgumentParser(description="Create System Administrator")
    parser.add_argument("--email", required=True, help="Admin email address")
    parser.add_argument("--password", required=True, help="Admin password")
    parser.add_argument("--name", default="System Administrator", help="Admin full name")

    args = parser.parse_args()
    asyncio.run(create_admin(args.email, args.password, args.name))


if __name__ == "__main__":
    main()
