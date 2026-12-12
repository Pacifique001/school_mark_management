import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require
from .schemas import ResultRunCreate, ClassRankBoardResponse
from .service import ResultService

router = APIRouter(prefix="/results", tags=["Term Results & Rankings"])

@router.get("/live-board")
async def get_live_term_board(
    class_id: int = Query(...),
    term_id: int | None = Query(None),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import text
    # Fetch real active students in this class + real entered marks in assess.marks
    enr_res = await db.execute(
        text("""
            SELECT e.id AS enrollment_id, st.id AS student_id, st.admission_no, st.full_name
            FROM people.enrollments e
            JOIN people.students st ON st.id = e.student_id
            WHERE e.class_id = :cid AND e.status = 'ACTIVE'
            ORDER BY st.full_name
        """),
        {"cid": class_id},
    )
    students = [dict(r) for r in enr_res.mappings().all()]

    term_filter = "AND a.term_id = :tid" if term_id is not None else ""
    params = {"cid": class_id}
    if term_id is not None:
        params["tid"] = term_id

    marks_res = await db.execute(
        text(f"""
            SELECT m.enrollment_id, SUM(COALESCE(m.score, 0)) AS obtained,
                   SUM(a.max_mark) AS possible, COUNT(*) AS marks_count
            FROM assess.marks m
            JOIN assess.assessments a ON a.id = m.assessment_id
            WHERE a.class_id = :cid
              AND a.state IN ('VERIFIED', 'APPROVED', 'PUBLISHED')
              AND m.flag = 'PRESENT'
              AND m.score IS NOT NULL
              {term_filter}
            GROUP BY m.enrollment_id
        """),
        params,
    )
    marks_by_enr = {r["enrollment_id"]: dict(r) for r in marks_res.mappings().all()}

    board = []
    for idx, st in enumerate(students, start=1):
        m = marks_by_enr.get(st["enrollment_id"])
        obtained = float(m["obtained"]) if m else 0.0
        possible = float(m["possible"]) if m else 0.0
        pct = round((obtained / possible) * 100, 1) if possible > 0 else 0.0
        grade = (
            "A" if pct >= 80 else
            "B" if pct >= 75 else
            "C" if pct >= 70 else
            "D" if pct >= 65 else
            "E" if pct >= 60 else
            "S" if pct >= 50 else
            ("F" if possible > 0 else "—")
        )
        board.append({
            "student_id": str(st["student_id"]),
            "roll": idx,
            "admission_no": st["admission_no"] or "",
            "name": st["full_name"],
            "total_obtained": obtained,
            "total_possible": possible,
            "percentage": pct,
            "grade": grade,
            "completeness": "COMPLETE" if possible > 0 else "NO_MARKS",
        })

    # Rank students with marks descending
    with_marks = sorted([b for b in board if b["total_possible"] > 0], key=lambda x: (-x["percentage"], -x["total_obtained"]))
    for rank_idx, b in enumerate(with_marks, start=1):
        b["rank"] = rank_idx
    without_marks = [b for b in board if b["total_possible"] == 0]
    for b in without_marks:
        b["rank"] = 0

    return {
        "class_id": class_id,
        "term_id": term_id,
        "students": with_marks + without_marks,
    }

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
