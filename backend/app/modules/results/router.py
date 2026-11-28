import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from .schemas import ResultRunCreate, ClassRankBoardResponse
from .service import ResultService

router = APIRouter(prefix="/results", tags=["Term Results & Rankings"])

@router.post("/run", response_model=ClassRankBoardResponse, status_code=status.HTTP_201_CREATED)
async def run_term_calculations(
    req: ResultRunCreate,
    current_user: CurrentUser = Depends(require("results.run")),
    db: AsyncSession = Depends(get_db),
):
    service = ResultService(db)
    return await service.run_term_calculations(req, author_id=str(current_user.id))

@router.post("/run/{run_id}/publish")
async def publish_result_run(
    run_id: uuid.UUID,
    current_user: CurrentUser = Depends(require("results.publish")),
    db: AsyncSession = Depends(get_db),
):
    service = ResultService(db)
    return await service.publish_result_run(
        run_id=run_id,
        user_id=str(current_user.id),
        user_roles=current_user.roles,
    )
