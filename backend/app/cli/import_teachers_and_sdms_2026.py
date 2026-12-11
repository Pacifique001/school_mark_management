"""
Import TTC Save 2026/2027 SDMS Student Lists (14 classes) and Staff Information (45 teachers + assignments).
Deduplicates students by admission_no (Student Code) and LOWER(full_name), and replaces active class rosters cleanly.
"""

import asyncio
import os
import re
import uuid
import zipfile
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from typing import Dict, List, Optional, Tuple

import asyncpg
from argon2 import PasswordHasher

DB_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://neondb_owner:npg_zdkBow4S2qXL@ep-spring-math-bdmeezre-pooler.c-8.us-east-2.aws.neon.tech/neondb?sslmode=require",
)

UPLOAD_DIR = r"C:\Users\PACIFIQUE\.gemini\antigravity\brain\6773f22a-873d-41a1-8421-6da6610459d9\.user_uploaded"
STAFF_XLSX = os.path.join(UPLOAD_DIR, "media_1796987350069_365aa96f.xlsx")

XLS_CLASS_FILES: List[Tuple[str, str]] = [
    ("2 LE A", "media_1796987350076_84d21b86.xls"),
    ("2 LE B", "media_1796987350079_eab5671e.xls"),
    ("2 SME A", "media_1796987350079_fc6458c9.xls"),
    ("2 SME B", "media_1796987350076_7ef1c047.xls"),
    ("2 SSE A", "media_1796987350077_75a6e03c.xls"),
    ("2 SSE B", "media_1796987350074_d9eb8388.xls"),
    ("3 ECLPE", "media_1796987350076_fddf4996.xls"),
    ("3 LE A", "media_1796987350074_126b6175.xls"),
    ("3 LE (LE 3)", "media_1796987350074_7eda637e.xls"),
    ("3 SME A", "media_1796987350071_92c4fb4b.xls"),
    ("3 SME B", "media_1796987350072_a9e1871a.xls"),
    ("3 SME C", "media_1796987350069_e233d541.xls"),
    ("3 SSE A", "media_1796987350069_ad77174d.xls"),
    ("3 SSE B", "media_1796987350069_44dfd801.xls"),
]

CLASS_ALIAS_MAP: Dict[str, List[str]] = {
    "Y1 ECDLPE A": ["1 ECDLPE A"],
    "Y1 ECDLPE B": ["1 ECDLPE B"],
    "Y1 ECDLPE A & B": ["1 ECDLPE A", "1 ECDLPE B"],
    "Y1 ECLPE A": ["1 ECLPE A"],
    "Y1 ECLPE B": ["1 ECLPE B"],
    "Y1 MSE A": ["1 MSE A"],
    "Y1 MSEA": ["1 MSE A"],
    "Y1 MSE B": ["1 MSE B"],
    "Y1MSE B": ["1 MSE B"],
    "Y1 MSE C": ["1 SME C"],
    "Y1 MSE D": ["1 SME D"],
    "Y1 SSLE": ["1 SSLE A", "1 SSLE B", "1 SSLE C", "1 SSLE D"],
    "Y1 SSLE A": ["1 SSLE A"],
    "Y1 SSLE B": ["1 SSLE B"],
    "Y1SSLE B": ["1 SSLE B"],
    "Y1 SSLE C": ["1 SSLE C"],
    "Y1 SSLE D": ["1 SSLE D"],
    "Y2 ECDLPE B": ["2 ECDLPE B"],
    "Y2 ECLPE A": ["2 ECLPE A"],
    "Y2 ECLPE B": ["2 ECLPE B"],
    "Y2 LE A": ["2 LE A"],
    "Y2 LEA": ["2 LE A"],
    "Y2 LE B": ["2 LE B"],
    "Y2 LE A, Y2 ECLPE A": ["2 LE A", "2 ECLPE A"],
    "Y2 MSE B": ["2 SME B"],
    "Y2 SME": ["2 SME A", "2 SME B"],
    "Y2 SME A": ["2 SME A"],
    "Y2 SME B": ["2 SME B"],
    "Y2 SSE A": ["2 SSE A"],
    "Y2 SSE B": ["2 SSE B"],
    "Y3 ECDLPE": ["3 ECLPE"],
    "Y3 ECLPE": ["3 ECLPE"],
    "Y3 LE A": ["3 LE A"],
    "Y3 LE B": ["3 LE (LE 3)"],
    "Y3 MSE A": ["3 SME A"],
    "Y3 MSE B": ["3 SME B"],
    "Y3 MSE C": ["3 SME C"],
    "Y3 SME A": ["3 SME A"],
    "Y3 SME B": ["3 SME B"],
    "Y3 SME C": ["3 SME C"],
    "Y3 SRSE A": ["3 SSE A"],
    "Y3 SRSE B": ["3 SSE B"],
    "Y3 SSE A": ["3 SSE A"],
    "Y3 SSE B": ["3 SSE B"],
}

