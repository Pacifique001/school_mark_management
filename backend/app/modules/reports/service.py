from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional, Tuple
import uuid
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from .schemas import (
    ClassStudentOption,
    ProgressiveReportResponse,
    ProgressiveSubjectRow,
    ProgressiveTotals,
    ReportClassOption,
    StudentReportCardResponse,
    SubjectReportRow,
    TermMarkCell,
)

OPTIONAL_CODES = {
    "FR", "FRE", "FRENCH", "ICT", "SNIE", "PE", "PES", "REL", "RELIGION",
    "CRE", "KIS", "KISW", "KISWAHILI", "ELCS", "MUS", "MUSIC", "ART", "FA",
}


def compute_ttc_grade(pct: Optional[float]) -> Tuple[str, int]:
    """Official 7-band TTC Grading Scale."""
    if pct is None:
        return "-", 0
    if pct >= 80:
        return "A", 6
    if pct >= 75:
        return "B", 5
    if pct >= 70:
        return "C", 4
    if pct >= 65:
        return "D", 3
    if pct >= 60:
        return "E", 2
    if pct >= 50:
        return "S", 1
    return "F", 0


class ReportService:
    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def _is_dos_or_admin(roles: List[str]) -> bool:
        return any(r in ("DEAN_STUDIES", "ADMIN", "PRINCIPAL") for r in roles)

    async def list_report_classes(self, current_user) -> List[ReportClassOption]:
        if self._is_dos_or_admin(current_user.roles):
            rows = (
                await self.db.execute(
                    text("SELECT id, display_name FROM acad.classes ORDER BY display_name ASC")
                )
            ).mappings().all()
        elif current_user.teacher_id is not None:
            rows = (
                await self.db.execute(
                    text("""
                        SELECT id, display_name
                        FROM acad.classes
                        WHERE class_teacher_id = :tid
                        ORDER BY display_name ASC
                    """),
                    {"tid": current_user.teacher_id},
                )
            ).mappings().all()
        else:
            rows = []
        return [ReportClassOption(id=r["id"], display_name=r["display_name"]) for r in rows]

    async def assert_can_view_class_report(self, class_id: int, current_user) -> None:
        if self._is_dos_or_admin(current_user.roles):
            return
        if current_user.teacher_id is not None:
            ct_id = (
                await self.db.execute(
                    text("SELECT class_teacher_id FROM acad.classes WHERE id = :cid"),
                    {"cid": class_id},
                )
            ).scalar()
            if ct_id == current_user.teacher_id:
                return
        raise HTTPException(
            status_code=403,
            detail="Only DOS or the assigned Class Teacher can view reports for this class.",
        )

    async def list_class_students(self, class_id: int) -> List[ClassStudentOption]:
        rows = (
            await self.db.execute(
                text("""
                    SELECT e.id::text AS enrollment_id, s.id::text AS student_id,
                           s.full_name, s.admission_no
                    FROM people.enrollments e
                    JOIN people.students s ON s.id = e.student_id
                    WHERE e.class_id = :cid AND e.status = 'ACTIVE'
                    ORDER BY s.full_name ASC
                """),
                {"cid": class_id},
            )
        ).mappings().all()
        return [
            ClassStudentOption(
                enrollment_id=r["enrollment_id"],
                student_id=r["student_id"],
                full_name=r["full_name"],
                admission_no=r["admission_no"],
            )
            for r in rows
        ]

    async def get_progressive_report(
        self,
        class_id: int,
        student_id: Optional[str] = None,
        enrollment_id: Optional[str] = None,
    ) -> ProgressiveReportResponse:
        # 1. Load class & academic year
        cls_row = (
            await self.db.execute(
                text("""
                    SELECT c.id, c.display_name, ay.label AS academic_year_name, c.academic_year_id
                    FROM acad.classes c
                    JOIN acad.academic_years ay ON ay.id = c.academic_year_id
                    WHERE c.id = :cid
                """),
                {"cid": class_id},
            )
        ).mappings().first()
        if not cls_row:
            raise HTTPException(status_code=404, detail="Class not found")

        # 2. Load active enrollments in class
        enrollments = (
            await self.db.execute(
                text("""
                    SELECT e.id::text AS enrollment_id, s.id::text AS student_id,
                           s.full_name, COALESCE(s.admission_no, '') AS admission_no
                    FROM people.enrollments e
                    JOIN people.students s ON s.id = e.student_id
                    WHERE e.class_id = :cid AND e.status = 'ACTIVE'
                    ORDER BY s.full_name ASC
                """),
                {"cid": class_id},
            )
        ).mappings().all()

        if not enrollments:
            raise HTTPException(status_code=404, detail="No active students enrolled in this class")

        target_enr = None
        if enrollment_id:
            target_enr = next((e for e in enrollments if e["enrollment_id"] == enrollment_id), None)
        elif student_id:
            target_enr = next((e for e in enrollments if e["student_id"] == student_id), None)
        else:
            target_enr = enrollments[0]

        if not target_enr:
            raise HTTPException(status_code=404, detail="Student enrollment not found in this class")

        # 3. Load subjects that have assessments in this class (or fallback to teacher_assignments)
        subj_rows = (
            await self.db.execute(
                text("""
                    SELECT DISTINCT s.id, s.code, COALESCE(s.name, s.code) AS name, s.category
                    FROM acad.subjects s
                    WHERE s.id IN (
                        SELECT DISTINCT subject_id FROM assess.assessments WHERE class_id = :cid AND subject_id IS NOT NULL
                        UNION
                        SELECT DISTINCT subject_id FROM people.teacher_assignments WHERE class_id = :cid
                    )
                    ORDER BY s.code ASC
                """),
                {"cid": class_id},
            )
        ).mappings().all()

        # 4. Load all assessments and marks for this class across terms 1, 2, 3
        assess_rows = (
            await self.db.execute(
                text("""
                    SELECT a.id::text AS assessment_id, a.subject_id, a.max_mark,
                           t.number AS term_num, ap.kind::text AS period_kind,
                           a.assessment_type::text AS assessment_type
                    FROM assess.assessments a
                    JOIN acad.terms t ON t.id = a.term_id
                    LEFT JOIN acad.assessment_periods ap ON ap.id = a.assessment_period_id
                    WHERE a.class_id = :cid AND a.subject_id IS NOT NULL
                      AND (a.counts_in_total = true OR a.origin = 'TEMPLATE' OR ap.kind IN ('PERIODIC', 'END_TERM_EXAM'))
                """),
                {"cid": class_id},
            )
        ).mappings().all()

        assess_meta = {r["assessment_id"]: r for r in assess_rows}

        # Load marks for all enrolled students in this class for those assessments
        marks_rows = (
            await self.db.execute(
                text("""
                    SELECT m.assessment_id::text AS assessment_id,
                           m.enrollment_id::text AS enrollment_id,
                           m.score
                    FROM assess.marks m
                    JOIN assess.assessments a ON a.id = m.assessment_id
                    WHERE a.class_id = :cid AND m.flag = 'PRESENT' AND m.score IS NOT NULL
                """),
                {"cid": class_id},
            )
        ).mappings().all()

        # Group marks: (enrollment_id, subject_id, term_num, kind_bucket) -> list of (score, max_mark)
        # kind_bucket is 'EX' if period_kind == 'END_TERM_EXAM' or assessment_type == 'EXAM', else 'TS'
        grouped: Dict[Tuple[str, int, int, str], List[Tuple[float, float]]] = {}
        subj_max_ts: Dict[int, float] = {}
        subj_max_ex: Dict[int, float] = {}

        for a in assess_rows:
            sid = a["subject_id"]
            is_exam = (a["period_kind"] == "END_TERM_EXAM") or (a["assessment_type"] == "EXAM")
            mmax = float(a["max_mark"] or 0)
            if is_exam:
                if mmax > subj_max_ex.get(sid, 0):
                    subj_max_ex[sid] = mmax
            else:
                if mmax > subj_max_ts.get(sid, 0):
                    subj_max_ts[sid] = mmax

        for mr in marks_rows:
            am = assess_meta.get(mr["assessment_id"])
            if not am:
                continue
            sid = am["subject_id"]
            tnum = int(am["term_num"] or 1)
            is_exam = (am["period_kind"] == "END_TERM_EXAM") or (am["assessment_type"] == "EXAM")
            bucket = "EX" if is_exam else "TS"
            grouped.setdefault((mr["enrollment_id"], sid, tnum, bucket), []).append(
                (float(mr["score"]), float(am["max_mark"] or 0))
            )

        def calc_student_term_subject(enr_id: str, sid: int, tnum: int, max_ts: float, max_ex: float) -> Tuple[TermMarkCell, float]:
            """Returns (TermMarkCell, attempted_max_for_term)."""
            ts_list = grouped.get((enr_id, sid, tnum, "TS"), [])
            ex_list = grouped.get((enr_id, sid, tnum, "EX"), [])

            ts_val: Optional[float] = None
            if ts_list:
                # Average periodic marks in that term so it aligns with max_ts
                ts_val = round(sum(s for s, _ in ts_list) / len(ts_list), 1)

            ex_val: Optional[float] = None
            if ex_list:
                ex_val = round(sum(s for s, _ in ex_list) / len(ex_list), 1)

            if ts_val is None and ex_val is None:
                return TermMarkCell(ts=None, ex=None, tot=None, gr="-"), 0.0

            tot_val = round((ts_val or 0.0) + (ex_val or 0.0), 1)
            att_max = (max_ts if ts_val is not None else 0.0) + (max_ex if ex_val is not None else 0.0)
            pct = (tot_val / att_max * 100.0) if att_max > 0 else None
            gr, _ = compute_ttc_grade(pct)
            return TermMarkCell(ts=ts_val, ex=ex_val, tot=tot_val, gr=gr), att_max

        # Compute totals & percentages for EVERY student in class for ranking
        student_term_pcts: Dict[int, Dict[str, Optional[float]]] = {1: {}, 2: {}, 3: {}}
        student_ann_pcts: Dict[str, Optional[float]] = {}

        for e in enrollments:
            eid = e["enrollment_id"]
            ann_tot_sum = 0.0
            ann_att_sum = 0.0
            for tnum in (1, 2, 3):
                t_tot = 0.0
                t_att = 0.0
                for s in subj_rows:
                    sid = s["id"]
                    m_ts = subj_max_ts.get(sid) or subj_max_ex.get(sid) or 20.0
                    m_ex = subj_max_ex.get(sid) or m_ts
                    cell, att = calc_student_term_subject(eid, sid, tnum, m_ts, m_ex)
                    if cell.tot is not None:
                        t_tot += cell.tot
                        t_att += att
                if t_att > 0:
                    student_term_pcts[tnum][eid] = (t_tot / t_att) * 100.0
                    ann_tot_sum += t_tot
                    ann_att_sum += t_att
                else:
                    student_term_pcts[tnum][eid] = None
            student_ann_pcts[eid] = (ann_tot_sum / ann_att_sum * 100.0) if ann_att_sum > 0 else None

        def get_rank_str(pct_map: Dict[str, Optional[float]], target_eid: str) -> str:
            val = pct_map.get(target_eid)
            if val is None:
                return f"- out of {len(enrollments)}"
            ranked = sorted(
                [v for v in pct_map.values() if v is not None],
                reverse=True,
            )
            pos = ranked.index(val) + 1
            return f"{pos} out of {len(enrollments)}"

        # Build rows for target student
        target_eid = target_enr["enrollment_id"]
        subject_rows_out: List[ProgressiveSubjectRow] = []

        sum_max_ts = 0.0
        sum_max_ex = 0.0
        sum_max_tot = 0.0
        sum_max_gr = 0

        t_sums = {1: {"ts": 0.0, "ex": 0.0, "tot": 0.0, "att": 0.0, "gr": 0, "has_ts": False, "has_ex": False, "has_tot": False},
                  2: {"ts": 0.0, "ex": 0.0, "tot": 0.0, "att": 0.0, "gr": 0, "has_ts": False, "has_ex": False, "has_tot": False},
                  3: {"ts": 0.0, "ex": 0.0, "tot": 0.0, "att": 0.0, "gr": 0, "has_ts": False, "has_ex": False, "has_tot": False}}

        ann_tot_all = 0.0
        ann_att_all = 0.0
        ann_gr_all = 0

        for s in subj_rows:
            sid = s["id"]
            code_up = (s["code"] or "").upper()
            section = "optional" if (code_up in OPTIONAL_CODES or (s["category"] or "").upper() == "OPTIONAL") else "core"

            m_ts = subj_max_ts.get(sid) or subj_max_ex.get(sid) or 20.0
            m_ex = subj_max_ex.get(sid) or m_ts
            m_tot = m_ts + m_ex

            c1, a1 = calc_student_term_subject(target_eid, sid, 1, m_ts, m_ex)
            c2, a2 = calc_student_term_subject(target_eid, sid, 2, m_ts, m_ex)
            c3, a3 = calc_student_term_subject(target_eid, sid, 3, m_ts, m_ex)

            for tnum, cell, att in ((1, c1, a1), (2, c2, a2), (3, c3, a3)):
                if cell.ts is not None:
                    t_sums[tnum]["ts"] += cell.ts
                    t_sums[tnum]["has_ts"] = True
                if cell.ex is not None:
                    t_sums[tnum]["ex"] += cell.ex
                    t_sums[tnum]["has_ex"] = True
                if cell.tot is not None:
                    t_sums[tnum]["tot"] += cell.tot
                    t_sums[tnum]["att"] += att
                    t_sums[tnum]["has_tot"] = True
                    _, pts = compute_ttc_grade((cell.tot / att * 100.0) if att > 0 else None)
                    t_sums[tnum]["gr"] += pts

            subj_ann_tot = sum(c.tot for c in (c1, c2, c3) if c.tot is not None)
            subj_ann_att = a1 + a2 + a3
            subj_ann_max = m_tot * 3
            if subj_ann_att > 0:
                subj_ann_pct = round(subj_ann_tot / subj_ann_att * 100.0, 1)
                subj_ann_gr, subj_ann_pts = compute_ttc_grade(subj_ann_pct)
                ann_tot_all += subj_ann_tot
                ann_att_all += subj_ann_att
                ann_gr_all += subj_ann_pts
            else:
                subj_ann_tot_out = None
                subj_ann_pct = None
                subj_ann_gr = "-"

            sum_max_ts += m_ts
            sum_max_ex += m_ex
            sum_max_tot += m_tot
            sum_max_gr += 6

            subject_rows_out.append(
                ProgressiveSubjectRow(
                    subject_id=sid,
                    code=s["code"],
                    name=s["name"],
                    section=section,
                    max_ts=m_ts,
                    max_ex=m_ex,
                    max_tot=m_tot,
                    max_gr=6,
                    term1=c1,
                    term2=c2,
                    term3=c3,
                    annual_tot=round(subj_ann_tot, 1) if subj_ann_att > 0 else None,
                    annual_max=subj_ann_max,
                    annual_pct=subj_ann_pct,
                    annual_gr=subj_ann_gr,
                )
            )

        def fmt_pct(tot: float, att: float) -> str:
            return f"{(tot / att * 100.0):.2f}%" if att > 0 else "-"

        ann_pct_str = fmt_pct(ann_tot_all, ann_att_all)
        ann_pct_val = (ann_tot_all / ann_att_all * 100.0) if ann_att_all > 0 else None
        decision = ""
        if ann_pct_val is not None:
            decision = "Promoted" if ann_pct_val >= 50.0 else "2nd sitting"

        totals = ProgressiveTotals(
            max_ts=round(sum_max_ts, 1),
            max_ex=round(sum_max_ex, 1),
            max_tot=round(sum_max_tot, 1),
            max_gr=sum_max_gr,
            t1_ts=round(t_sums[1]["ts"], 1) if t_sums[1]["has_ts"] else None,
            t1_ex=round(t_sums[1]["ex"], 1) if t_sums[1]["has_ex"] else None,
            t1_tot=round(t_sums[1]["tot"], 1) if t_sums[1]["has_tot"] else None,
            t1_gr=t_sums[1]["gr"] if t_sums[1]["has_tot"] else None,
            t1_pct=fmt_pct(t_sums[1]["tot"], t_sums[1]["att"]),
            t1_pos=get_rank_str(student_term_pcts[1], target_eid),
            t2_ts=round(t_sums[2]["ts"], 1) if t_sums[2]["has_ts"] else None,
            t2_ex=round(t_sums[2]["ex"], 1) if t_sums[2]["has_ex"] else None,
            t2_tot=round(t_sums[2]["tot"], 1) if t_sums[2]["has_tot"] else None,
            t2_gr=t_sums[2]["gr"] if t_sums[2]["has_tot"] else None,
            t2_pct=fmt_pct(t_sums[2]["tot"], t_sums[2]["att"]),
            t2_pos=get_rank_str(student_term_pcts[2], target_eid),
            t3_ts=round(t_sums[3]["ts"], 1) if t_sums[3]["has_ts"] else None,
            t3_ex=round(t_sums[3]["ex"], 1) if t_sums[3]["has_ex"] else None,
            t3_tot=round(t_sums[3]["tot"], 1) if t_sums[3]["has_tot"] else None,
            t3_gr=t_sums[3]["gr"] if t_sums[3]["has_tot"] else None,
            t3_pct=fmt_pct(t_sums[3]["tot"], t_sums[3]["att"]),
            t3_pos=get_rank_str(student_term_pcts[3], target_eid),
            ann_tot=round(ann_tot_all, 1) if ann_att_all > 0 else None,
            ann_max=round(sum_max_tot * 3, 1),
            ann_pct=ann_pct_str,
            ann_gr=ann_gr_all if ann_att_all > 0 else None,
            ann_pos=get_rank_str(student_ann_pcts, target_eid),
        )

        return ProgressiveReportResponse(
            academic_year=cls_row["academic_year_name"],
            class_id=cls_row["id"],
            class_name=cls_row["display_name"],
            student_id=target_enr["student_id"],
            enrollment_id=target_eid,
            student_name=target_enr["full_name"],
            registration_number=target_enr["admission_no"] or "-",
            subjects=subject_rows_out,
            totals=totals,
            first_decision=decision,
            final_decision=decision,
            date_str=f"Date: {date.today().strftime('%B %d, %Y')}",
        )

    async def get_student_report_card(
        self, enrollment_id: uuid.UUID, term_id: uuid.UUID
    ) -> StudentReportCardResponse:
        # Delegate to live progressive report for compatibility
        enr = (
            await self.db.execute(
                text("SELECT class_id FROM people.enrollments WHERE id = :eid"),
                {"eid": enrollment_id},
            )
        ).mappings().first()
        if not enr:
            raise HTTPException(status_code=404, detail="Enrollment not found")
        class_id = enr.get("class_id")
        if class_id is None:
            return StudentReportCardResponse(
                school_name="TTC SAVE",
                school_code="221311",
                academic_year="2026-2027",
                term_name=enr.get("term_name") or "Term 1",
                student_name=enr.get("student_name") or "",
                admission_number=enr.get("admission_number") or "",
                class_name=enr.get("class_name") or "",
                roll_number=enr.get("roll_number"),
                subjects=[],
                total_possible=Decimal("0"),
                total_students=0,
                issue_date=date.today(),
            )
        prog = await self.get_progressive_report(class_id=class_id, enrollment_id=str(enrollment_id))
        rows = [
            SubjectReportRow(
                subject_code=s.code,
                subject_name=s.name,
                ca_score=Decimal(str(s.term1.ts)) if s.term1.ts is not None else None,
                ca_max=Decimal(str(s.max_ts)),
                exam_score=Decimal(str(s.term1.ex)) if s.term1.ex is not None else None,
                exam_max=Decimal(str(s.max_ex)),
                total_score=Decimal(str(s.term1.tot)) if s.term1.tot is not None else None,
                total_max=Decimal(str(s.max_tot)),
                grade=s.term1.gr,
            )
            for s in prog.subjects
        ]
        return StudentReportCardResponse(
            school_name="TTC SAVE",
            school_code="221311",
            academic_year=prog.academic_year,
            term_name="Term 1",
            student_name=prog.student_name,
            admission_number=prog.registration_number,
            class_name=prog.class_name,
            subjects=rows,
            total_obtained=Decimal(str(prog.totals.t1_tot)) if prog.totals.t1_tot is not None else None,
            total_possible=Decimal(str(prog.totals.max_tot)),
            overall_grade=str(prog.totals.t1_gr) if prog.totals.t1_gr is not None else None,
            total_students=0,
            issue_date=date.today(),
        )
