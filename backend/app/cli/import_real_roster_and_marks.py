import asyncio
import csv
import pathlib
import re
import uuid
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Dict, List, Optional, Tuple
from sqlalchemy import text
from app.core.db import AsyncSessionLocal


CLASS_MAP: Dict[Tuple[str, str], str] = {
    ("Year 1", "1 MSE A"): "1 MSE A",
    ("Year 1", "1 MSE B"): "1 MSE B",
    ("Year 1", "1 MSE C"): "1 SME C",
    ("Year 1", "1 MSE D"): "1 SME D",
    ("Year 1", "1 ECDLPE A"): "1 ECDLPE A",
    ("Year 1", "1 ECDLPE B"): "1 ECLPE B",
    ("Year 1", "1 SSLE A"): "1 SSLE A",
    ("Year 1", "1 SSLE B"): "1 SSLE B",
    ("Year 1", "1 SSLE C"): "1 SSLE C",
    ("Year 1", "1 SSLE D"): "1 SSLE D",
    ("Year 2", "2SMEA"): "2 SME A",
    ("Year 2", "SME B"): "2 SME B",
    ("Year 2", "SSE A"): "2 SSE A",
    ("Year 2", "SSE B"): "2 SSE B",
    ("Year 2", "LE A"): "2 LE A",
    ("Year 2", "LE B"): "2 LE B",
    ("Year 2", "ECLPE A"): "2 ECLPE A",
    ("Year 2", "ECLPE"): "2 ECLPE B",
    ("Year 3", "SME A"): "3 SME A",
    ("Year 3", "SME B"): "3 SME B",
    ("Year 3", "SME C"): "3 SME C",
    ("Year 3", "ECLPE"): "3 ECLPE",
    ("Year 3", "LE A"): "3 LE A",
    ("Year 3", "LE 3"): "3 LE (LE 3)",
    ("Year 3", "SSE A"): "3 SSE A",
    ("Year 3", "SSE B"): "3 SSE B",
}

SUBJECT_ALIASES = {
    "MATH": "MATH",
    "PHY": "PHY",
    "BIO": "BIO",
    "CHEM": "CHEM",
    "ENG": "ENG",
    "ENGLISH": "ENG",
    "KINY": "KINY",
    "FR": "FR",
    "FRENCH": "FR",
    "PE": "PE",
    "P.E.": "PE",
    "PES": "PES",
    "G&RELIGIOUS STUDY": "GRS",
    "G&RELSTUDY": "GRS",
    "G&RS": "GRS",
    "REL": "REL",
    "ENT": "ENT",
    "ICT": "ICT",
    "PE FOR T": "PE_FOR_T",
    "EHDVP": "EHDVP",
    "ED&HU.DEV.PSY": "EHDVP",
    "TPTL": "TPTL",
    "TP": "TP",
    "TMP MATH": "TMP_MATH",
    "MATH TMP": "TMP_MATH",
    "TMP SET": "TMP_SET",
    "SET TMP": "TMP_SET",
    "TMP CREP": "TMP_CREP",
    "CREP TMP": "TMP_CREP",
    "ELCS": "ELCS",
    "ELCS10": "ELCS",
    "KISW": "KISW",
    "B MATH": "BASIC_MATH",
    "CREP FINE ARTS": "CREP_FINE_ARTS",
    "CREP-FINE ARTS": "CREP_FINE_ARTS",
    "CREP- FINE ARTS": "CREP_FINE_ARTS",
    "CREP MUSIC": "CREP_MUSIC",
    "CREP-MUSIC": "CREP_MUSIC",
    "PREPRIMARYTMP": "PREPRIMARY_TMP",
    "TMP KINY": "TMP_KINY",
    "LANGUAGES DEV IN ECD": "LANGUAGES_DEV_IN_ECD",
    "LITER IN ENG": "LIT_ENG",
    "GEO": "GEO",
    "HIST": "HIST",
    "PROFP.ET.TR10": "PET",
    "TMP SOCIAL&R.STUDIES": "TMP_SOS_REL",
    "FOE": "FOE",
    "SNIE": "SNIE",
    "SN": "SNIE",
    "S.STUD": "SOS",
    "SOCIAL": "SOS",
    "SOCIAL S": "SOS",
    "ECO": "ECON",
    "INTEGR": "INT_SC",
    "INTGR": "INT_SC",
    "INT": "INT_SC",
    "TMP FRENCH": "TMP_FRE",
    "TMP SET_SS_CREP": "TMP_SET_SST_CREP",
    "TMP REL": "TMP_REL",
    "TMP SOS": "TMP_SOS",
}


