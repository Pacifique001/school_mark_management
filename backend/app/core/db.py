from typing import AsyncGenerator, Dict, Any
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base
from app.core.config import settings


def _prepare_async_db(url: str) -> tuple[str, Dict[str, Any]]:
    """Normalize Neon/Render/Supabase postgres URLs for asyncpg."""
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://") :]

    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    connect_args: Dict[str, Any] = {}

    ssl_modes = qs.pop("sslmode", [])
    qs.pop("channel_binding", None)
    if ssl_modes and ssl_modes[0] in ("require", "verify-ca", "verify-full"):
        connect_args["ssl"] = "require"
    elif "neon.tech" in (parsed.hostname or "") or "supabase.co" in (parsed.hostname or ""):
        connect_args["ssl"] = "require"

    clean_query = urlencode(qs, doseq=True)
    clean_url = urlunparse(parsed._replace(query=clean_query))
    return clean_url, connect_args


_db_url, _connect_args = _prepare_async_db(settings.DATABASE_URL)

engine = create_async_engine(
    _db_url,
    echo=settings.DEBUG,
    future=True,
    pool_pre_ping=True,
    connect_args=_connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

Base = declarative_base()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that provides an asynchronous database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
