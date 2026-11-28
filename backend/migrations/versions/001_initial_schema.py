"""initial schema matching reference schema.sql

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-11-28 16:30:00.000000

"""
from typing import Sequence, Union
import os
from alembic import op
import sqlalchemy as sa

revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Resolve path to db/schema.sql
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # ttc-save/db/schema.sql
    schema_path = os.path.abspath(os.path.join(current_dir, "..", "..", "..", "db", "schema.sql"))
    
    if not os.path.exists(schema_path):
        # Alternative search in /db/schema.sql (Docker)
        schema_path = "/db/schema.sql"

    with open(schema_path, "r", encoding="utf-8") as f:
        sql = f.read()

    # Execute reference SQL
    op.execute(sa.text(sql))


def downgrade() -> None:
    op.execute(sa.text("DROP SCHEMA IF EXISTS ops CASCADE;"))
    op.execute(sa.text("DROP SCHEMA IF EXISTS report CASCADE;"))
    op.execute(sa.text("DROP SCHEMA IF EXISTS result CASCADE;"))
    op.execute(sa.text("DROP SCHEMA IF EXISTS assess CASCADE;"))
    op.execute(sa.text("DROP SCHEMA IF EXISTS people CASCADE;"))
    op.execute(sa.text("DROP SCHEMA IF EXISTS acad CASCADE;"))
    op.execute(sa.text("DROP SCHEMA IF EXISTS iam CASCADE;"))