def parse_subject_col(header: str) -> Tuple[str, float]:
    h = header.strip()
    if not h or h.upper().startswith(("NAMES", "TOTAL", "PERCENTAGE", "RANKING", "GRADE", "%")):
        return "", 0.0
    m = re.match(r"^(.*?)(?:/(\d+(?:\.\d+)?))?$", h)
    if not m:
        return "", 0.0
    raw_name = m.group(1).strip().upper()
    max_mark = float(m.group(2)) if m.group(2) else 10.0
    if raw_name == "ELCS10":
        raw_name = "ELCS"
        max_mark = 10.0
    if raw_name == "PROFP.ET.TR10":
        max_mark = 10.0
    code = SUBJECT_ALIASES.get(raw_name, re.sub(r"[^A-Z0-9]+", "_", raw_name).strip("_"))
    return code, max_mark


async def ensure_terms_and_periods(db) -> Dict[Tuple[int, str], int]:
    # Ensure Terms 1, 2, 3 exist for academic_year_id = 2
    terms_needed = [
        (1, "Term 1 (Oct–Nov)", date(2026, 9, 1), date(2026, 11, 30)),
        (2, "Term 2 (Jan–Mar)", date(2027, 1, 5), date(2027, 3, 31)),
        (3, "Term 3 (Apr–Jul)", date(2027, 4, 15), date(2027, 7, 15)),
    ]
    term_ids: Dict[int, int] = {}
    for num, name, s_on, e_on in terms_needed:
        tid = (
            await db.execute(
                text("SELECT id FROM acad.terms WHERE academic_year_id = 2 AND number = :num"),
                {"num": num},
            )
        ).scalar()
        if not tid:
            tid = (
                await db.execute(
                    text("""
                        INSERT INTO acad.terms (academic_year_id, number, name, starts_on, ends_on)
                        VALUES (2, :num, :name, :s, :e)
                        RETURNING id
                    """),
                    {"num": num, "name": name, "s": s_on, "e": e_on},
                )
            ).scalar_one()
        term_ids[num] = tid

    period_map: Dict[Tuple[int, str], int] = {}
    for tnum, tid in term_ids.items():
        for kind, seq, label in [
            ("PERIODIC", 1, "Periodic Report 1"),
            ("PERIODIC", 2, "Periodic Report 2"),
            ("PERIODIC", 3, "Periodic Report 3"),
            ("END_TERM_EXAM", 1, "End-of-Term Exam"),
        ]:
            pid = (
                await db.execute(
                    text("""
                        SELECT id FROM acad.assessment_periods
                        WHERE term_id = :tid AND kind = CAST(:kind AS acad.period_kind) AND sequence = :seq
                    """),
                    {"tid": tid, "kind": kind, "seq": seq},
                )
            ).scalar()
            if not pid:
                pid = (
                    await db.execute(
                        text("""
                            INSERT INTO acad.assessment_periods (term_id, kind, sequence, label)
                            VALUES (:tid, CAST(:kind AS acad.period_kind), :seq, :label)
                            RETURNING id
                        """),
                        {"tid": tid, "kind": kind, "seq": seq, "label": label},
                    )
                ).scalar_one()
            period_map[(tnum, label)] = pid

    await db.commit()
    return period_map


