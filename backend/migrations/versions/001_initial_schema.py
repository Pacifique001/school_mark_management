"""initial schema matching reference schema.sql

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-11-28 16:30:00.000000

"""
from typing import Sequence, Union, List
import os
from alembic import op
import sqlalchemy as sa

revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _split_sql_statements(sql: str) -> List[str]:
    """Split a PostgreSQL script into individual statements, respecting $$ blocks, quotes, and comments."""
    statements: List[str] = []
    buf: List[str] = []
    i = 0
    n = len(sql)
    in_single = False
    in_dollar = False
    in_line_comment = False

    while i < n:
        ch = sql[i]
        nxt = sql[i + 1] if i + 1 < n else ""

        if in_line_comment:
            buf.append(ch)
            if ch == "\n":
                in_line_comment = False
            i += 1
            continue

        if not in_single and not in_dollar and ch == "-" and nxt == "-":
            in_line_comment = True
            buf.append(ch)
            buf.append(nxt)
            i += 2
            continue

        if not in_single and ch == "$" and nxt == "$":
            in_dollar = not in_dollar
            buf.append("$$")
            i += 2
            continue

        if not in_dollar and ch == "'":
            if in_single and nxt == "'":
                buf.append("''")
                i += 2
                continue
            in_single = not in_single
            buf.append(ch)
            i += 1
            continue

        if not in_single and not in_dollar and ch == ";":
            stmt = "".join(buf).strip()
            # Skip comment-only chunks
            has_sql = any(
                line.strip() and not line.strip().startswith("--")
                for line in stmt.splitlines()
            )
            if stmt and has_sql:
                statements.append(stmt)
            buf = []
            i += 1
            continue

        buf.append(ch)
        i += 1

    tail = "".join(buf).strip()
    if tail and any(line.strip() and not line.strip().startswith("--") for line in tail.splitlines()):
        statements.append(tail)

    return statements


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

    for stmt in _split_sql_statements(sql):
        op.execute(sa.text(stmt))


def downgrade() -> None:
    op.execute(sa.text("DROP SCHEMA IF EXISTS ops CASCADE;"))
    op.execute(sa.text("DROP SCHEMA IF EXISTS report CASCADE;"))
    op.execute(sa.text("DROP SCHEMA IF EXISTS result CASCADE;"))
    op.execute(sa.text("DROP SCHEMA IF EXISTS assess CASCADE;"))
    op.execute(sa.text("DROP SCHEMA IF EXISTS people CASCADE;"))
    op.execute(sa.text("DROP SCHEMA IF EXISTS acad CASCADE;"))
    op.execute(sa.text("DROP SCHEMA IF EXISTS iam CASCADE;"))
