from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require, require_role
from .schemas import (
    AcademicYearResponse,
    AcademicYearCreate,
    TermResponse,
    TermCreate,
    PeriodResponse,
    PeriodCreate,
    LevelResponse,
    CombinationResponse,
    CombinationCreate,
    CombinationUpdate,
    ClassResponse,
    ClassCreate,
    ClassUpdate,
    SubjectResponse,
    SubjectCreate,
    SubjectUpdate,
    SubjectAliasResponse,
    SubjectAliasCreate,
)
from .service import AcademicService

router = APIRouter(prefix="", tags=["Academic Setup"])


# Academic Years
@router.get("/academic-years", response_model=List[AcademicYearResponse])
async def list_academic_years(db: AsyncSession = Depends(get_db)):
    service = AcademicService(db)
    return await service.list_academic_years()


@router.post("/academic-years", response_model=AcademicYearResponse, status_code=status.HTTP_201_CREATED)
async def create_academic_year(
    req: AcademicYearCreate,
    current_user: CurrentUser = Depends(require("acad.config")),
    db: AsyncSession = Depends(get_db),
):
    service = AcademicService(db)
    return await service.create_academic_year(req.model_dump(), current_user.id)


# Terms
@router.get("/terms", response_model=List[TermResponse])
async def list_terms(year_id: Optional[int] = None, db: AsyncSession = Depends(get_db)):
    service = AcademicService(db)
    return await service.list_terms(year_id)


@router.post("/terms", response_model=TermResponse, status_code=status.HTTP_201_CREATED)
async def create_term(
    req: TermCreate,
    current_user: CurrentUser = Depends(require("acad.config")),
    db: AsyncSession = Depends(get_db),
):
    service = AcademicService(db)
    return await service.create_term(req.model_dump(), current_user.id)


# Periods
@router.get("/periods", response_model=List[PeriodResponse])
async def list_periods(term_id: Optional[int] = None, db: AsyncSession = Depends(get_db)):
    service = AcademicService(db)
    return await service.list_periods(term_id)


# Levels
@router.get("/levels", response_model=List[LevelResponse])
async def list_levels(db: AsyncSession = Depends(get_db)):
    service = AcademicService(db)
    return await service.list_levels()


# Combinations
@router.get("/combinations", response_model=List[CombinationResponse])
async def list_combinations(db: AsyncSession = Depends(get_db)):
    service = AcademicService(db)
    return await service.list_combinations()


@router.post("/combinations", response_model=CombinationResponse, status_code=status.HTTP_201_CREATED)
async def create_combination(
    req: CombinationCreate,
    current_user: CurrentUser = Depends(require("acad.config")),
    db: AsyncSession = Depends(get_db),
):
    service = AcademicService(db)
    return await service.create_combination(req.model_dump(), current_user.id)


@router.patch("/combinations/{comb_id}", response_model=CombinationResponse)
async def update_combination(
    comb_id: int,
    req: CombinationUpdate,
    current_user: CurrentUser = Depends(require("acad.config")),
    db: AsyncSession = Depends(get_db),
):
    service = AcademicService(db)
    return await service.update_combination(comb_id, req.model_dump(exclude_none=True))


@router.delete("/combinations/{comb_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_combination(
    comb_id: int,
    current_user: CurrentUser = Depends(require("acad.config")),
    db: AsyncSession = Depends(get_db),
):
    service = AcademicService(db)
    await service.delete_combination(comb_id)


# Classes
@router.get("/classes", response_model=List[ClassResponse])
async def list_classes(year_id: Optional[int] = None, db: AsyncSession = Depends(get_db)):
    service = AcademicService(db)
    return await service.list_classes(year_id)


@router.post("/classes", response_model=ClassResponse, status_code=status.HTTP_201_CREATED)
async def create_class(
    req: ClassCreate,
    current_user: CurrentUser = Depends(require("acad.config")),
    db: AsyncSession = Depends(get_db),
):
    service = AcademicService(db)
    return await service.create_class(req.model_dump(), current_user.id)


@router.patch("/classes/{class_id}", response_model=ClassResponse)
async def update_class(
    class_id: int,
    req: ClassUpdate,
    current_user: CurrentUser = Depends(require("acad.config")),
    db: AsyncSession = Depends(get_db),
):
    service = AcademicService(db)
    return await service.update_class(class_id, req.model_dump(exclude_none=True))


@router.patch("/classes/{class_id}/class-teacher", response_model=ClassResponse)
async def assign_class_teacher(
    class_id: int,
    req: ClassUpdate,
    current_user: CurrentUser = Depends(require_role(["DEAN_STUDIES", "PRINCIPAL", "ADMIN"])),
    db: AsyncSession = Depends(get_db),
):
    """Assigns or clears the class teacher for a class (DOS, Head Teacher, or Admin)."""
    service = AcademicService(db)
    return await service.update_class(class_id, {"class_teacher_id": req.class_teacher_id})


@router.delete("/classes/{class_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_class(
    class_id: int,
    current_user: CurrentUser = Depends(require("acad.config")),
    db: AsyncSession = Depends(get_db),
):
    service = AcademicService(db)
    await service.delete_class(class_id)


# Subjects
@router.get("/subjects", response_model=List[SubjectResponse])
async def list_subjects(db: AsyncSession = Depends(get_db)):
    service = AcademicService(db)
    return await service.list_subjects()


@router.post("/subjects", response_model=SubjectResponse, status_code=status.HTTP_201_CREATED)
async def create_subject(
    req: SubjectCreate,
    current_user: CurrentUser = Depends(require("acad.config")),
    db: AsyncSession = Depends(get_db),
):
    service = AcademicService(db)
    return await service.create_subject(req.model_dump(), current_user.id)


@router.patch("/subjects/{subject_id}", response_model=SubjectResponse)
async def update_subject(
    subject_id: int,
    req: SubjectUpdate,
    current_user: CurrentUser = Depends(require("acad.config")),
    db: AsyncSession = Depends(get_db),
):
    service = AcademicService(db)
    return await service.update_subject(subject_id, req.model_dump(exclude_none=True))


@router.delete("/subjects/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subject(
    subject_id: int,
    current_user: CurrentUser = Depends(require("acad.config")),
    db: AsyncSession = Depends(get_db),
):
    service = AcademicService(db)
    await service.delete_subject(subject_id)


# Aliases
@router.get("/subject-aliases", response_model=List[SubjectAliasResponse])
async def list_aliases(db: AsyncSession = Depends(get_db)):
    service = AcademicService(db)
    return await service.list_aliases()
