from typing import Any, Dict
from fastapi import APIRouter, Depends, Query, UploadFile, File
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user
from .service import NeonServices

router = APIRouter(prefix="/neon", tags=["Neon Services"])


class AiPromptRequest(BaseModel):
    prompt: str
    model: str = "gpt-5-mini"


@router.get("/postgres/status")
async def neon_postgres_status(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    svc = NeonServices(db)
    return await svc.postgres_status()


@router.get("/storage/list")
async def neon_storage_list(
    prefix: str = Query(""),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    svc = NeonServices(db)
    return svc.storage_list(prefix=prefix)


@router.post("/storage/upload")
async def neon_storage_upload(
    file: UploadFile = File(...),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    svc = NeonServices(db)
    content = await file.read()
    key = f"uploads/{file.filename or 'file.bin'}"
    return svc.storage_upload_bytes(
        key=key,
        content=content,
        content_type=file.content_type or "application/octet-stream",
    )


@router.get("/ai/models")
async def neon_ai_models(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    svc = NeonServices(db)
    return await svc.ai_gateway_models()


@router.post("/ai/summarize")
async def neon_ai_summarize(
    req: AiPromptRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    svc = NeonServices(db)
    return await svc.ai_gateway_chat(prompt=req.prompt, model=req.model)


@router.get("/functions/ping")
async def neon_functions_ping(
    slug: str = Query("hello"),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    svc = NeonServices(db)
    return await svc.functions_ping(function_slug=slug)


@router.get("/realtime/status")
async def neon_realtime_status(
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    svc = NeonServices(db)
    return svc.realtime_status()