async def main():
    csv_path = pathlib.Path(__file__).with_name("real_roster_2026.csv")
    rows = list(csv.reader(csv_path.read_text(encoding="utf-8").splitlines()))

    async with AsyncSessionLocal() as db:
        period_map = await ensure_terms_and_periods(db)
        print("Terms & periods ensured:", len(period_map))

        # Ensure 2 ECLPE B exists if needed (copying level_id/combination from 2 ECLPE A)
        cls_rows = (await db.execute(text("SELECT id, display_name, level_id, combination_id FROM acad.classes"))).mappings().all()
        cls_by_name = {r["display_name"]: dict(r) for r in cls_rows}
        if "2 ECLPE B" not in cls_by_name and "2 ECLPE A" in cls_by_name:
            base = cls_by_name["2 ECLPE A"]
            new_cid = (
                await db.execute(
                    text("""
                        INSERT INTO acad.classes (academic_year_id, level_id, combination_id, stream, display_name)
                        VALUES (2, :lid, :comb, 'B', '2 ECLPE B')
                        RETURNING id
                    """),
                    {"lid": base["level_id"], "comb": base["combination_id"]},
                )
            ).scalar_one()
            cls_by_name["2 ECLPE B"] = {"id": new_cid, "display_name": "2 ECLPE B", "level_id": base["level_id"], "combination_id": base["combination_id"]}
            await db.commit()

        # Load subjects
        subj_rows = (await db.execute(text("SELECT id, code FROM acad.subjects"))).mappings().all()
        subj_by_code = {r["code"].upper(): r["id"] for r in subj_rows}

        # Fallback teacher assignment per class for TEACHER_ADDED assessments
        ta_rows = (await db.execute(text("SELECT id, class_id, subject_id FROM people.teacher_assignments"))).mappings().all()
        ta_by_cs = {(r["class_id"], r["subject_id"]): r["id"] for r in ta_rows}
        ta_by_c = {}
        for r in ta_rows:
            ta_by_c.setdefault(r["class_id"], r["id"])
        any_ta = ta_rows[0]["id"] if ta_rows else None

        assess_cache: Dict[Tuple[int, int, int], Tuple[uuid.UUID, Decimal]] = {}

        # Clear placeholder demo students cleanly
        await db.execute(text("""
            DELETE FROM assess.marks
            WHERE enrollment_id IN (
                SELECT e.id FROM people.enrollments e
                JOIN people.students s ON s.id = e.student_id
                WHERE s.full_name LIKE 'STUDENT Demo%' OR s.full_name LIKE 'Periodic Report%'
            )
        """))
        await db.execute(text("DELETE FROM people.enrollments WHERE student_id IN (SELECT id FROM people.students WHERE full_name LIKE 'STUDENT Demo%' OR full_name LIKE 'Periodic Report%')"))
        await db.execute(text("DELETE FROM people.students WHERE full_name LIKE 'STUDENT Demo%' OR full_name LIKE 'Periodic Report%'"))
        await db.commit()

        # Parse CSV blocks
        grade = ""
        raw_class = ""
        report_label = "Periodic Report 1"
        headers: List[str] = []

        blocks: List[Dict] = []
        current_block: Optional[Dict] = None

        for r in rows:
            joined = ",".join(r)
            for i, cell in enumerate(r):
                c = cell.strip()
                if c == "Grade:" and i + 1 < len(r):
                    grade = r[i + 1].strip()
                if c == "Class:" and i + 1 < len(r):
                    raw_class = r[i + 1].strip()
                if c.lower().startswith("periodic report"):
                    if "1" in c:
                        report_label = "Periodic Report 1"
                    elif "2" in c:
                        report_label = "Periodic Report 2"
                    elif "3" in c:
                        report_label = "Periodic Report 3"

            if r and r[0].strip() == "Names":
                headers = [h.strip() for h in r]
                mapped_name = CLASS_MAP.get((grade, raw_class))
                if not mapped_name or mapped_name not in cls_by_name:
                    print(f"SKIP unmapped class: ({grade}, {raw_class})")
                    current_block = None
                    continue
                current_block = {
                    "class_id": cls_by_name[mapped_name]["id"],
                    "class_name": mapped_name,
                    "period_id": period_map[(1, report_label)],
                    "term_id": 2,
                    "headers": headers,
                    "students": [],
                }
                blocks.append(current_block)
                continue

            if current_block and r and r[0].strip():
                name = r[0].strip()
                nl = name.lower()
                if nl in ("average", "...out of marks", "total", "names") or nl.startswith(("periodic report", "grade:", "class:", ",")):
                    if nl.startswith(("periodic report", "grade:", "class:")):
                        current_block = None
                    continue
                current_block["students"].append((name, r))

        print(f"Parsed {len(blocks)} class blocks")

        # Upsert students, enrollments, assessments, and marks
        total_students_enrolled = 0
        total_marks_imported = 0

        for blk in blocks:
            cid = blk["class_id"]
            cname = blk["class_name"]
            pid = blk["period_id"]
            tid = blk["term_id"]
            hdrs = blk["headers"]

            # Ensure all subject codes exist
            col_subjects: List[Tuple[int, int, float]] = []
            for idx, h in enumerate(hdrs[1:], start=1):
                scode, max_m = parse_subject_col(h)
                if not scode:
                    continue
                if scode not in subj_by_code:
                    new_sid = (
                        await db.execute(
                            text("INSERT INTO acad.subjects (code, name) VALUES (:c, :n) RETURNING id"),
                            {"c": scode, "n": h.split("/")[0].strip()},
                        )
                    ).scalar_one()
                    subj_by_code[scode] = new_sid
                col_subjects.append((idx, subj_by_code[scode], max_m))

            # Preload existing enrollments for this class in 1 query
            enr_rows = (
                await db.execute(
                    text("""
                        SELECT LOWER(s.full_name) AS fn, e.id
                        FROM people.enrollments e
                        JOIN people.students s ON s.id = e.student_id
                        WHERE e.class_id = :cid
                    """),
                    {"cid": cid},
                )
            ).mappings().all()
            enr_by_name: Dict[str, uuid.UUID] = {r["fn"]: r["id"] for r in enr_rows}

            seen_names = set()
            block_marks: Dict[Tuple[uuid.UUID, uuid.UUID], Decimal] = {}
            for seq_no, (full_name, row_vals) in enumerate(blk["students"], start=1):
                if full_name in seen_names:
                    continue
                seen_names.add(full_name)

                # Check if student already enrolled in this class
                enr_id = enr_by_name.get(full_name.lower())

                if not enr_id:
                    adm_no = f"TTC/2026/{re.sub(r'[^A-Z0-9]', '', cname.upper())}/{seq_no:02d}"
                    # Check if admission_no exists
                    stu_id = (
                        await db.execute(
                            text("SELECT id FROM people.students WHERE admission_no = :adm"),
                            {"adm": adm_no},
                        )
                    ).scalar()
                    if not stu_id:
                        stu_id = uuid.uuid4()
                        parts = full_name.split(None, 1)
                        surname = parts[0]
                        given = parts[1] if len(parts) > 1 else ""
                        await db.execute(
                            text("""
                                INSERT INTO people.students (id, admission_no, full_name, surname, given_names, status)
                                VALUES (:id, :adm, :fn, :sn, :gn, 'ACTIVE')
                            """),
                            {"id": stu_id, "adm": adm_no, "fn": full_name, "sn": surname, "gn": given},
                        )
                    enr_id = (
                        await db.execute(
                            text("SELECT id FROM people.enrollments WHERE student_id = :sid AND class_id = :cid LIMIT 1"),
                            {"sid": stu_id, "cid": cid},
                        )
                    ).scalar()
                    if not enr_id:
                        enr_id = uuid.uuid4()
                        await db.execute(
                            text("""
                                INSERT INTO people.enrollments (id, student_id, class_id, status)
                                VALUES (:eid, :sid, :cid, 'ACTIVE')
                            """),
                            {"eid": enr_id, "sid": stu_id, "cid": cid},
                        )
                    total_students_enrolled += 1

                # Import marks for this student
                for col_idx, sid, max_m in col_subjects:
                    if col_idx >= len(row_vals):
                        continue
                    raw_val = row_vals[col_idx].strip().replace(",", ".")
                    if not raw_val or raw_val in ("-", "O", "o"):
                        continue
                    try:
                        val_dec = Decimal(raw_val)
                    except InvalidOperation:
                        continue
                    if val_dec < 0:
                        continue

                    cache_key = (cid, sid, pid)
                    if cache_key in assess_cache:
                        aid, db_max = assess_cache[cache_key]
                    else:
                        arow = (
                            await db.execute(
                                text("""
                                    SELECT id, max_mark FROM assess.assessments
                                    WHERE class_id = :cid AND subject_id = :sid AND assessment_period_id = :pid
                                      AND (origin = 'TEMPLATE' OR assessment_type = 'PERIODIC')
                                    LIMIT 1
                                """),
                                {"cid": cid, "sid": sid, "pid": pid},
                            )
                        ).mappings().first()

                        if arow:
                            aid = arow["id"]
                            db_max = Decimal(str(arow["max_mark"]))
                        else:
                            aid = uuid.uuid4()
                            db_max = Decimal(str(max_m))
                            ta_id = ta_by_cs.get((cid, sid)) or ta_by_c.get(cid) or any_ta
                            await db.execute(
                                text("""
                                    INSERT INTO assess.assessments (
                                        id, origin, assessment_type, title, class_id, term_id,
                                        assessment_period_id, subject_id, teacher_assignment_id,
                                        max_mark, state
                                    ) VALUES (
                                        :id, 'TEACHER_ADDED', 'PERIODIC', :title, :cid, :tid,
                                        :pid, :sid, :taid, :mmax, 'DRAFT'
                                    )
                                """),
                                {
                                    "id": aid,
                                    "title": f"{cname} Periodic Report",
                                    "cid": cid,
                                    "tid": tid,
                                    "pid": pid,
                                    "sid": sid,
                                    "taid": ta_id,
                                    "mmax": db_max,
                                },
                            )
                        assess_cache[cache_key] = (aid, db_max)

                    effective_max = min(Decimal(str(max_m)), db_max)
                    if val_dec > effective_max:
                        val_dec = effective_max

                    block_marks[(aid, enr_id)] = val_dec.quantize(Decimal("0.001"))

            if block_marks:
                await db.execute(
                    text("""
                        INSERT INTO assess.marks (assessment_id, enrollment_id, entered_value, score, flag)
                        VALUES (:aid, :eid, :val, :val, 'PRESENT')
                        ON CONFLICT (assessment_id, enrollment_id)
                        DO UPDATE SET entered_value = EXCLUDED.entered_value, score = EXCLUDED.score
                    """),
                    [{"aid": a_id, "eid": e_id, "val": v} for (a_id, e_id), v in block_marks.items()],
                )
                total_marks_imported += len(block_marks)

            await db.commit()
            print(f"Committed block {cname} (period_id={pid}): {total_students_enrolled} students, {total_marks_imported} marks so far")

        await db.commit()
        print(f"DONE! Enrolled {total_students_enrolled} real students and imported {total_marks_imported} real marks.")


if __name__ == "__main__":
    asyncio.run(main())
