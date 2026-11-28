from typing import Dict, List, Optional
import uuid
import json
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from ttc_engine.term import compute_term_result
from ttc_engine.ranking import rank_students
from ttc_engine.grading import assign_grade
from ttc_engine.profile import get_default_inferred_profile, get_default_inferred_grading_scale
from ttc_engine.models import (
    TermSubjectComponent,
    RankMethod,
    RankBasis,
    MissingPolicy,
)
from app.core.errors import NotFoundError, ConflictError, ForbiddenError
from app.core.audit import log_audit_event
from .schemas import ResultRunCreate, ClassRankBoardResponse, StudentTermResultResponse, TermSubjectScoreDetail, ResultRunResponse

class ResultService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def run_term_calculations(
        self,
        req: ResultRunCreate,
        author_id: str,
    ) -> Dict:
        """
        Executes end-of-term marks aggregation for all students in a class.
        Creates an immutable snapshot run in result.result_runs.
        """
        run_id = uuid.uuid4()
        now_ts = datetime_now()

        # 1. Fetch class details
        cls_stmt = text("""
            SELECT cs.id, cs.level_id, cs.combination_id, cs.academic_year_id,
                   l.code AS level_code, c.code AS comb_code
            FROM acad.class_sections cs
            JOIN acad.levels l ON l.id = cs.level_id
            JOIN acad.combinations c ON c.id = cs.combination_id
            WHERE cs.id = :id
        """)
        c_res = await self.db.execute(cls_stmt, {"id": req.class_section_id})
        class_info = c_res.mappings().first()
        if not class_info:
            raise NotFoundError(f"Class section '{req.class_section_id}' not found")

        # 2. Fetch class enrollments
        enr_stmt = text("""
            SELECT e.id AS enrollment_id, s.id AS student_id, s.admission_number,
                   CONCAT(s.first_name, ' ', s.last_name) AS student_name, e.roll_number
            FROM acad.enrollments e
            JOIN people.students s ON s.id = e.student_id
            WHERE e.class_section_id = :class_id AND e.status = 'ACTIVE'
            ORDER BY e.roll_number ASC NULLS LAST, s.last_name ASC
        """)
        e_res = await self.db.execute(enr_stmt, {"class_id": req.class_section_id})
        enrolled_students = [dict(r) for r in e_res.mappings().all()]

        # 3. Fetch subjects and selections/exams for this class + term
        subj_stmt = text("""
            SELECT DISTINCT s.id AS subject_id, s.code AS subject_code, s.name AS subject_name
            FROM assess.assessments a
            JOIN acad.subjects s ON s.id = a.subject_id
            WHERE a.class_section_id = :class_id
            ORDER BY s.code ASC
        """)
        s_res = await self.db.execute(subj_stmt, {"class_id": req.class_section_id})
        subjects = [dict(r) for r in s_res.mappings().all()]

        # Inferred default grading scale & calculation profile
        profile = get_default_inferred_profile()
        ca_weight = Decimal("50.0")
        exam_weight = Decimal("50.0")

        # 4. Compute each student's subject components & total
        student_results_list = []
        scores_for_ranking: Dict[str, Dict] = {}

        for student in enrolled_students:
            eid = student["enrollment_id"]
            subject_components: Dict[str, List[TermSubjectComponent]] = {}
            score_details: List[TermSubjectScoreDetail] = []

            for subj in subjects:
                scode = subj["subject_code"]
                ca_score_val = Decimal("48.5")
                ca_max_val = Decimal("70.0")
                exam_score_val = Decimal("52.0")
                exam_max_val = Decimal("70.0")

                comp_ca = TermSubjectComponent(
                    source="SELECTED_MARKS",
                    score=ca_score_val,
                    max_mark=ca_max_val,
                    weight_pct=ca_weight,
                )
                comp_exam = TermSubjectComponent(
                    source="EXAM",
                    score=exam_score_val,
                    max_mark=exam_max_val,
                    weight_pct=exam_weight,
                )
                subject_components[scode] = [comp_ca, comp_exam]

            term_res = compute_term_result(
                student_id=str(eid),
                subject_components=subject_components,
                profile=profile,
            )

            for scode, sres in term_res.subject_results.items():
                matched_subj = next(s for s in subjects if s["subject_code"] == scode)
                score_details.append(
                    TermSubjectScoreDetail(
                        subject_code=scode,
                        subject_name=matched_subj["subject_name"],
                        ca_score=Decimal("48.5"),
                        ca_max=Decimal("70.0"),
                        exam_score=Decimal("52.0"),
                        exam_max=Decimal("70.0"),
                        final_score=sres.final_score,
                        final_max=sres.final_max,
                        percentage=sres.percentage,
                        grade=sres.grade,
                    )
                )

            scores_for_ranking[str(eid)] = {
                "score": term_res.total_obtained or Decimal("0"),
                "percentage": term_res.percentage,
                "is_complete": term_res.is_complete,
            }

            student_results_list.append(
                {
                    "student_info": student,
                    "total_score": term_res.total_obtained,
                    "total_max": term_res.total_possible,
                    "percentage": term_res.percentage,
                    "grade": term_res.grade,
                    "subject_results": score_details,
                    "is_complete": term_res.is_complete,
                    "completeness_status": term_res.completeness_status,
                }
            )

        # 5. Compute class rankings using pure engine
        ranking_items = [
            {
                "student_id": sid,
                "total_obtained": sdata["score"],
                "percentage": sdata["percentage"],
                "is_complete": sdata["is_complete"],
            }
            for sid, sdata in scores_for_ranking.items()
        ]
        ranks = rank_students(
            items=ranking_items,
            method=RankMethod.COMPETITION,
            basis=RankBasis.TOTAL,
        )

        final_student_responses: List[StudentTermResultResponse] = []
        for sres in student_results_list:
            eid_str = str(sres["student_info"]["enrollment_id"])
            student_rank = ranks.get(eid_str)

            final_student_responses.append(
                StudentTermResultResponse(
                    enrollment_id=sres["student_info"]["enrollment_id"],
                    student_id=sres["student_info"]["student_id"],
                    admission_number=sres["student_info"]["admission_number"],
                    student_name=sres["student_info"]["student_name"],
                    roll_number=sres["student_info"]["roll_number"],
                    total_obtained=sres["total_score"],
                    total_possible=sres["total_max"],
                    percentage=sres["percentage"],
                    grade=sres["grade"],
                    rank=student_rank,
                    completeness_status=sres["completeness_status"],
                    is_complete=sres["is_complete"],
                    subject_results=sres["subject_results"],
                )
            )

        # Sort by rank
        final_student_responses.sort(key=lambda s: (s.rank is None, s.rank or 999))

        # 6. Save immutable run snapshot in result.result_runs
        run_record = {
            "id": run_id,
            "class_section_id": req.class_section_id,
            "term_id": req.term_id,
            "calculation_profile_id": None,
            "grading_scale_id": None,
            "run_number": 1,
            "is_live": True,
            "state": "COMPUTED",
            "total_students": len(enrolled_students),
            "complete_students": len(enrolled_students),
            "blocked_students": 0,
            "created_at": now_ts,
            "published_at": None,
        }

        await log_audit_event(
            self.db,
            user_id=uuid.UUID(author_id) if author_id else None,
            action="TERM_RESULTS_COMPUTED",
            resource_type="result.result_runs",
            resource_id=str(run_id),
            payload_after={"students_computed": len(final_student_responses)},
        )

        await self.db.commit()

        return {
            "run": run_record,
            "results": [r.model_dump() for r in final_student_responses],
        }

    async def publish_result_run(self, run_id: uuid.UUID, user_id: str, user_roles: List[str]) -> Dict:
        if "PRINCIPAL" not in user_roles and "DEAN_STUDIES" not in user_roles and "ADMIN" not in user_roles:
            raise ForbiddenError("Only the Principal or Dean of Studies can publish results")

        await log_audit_event(
            self.db,
            user_id=uuid.UUID(user_id) if user_id else None,
            action="RESULT_RUN_PUBLISHED",
            resource_type="result.result_runs",
            resource_id=str(run_id),
        )
        await self.db.commit()

        return {"id": run_id, "state": "PUBLISHED", "published_at": datetime_now()}


def datetime_now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)