SUBJECT_ALIAS_MAP: Dict[str, str] = {
    "-co-cur elcs": "ELCS",
    "english language communication skills (elcs)": "ELCS",
    "-professional ethics for teachers": "PET",
    "professional ethics for teachers (pet)": "PET",
    "-theories and practice of teaching and learning (tptl)": "TPTL",
    "theories and practice of teaching and learning (tptl)": "TPTL",
    "basic mathematics": "BASIC_MATH",
    "biology": "BIO",
    "chemistry": "CHEM",
    "crative arts": "CREATIVE_ARTS",
    "creative arts and perfomance tmp": "CREATIVE_ARTS_TMP",
    "creative arts and performance tmp": "CREATIVE_ARTS_TMP",
    "creative arts and performance tmp (crep tmp)": "CREATIVE_ARTS_TMP",
    "economics": "ECON",
    "english": "ENG",
    "education and human developmental psychology": "ED_PSYCH",
    "educational and human developmental psychology": "ED_PSYCH",
    "eng. literature tmp": "TMP_ENG",
    "english tmp": "TMP_ENG",
    "tmp_eng": "TMP_ENG",
    "enterpreneurship": "ENT",
    "entrepreneurship": "ENT",
    "foe": "FOE",
    "foundation of education": "FOE",
    "foundation of education (foe)": "FOE",
    "foundations of education (foe)": "FOE",
    "french": "FR",
    "french tmp": "TMP_FRE",
    "tmp french": "TMP_FRE",
    "tmp-french": "TMP_FRE",
    "fine arts": "CREP_FINE_ARTS",
    "music": "CREP_MUSIC",
    "general and religious education": "GRS",
    "geography": "GEO",
    "history": "HIST",
    "ict": "ICT",
    "int. sciences": "INT_SC",
    "int.science": "INT_SC",
    "intergrated science": "INT_SC",
    "kinyarwanda": "KINY",
    "kiswahili": "KISW",
    "language and literacy development in ecd": "LANG_ECD",
    "literature": "LIT_ENG",
    "math": "MATH",
    "mathematics": "MATH",
    "mathematcs tmp": "TMP_MATH",
    "mathematics tmp": "TMP_MATH",
    "mathemtics tmp": "TMP_MATH",
    "physics": "PHY",
    "physical education": "P_E",
    "physical education and sport tmp": "TMP_PES",
    "pre-primary teaching methods (tmp)": "TMP_PRE_PRIMARY",
    "religious education": "REL",
    "set tmp": "TMP_SET",
    "tmp set": "TMP_SET",
    "tmp-set": "TMP_SET",
    "school practice": "SP",
    "teaching practice": "SP",
    "teaching practice (tp)": "SP",
    "teaching practices": "SP",
    "teaching practices (tp)": "SP",
    "teaching practicum": "SP",
    "teaching practicum (tp)": "SP",
    "social studies": "SOS",
    "spcial needs and inclusive education (snie)": "SNIE",
    "special needs education (sne)": "SNIE",
    "special needs and inclusive education (snie)": "SNIE",
    "tmp": "TMP",
    "tmp kinyarwanda": "TMP_KINY",
    "tmp-kinyarwanda": "TMP_KINY",
    "tmp social studies": "TMP_SOS_REL",
    "tmp-social studies": "TMP_SOS_REL",
    "tmp-social studies and religious education": "TMP_SOS_REL",
    "tmp religious": "TMP_SOS_REL",
    "tmp-religious education": "TMP_SOS_REL",
    "tmp-ssre": "TMP_SOS_REL",
    "teaching methods and practice (tmp)": "TMP",
}


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows: List[List[str]] = []
        self._cur_row: Optional[List[str]] = None
        self._cur_cell: Optional[List[str]] = None

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t == "tr":
            self._cur_row = []
        elif t in ("td", "th") and self._cur_row is not None:
            self._cur_cell = []

    def handle_data(self, data):
        if self._cur_cell is not None:
            self._cur_cell.append(data)

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("td", "th") and self._cur_cell is not None and self._cur_row is not None:
            self._cur_row.append("".join(self._cur_cell).strip())
            self._cur_cell = None
        elif t == "tr" and self._cur_row is not None:
            if any(self._cur_row):
                self.rows.append(self._cur_row)
            self._cur_row = None


def parse_sdms_xls(path: str) -> List[Tuple[str, str]]:
    with open(path, "rb") as f:
        raw = f.read().decode("utf-8-sig", errors="replace")
    parser = TableParser()
    parser.feed(raw)
    header_idx = -1
    for i, r in enumerate(parser.rows):
        norm = [c.strip().lower().replace(" ", "").replace("_", "") for c in r]
        if "studentcode" in norm and "names" in norm:
            header_idx = i
            break
    if header_idx < 0:
        return []
    headers = [c.strip().lower().replace(" ", "").replace("_", "") for c in parser.rows[header_idx]]
    code_idx = headers.index("studentcode")
    name_idx = headers.index("names")

    seen_codes = set()
    seen_names = set()
    out: List[Tuple[str, str]] = []
    for r in parser.rows[header_idx + 1:]:
        if len(r) <= max(code_idx, name_idx):
            continue
        code = r[code_idx].strip()
        name = re.sub(r"\s+", " ", r[name_idx].strip())
        if not code or not name:
            continue
        if code.lower() in seen_codes or name.lower() in seen_names:
            continue
        seen_codes.add(code.lower())
        seen_names.add(name.lower())
        out.append((code, name))
    return out


def parse_staff_xlsx(path: str) -> List[Dict]:
    z = zipfile.ZipFile(path)
    ss = ET.fromstring(z.read("xl/sharedStrings.xml"))
    strings = ["".join(t.text or "" for t in si.iter() if t.tag.endswith("}t")) for si in ss]
    sh = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

    def col_idx(ref: str) -> int:
        col = "".join(c for c in ref if c.isalpha())
        idx = 0
        for ch in col:
            idx = idx * 26 + (ord(ch.upper()) - ord("A") + 1)
        return idx - 1

    teachers: List[Dict] = []
    cur_t: Optional[Dict] = None
    cur_subj: Optional[str] = None
    for r in sh.iter(f"{ns}row"):
        vals: Dict[int, str] = {}
        for c in r:
            ci = col_idx(c.attrib.get("r", "A1"))
            v_el = c.find(f"{ns}v")
            if v_el is not None and v_el.text is not None:
                vals[ci] = strings[int(v_el.text)] if c.attrib.get("t") == "s" else v_el.text
        no = vals.get(0, "").strip()
        name = re.sub(r"\s+", " ", vals.get(1, "").strip())
        email = vals.get(2, "").strip()
        subj = re.sub(r"\s+", " ", vals.get(3, "").strip())
        cls = re.sub(r"\s+", " ", vals.get(4, "").strip())
        if no == "No":
            continue
        if not (no or name or email or subj or cls):
            continue
        if name:
            cur_t = {"name": name, "email": email, "items": []}
            teachers.append(cur_t)
            cur_subj = None
        if subj:
            cur_subj = subj
        if cls and cur_t is not None and cur_subj is not None:
            cur_t["items"].append((cur_subj, cls))
    return teachers


async def main():
    conn = await asyncpg.connect(DB_URL)
    ph = PasswordHasher()
    default_pw_hash = ph.hash("ChangeMe@2026")

    # Load classes map
    cls_rows = await conn.fetch("SELECT id, display_name FROM acad.classes")
    class_by_name = {r["display_name"].strip(): r["id"] for r in cls_rows}

    # 1. Import 14 SDMS student lists
    print("=== Importing 14 SDMS Student Lists ===")
    total_created = 0
    total_existing = 0
    total_enrolled = 0
    for class_name, fname in XLS_CLASS_FILES:
        class_id = class_by_name.get(class_name)
        if not class_id:
            print(f"  [SKIP] Class '{class_name}' not found in acad.classes")
            continue
        students = parse_sdms_xls(os.path.join(UPLOAD_DIR, fname))
        if not students:
            print(f"  [WARN] No students parsed from {fname}")
            continue

        target_student_ids = []
        created_c = 0
        existing_c = 0
        enrolled_c = 0

        for code, full_name in students:
            s_row = await conn.fetchrow(
                "SELECT id FROM people.students WHERE admission_no = $1 OR LOWER(full_name) = LOWER($2) LIMIT 1",
                code,
                full_name,
            )
            if s_row:
                sid = s_row["id"]
                # Update admission_no to official SDMS code if needed
                await conn.execute(
                    "UPDATE people.students SET admission_no = $1, full_name = $2, updated_at = NOW() WHERE id = $3",
                    code,
                    full_name,
                    sid,
                )
                existing_c += 1
            else:
                sid = uuid.uuid4()
                parts = full_name.split(None, 1)
                surname = parts[0] if parts else full_name
                given = parts[1] if len(parts) > 1 else ""
                await conn.execute(
                    """
                    INSERT INTO people.students (id, admission_no, full_name, surname, given_names, status, created_at, updated_at)
                    VALUES ($1, $2, $3, $4, $5, 'ACTIVE', NOW(), NOW())
                    """,
                    sid,
                    code,
                    full_name,
                    surname,
                    given,
                )
                created_c += 1
            target_student_ids.append(sid)

        # Withdraw existing active enrollments in this class that are NOT in the new list
        await conn.execute(
            """
            UPDATE people.enrollments
            SET status = 'WITHDRAWN', left_on = CURRENT_DATE
            WHERE class_id = $1 AND status = 'ACTIVE' AND NOT (student_id = ANY($2::uuid[]))
            """,
            class_id,
            target_student_ids,
        )

        # Enroll / reactivate each student in this class
        for sid in target_student_ids:
            enr = await conn.fetchrow(
                "SELECT id, status FROM people.enrollments WHERE student_id = $1 AND class_id = $2",
                sid,
                class_id,
            )
            if not enr:
                await conn.execute(
                    "UPDATE people.enrollments SET status = 'PROMOTED', left_on = CURRENT_DATE WHERE student_id = $1 AND status = 'ACTIVE'",
                    sid,
                )
                await conn.execute(
                    "INSERT INTO people.enrollments (id, student_id, class_id, status, joined_on) VALUES (gen_random_uuid(), $1, $2, 'ACTIVE', CURRENT_DATE)",
                    sid,
                    class_id,
                )
                enrolled_c += 1
            elif enr["status"] != "ACTIVE":
                await conn.execute(
                    "UPDATE people.enrollments SET status = 'PROMOTED', left_on = CURRENT_DATE WHERE student_id = $1 AND status = 'ACTIVE'",
                    sid,
                )
                await conn.execute(
                    "UPDATE people.enrollments SET status = 'ACTIVE', left_on = NULL WHERE id = $1",
                    enr["id"],
                )
                enrolled_c += 1

        total_created += created_c
        total_existing += existing_c
        total_enrolled += enrolled_c
        print(f"  {class_name}: {len(students)} unique students -> {created_c} new, {existing_c} existing, {enrolled_c} enrolled/activated")

    print(f"Student import totals: {total_created} created, {total_existing} matched existing, {total_enrolled} enrolled/activated\n")

    # 2. Import 45 teachers & assignments
    print("=== Importing Teachers & Assignments ===")
    subj_rows = await conn.fetch("SELECT id, code FROM acad.subjects")
    subj_by_code = {r["code"].strip().upper(): r["id"] for r in subj_rows}

    teacher_role_id = await conn.fetchval("SELECT id FROM iam.roles WHERE code = 'TEACHER'")
    teachers = parse_staff_xlsx(STAFF_XLSX)

    t_created = 0
    t_updated = 0
    a_inserted = 0
    a_skipped = 0
    unmapped_classes = set()
    unmapped_subjects = set()

    for t in teachers:
        full_name = t["name"]
        email = t["email"].strip()
        if not email:
            slug = re.sub(r"[^a-z0-9]+", ".", full_name.lower()).strip(".")
            email = f"{slug}@ttcsave.rw"

        # Find existing user by email or full_name
        u_row = await conn.fetchrow(
            "SELECT id, username FROM iam.users WHERE LOWER(email) = LOWER($1) OR LOWER(full_name) = LOWER($2) LIMIT 1",
            email,
            full_name,
        )
        if u_row:
            uid = u_row["id"]
            await conn.execute(
                "UPDATE iam.users SET full_name = $1, email = $2, updated_at = NOW() WHERE id = $3",
                full_name,
                email,
                uid,
            )
            t_updated += 1
        else:
            uid = uuid.uuid4()
            base_username = re.sub(r"[^a-z0-9]+", "_", full_name.lower()).strip("_")
            username = base_username
            suffix = 1
            while await conn.fetchval("SELECT 1 FROM iam.users WHERE username = $1", username):
                suffix += 1
                username = f"{base_username}_{suffix}"
            await conn.execute(
                """
                INSERT INTO iam.users (id, username, full_name, email, password_hash, is_active, must_change_password, created_at, updated_at)
                VALUES ($1, $2, $3, $4, $5, TRUE, TRUE, NOW(), NOW())
                """,
                uid,
                username,
                full_name,
                email,
                default_pw_hash,
            )
            t_created += 1

        # Ensure TEACHER role
        await conn.execute(
            "INSERT INTO iam.user_roles (user_id, role_id) VALUES ($1, $2) ON CONFLICT DO NOTHING",
            uid,
            teacher_role_id,
        )

        # Ensure people.teachers record
        tid = await conn.fetchval("SELECT id FROM people.teachers WHERE user_id = $1", uid)
        if not tid:
            tid = uuid.uuid4()
            await conn.execute(
                "INSERT INTO people.teachers (id, user_id, is_active) VALUES ($1, $2, TRUE)",
                tid,
                uid,
            )

        # Process assignments
        for subj_raw, cls_raw in t["items"]:
            subj_code = SUBJECT_ALIAS_MAP.get(subj_raw.lower().strip())
            if not subj_code:
                unmapped_subjects.add(subj_raw)
                continue
            sid = subj_by_code.get(subj_code.upper())
            if not sid:
                # Create missing subject cleanly
                sid = await conn.fetchval(
                    "INSERT INTO acad.subjects (code, name, category, is_active) VALUES ($1, $2, 'academic', TRUE) RETURNING id",
                    subj_code.upper(),
                    subj_raw.lstrip("- ").strip(),
                )
                subj_by_code[subj_code.upper()] = sid

            target_class_names = CLASS_ALIAS_MAP.get(cls_raw.strip())
            if not target_class_names:
                unmapped_classes.add(cls_raw)
                continue

            for cname in target_class_names:
                cid = class_by_name.get(cname)
                if not cid:
                    unmapped_classes.add(cname)
                    continue
                exists = await conn.fetchval(
                    "SELECT 1 FROM people.teacher_assignments WHERE teacher_id = $1 AND class_id = $2 AND subject_id = $3",
                    tid,
                    cid,
                    sid,
                )
                if exists:
                    a_skipped += 1
                else:
                    await conn.execute(
                        "INSERT INTO people.teacher_assignments (id, teacher_id, class_id, subject_id) VALUES (gen_random_uuid(), $1, $2, $3)",
                        tid,
                        cid,
                        sid,
                    )
                    a_inserted += 1

    print(f"Teachers: {t_created} created, {t_updated} updated")
    print(f"Assignments: {a_inserted} inserted, {a_skipped} already existed")
    if unmapped_subjects:
        print("Unmapped subjects:", sorted(unmapped_subjects))
    if unmapped_classes:
        print("Unmapped classes:", sorted(unmapped_classes))

    await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
