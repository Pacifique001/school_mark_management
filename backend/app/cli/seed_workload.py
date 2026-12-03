"""
TTC SAVE Academic Marks Management System
CLI Tool: seed_workload.py

Seeds all initial teachers, their user accounts, any additional class sections/subjects
from the official REB/TTC SAVE Teaching Workload (Charge Horaire) PDF, and their
class-subject assignments into PostgreSQL.

Usage:
    python -m app.cli.seed_workload
"""

import asyncio
import os
import re
import sys
import uuid
from typing import Dict, List, Tuple
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.core.db import AsyncSessionLocal
from app.core.security import hash_password


# Canonical subject catalog entries referenced in the Teaching Workload PDF
WORKLOAD_SUBJECTS: Dict[str, Tuple[str, str]] = {
    "CREP_MUSIC": ("Creative Arts & Music (CREP-Music)", "academic"),
    "CREP_FA": ("Creative Arts & Fine Arts (CREP-FA)", "academic"),
    "TMP_CREP": ("Teaching Methods & Practice - CREP", "teaching_practice"),
    "PET": ("Professional Ethics in Teaching (PET)", "academic"),
    "TPTL": ("Theory & Practice of Teaching & Learning (TPTL)", "academic"),
    "ELCS": ("English Language Communication Skills (ELCS)", "cocurricular"),
    "ICT": ("Information & Communication Technology (ICT)", "academic"),
    "ICT_REV": ("ICT Revision", "academic"),
    "TMP_SET_ICT": ("TMP - Science, Elementary Tech & ICT", "teaching_practice"),
    "MATH": ("Mathematics", "academic"),
    "MATH_REV": ("Mathematics Revision", "academic"),
    "BASIC_MATH": ("Basic Mathematics", "academic"),
    "TP": ("School Practice / Teaching Practice (TP)", "teaching_practice"),
    "TMP_SET": ("TMP - Science & Elementary Technology", "teaching_practice"),
    "CHEM": ("Chemistry", "academic"),
    "TMP_MATH": ("TMP - Mathematics", "teaching_practice"),
    "INT_SC_CHEM": ("Integrated Science - Chemistry", "academic"),
    "PHY": ("Physics", "academic"),
    "INT_SC": ("Integrated Science", "academic"),
    "INT_SC_PHY": ("Integrated Science - Physics", "academic"),
    "BIO": ("Biology", "academic"),
    "INT_SC_BIO": ("Integrated Science - Biology", "academic"),
    "HIST": ("History", "academic"),
    "TMP_SOS": ("TMP - Social Studies", "teaching_practice"),
    "SOS": ("Social Studies", "academic"),
    "GEO": ("Geography", "academic"),
    "SOS_REV": ("Social Studies Revision", "academic"),
    "ECON": ("Economics", "academic"),
    "ECON_REV": ("Economics Revision", "academic"),
    "GRS": ("General & Religious Studies (G&RS)", "academic"),
    "TMP_REL": ("TMP - Religious Education", "teaching_practice"),
    "ED_PSYCH": ("Educational & Human Development Psychology", "academic"),
    "ENT": ("Entrepreneurship", "academic"),
    "ENT_REV": ("Entrepreneurship Revision", "academic"),
    "SP": ("School Practicum (S.P)", "teaching_practice"),
    "LIBRARY": ("Library", "cocurricular"),
    "TMP_SOS_REL": ("TMP - Social Studies & Religious Ed", "teaching_practice"),
    "TMP_LANG": ("TMP - Languages", "teaching_practice"),
    "FOE": ("Foundations of Education (FOE)", "academic"),
    "TMP_FRE": ("TMP - French", "teaching_practice"),
    "FRE": ("French", "academic"),
    "TMP_KINY": ("TMP - Kinyarwanda", "teaching_practice"),
    "REL": ("Religious Education", "academic"),
    "TMP_SET_SST_CREP": ("TMP - SET, SST & CREP", "teaching_practice"),
    "TMP_PRE_PRIMARY_MATHS_ENG": ("TMP - Pre-Primary, Maths & English", "teaching_practice"),
    "SNIE": ("Special Needs & Inclusive Education (SNI&E)", "academic"),
    "ENG": ("English", "academic"),
    "TMP_ENG": ("TMP - English", "teaching_practice"),
    "TMP_PRE_PRIMARY": ("TMP - Pre-Primary", "teaching_practice"),
    "LANG_ECD": ("Language & Literacy Dev. in ECD", "academic"),
    "LIT_ENG": ("Literature in English", "academic"),
    "KISW": ("Kiswahili", "academic"),
    "KISW_REV": ("Kiswahili Revision", "academic"),
    "KINY": ("Kinyarwanda", "academic"),
    "PES": ("Physical Education & Sports (PES)", "cocurricular"),
    "TMP_PES": ("TMP - Physical Education & Sports", "teaching_practice"),
    "ITORERO": ("Itorero", "cocurricular"),
    "CPD": ("Continuous Professional Development (CPD)", "cocurricular"),
}


# Exact 50 numbered teachers from the REB/TTC SAVE Teaching Workload PDF
# Format: (no, full_name, qualification, [(subject_code, [(level, comb, stream), ...]), ...])
Y1_SME_ABCD = [(1, "SME", "A"), (1, "SME", "B"), (1, "SME", "C"), (1, "SME", "D")]
Y1_SSLE_ABCD = [(1, "SSLE", "A"), (1, "SSLE", "B"), (1, "SSLE", "C"), (1, "SSLE", "D")]
Y1_ECLPE_AB = [(1, "ECLPE", "A"), (1, "ECLPE", "B")]
Y1_ALL = Y1_SME_ABCD + Y1_SSLE_ABCD + Y1_ECLPE_AB

Y2_SME_AB = [(2, "SME", "A"), (2, "SME", "B")]
Y2_SSE_AB = [(2, "SSE", "A"), (2, "SSE", "B")]
Y2_LE_AB = [(2, "LE", "A"), (2, "LE", "B")]
Y2_ECLPE = [(2, "ECLPE", "A")]
Y2_ALL = Y2_SME_AB + Y2_SSE_AB + Y2_LE_AB + Y2_ECLPE

Y3_SME_ABC = [(3, "SME", "A"), (3, "SME", "B"), (3, "SME", "C")]
Y3_SSE_AB = [(3, "SSE", "A"), (3, "SSE", "B")]
Y3_LE_AB = [(3, "LE", "A"), (3, "LE", "B")]
Y3_ECLPE = [(3, "ECLPE", "")]
Y3_ALL = Y3_SME_ABC + Y3_SSE_AB + Y3_LE_AB + Y3_ECLPE


WORKLOAD_TEACHERS: List[Tuple[int, str, str, List[Tuple[str, List[Tuple[int, str, str]]]]]] = [
    (1, "UWEMEYIMANA Evariste", "AO in English and Kinyarwanda with Education", [
        ("CREP_MUSIC", Y2_LE_AB + Y3_LE_AB + Y2_ECLPE + Y3_ECLPE + Y2_SME_AB + Y3_SME_ABC + Y2_SSE_AB + Y3_SSE_AB),
    ]),
    (2, "NIKUZE Florence", "AO in Special Needs Education", [
        ("TMP_CREP", [(3, "LE", "A"), (2, "SSE", "A"), (3, "SSE", "A")]),
        ("CREP_FA", Y2_LE_AB + Y3_LE_AB + Y2_ECLPE + Y3_ECLPE + Y2_SME_AB + Y3_SME_ABC + Y2_SSE_AB + Y3_SSE_AB),
    ]),
    (3, "KWIZERA Erneste", "AO in Early Childhood Education", [
        ("PET", Y1_SME_ABCD),
        ("TPTL", Y1_SME_ABCD),
        ("ELCS", Y2_SME_AB + Y3_SME_ABC + Y2_LE_AB + Y3_LE_AB),
    ]),
    (4, "MUKANYANDWI Rose", "AO in Information and Communication Technology+PGDE", [
        ("ICT", Y2_SSE_AB + Y3_SSE_AB + Y2_ECLPE + Y3_ECLPE + Y2_LE_AB + Y3_LE_AB),
        ("ICT_REV", Y1_SSLE_ABCD + [(1, "ECLPE", "A")]),
        ("TMP_SET_ICT", [(2, "SME", "A"), (3, "SME", "A"), (2, "SME", "B")]),
    ]),
    (5, "KWIZERA Dhalia", "AO of Science in Computer Science", [
        ("ICT", Y1_ECLPE_AB + Y2_SME_AB + Y3_SME_ABC + Y1_SME_ABCD + Y1_SSLE_ABCD),
        ("ICT_REV", Y1_SME_ABCD + [(1, "ECLPE", "B")]),
    ]),
    (6, "NSENGUMUREMYI Innocent", "AO of Education in Mathematics", [
        ("MATH", Y3_SME_ABC + Y3_ECLPE + [(1, "SME", "C"), (1, "SME", "D")] + Y2_SME_AB),
        ("MATH_REV", Y3_SME_ABC),
    ]),
    (7, "NIYITEGEKA Seth", "AO of Education in Mathematics&Biology", [
        ("MATH", Y2_SSE_AB + Y2_LE_AB + Y3_SSE_AB),
        ("BASIC_MATH", [(1, "SSLE", "C"), (1, "SSLE", "D")]),
        ("TP", [(2, "SME", "A")]),
    ]),
    (8, "IRADUKUNDA Alice", "AO of Education Science in Chemistry and Mathematics", [
        ("MATH", [(1, "SME", "A"), (1, "SME", "B")] + Y2_ECLPE + Y3_LE_AB),
        ("BASIC_MATH", [(1, "SSLE", "A"), (1, "SSLE", "B")] + Y1_ECLPE_AB),
        ("TMP_SET", Y1_ECLPE_AB),
    ]),
    (9, "MUDENGE Celestin", "AO in Chemistry with Education", [
        ("CHEM", Y2_SME_AB + [(1, "SME", "A")] + Y3_SME_ABC),
        ("TMP_MATH", [(3, "SME", "A")]),
    ]),
    (10, "MUSHARU Phineas", "", [
        ("INT_SC_CHEM", Y2_ECLPE + Y3_ECLPE),
        ("CHEM", [(1, "SME", "B"), (1, "SME", "C"), (1, "SME", "D")]),
    ]),
    (11, "MANIRAGUHA Potien", "AO in Physics with Education", [
        ("PHY", Y3_SME_ABC + Y2_SME_AB),
        ("INT_SC", Y3_LE_AB),
        ("INT_SC_PHY", Y2_ECLPE + Y3_ECLPE),
    ]),
    (12, "NISHIMWE Agathe & CHAREWA Joel", "AO in Chemistry with Education", [
        ("BIO", [(1, "SME", "C"), (1, "SME", "D"), (1, "SME", "A")]),
        ("INT_SC_BIO", Y2_ECLPE + Y3_ECLPE),
        ("TP", [(2, "SME", "A")]),
        ("INT_SC", Y3_SSE_AB + Y2_SSE_AB),
    ]),
    (13, "NDIKUMANA Tite", "AO of Education Science in Biology&Chemistry", [
        ("BIO", Y3_SME_ABC + [(1, "SME", "B")] + Y2_SME_AB),
    ]),
    (14, "NSABUMUKIZA Florence & Chinwa", "AO Social Studies with Education", [
        ("HIST", Y3_SSE_AB + Y2_SSE_AB + [(1, "SSLE", "D")]),
        ("TP", [(2, "SSE", "A")]),
        ("TMP_SOS", [(3, "SSE", "A")]),
    ]),
    (15, "HATEGEKIMANA Theodore & Chikomo", "AO Social Studies with Education", [
        ("ELCS", Y2_ECLPE + Y3_ECLPE + Y2_SSE_AB + Y3_SSE_AB),
        ("TP", [(2, "SSE", "B")]),
        ("SOS", Y3_LE_AB),
        ("TMP_SOS", [(3, "SSE", "B")]),
        ("GEO", Y3_SSE_AB),
        ("HIST", [(1, "SSLE", "B")]),
        ("SOS_REV", Y3_ECLPE),
    ]),
    (16, "KAREMERA Jean Claude", "A1 Education in History&Geography", [
        ("SOS", Y2_SME_AB + Y3_SME_ABC + Y2_LE_AB),
        ("GEO", Y2_SSE_AB),
        ("HIST", [(1, "SSLE", "A")]),
        ("TP", [(2, "SSE", "A")]),
    ]),
    (17, "MANIKUZWE Sophie", "AO of Education in Economics", [
        ("ECON", Y2_SSE_AB + Y3_SSE_AB),
        ("ECON_REV", Y3_SSE_AB),
        ("TP", [(2, "SSE", "A")]),
    ]),
    (18, "NAYITURIKI M. Claire", "AO of Catechesis+PGDE", [
        ("GRS", Y2_SSE_AB + Y3_SSE_AB + Y1_SME_ABCD + Y1_ECLPE_AB),
        ("TMP_REL", [(3, "SSE", "A")]),
        ("ED_PSYCH", Y1_SME_ABCD),
    ]),
    (19, "RUTAYISIRE Emmanuel", "AO Entrepreneurship with Education", [
        ("ENT", Y3_SME_ABC + Y2_ECLPE + Y3_ECLPE + Y3_LE_AB),
        ("ENT_REV", Y1_ECLPE_AB),
        ("SP", Y1_ECLPE_AB),
    ]),
    (20, "NIRAGIRE Vestine", "AO of Education in Entrepreneurship", [
        ("ENT", Y3_SSE_AB + Y1_ALL),
        ("TP", [(2, "SME", "B")]),
        ("ENT_REV", Y1_SSLE_ABCD),
    ]),
    (21, "NYIRANDIKUBWAYO Berthilde", "A1 in Education, Entrepreneurship", [
        ("ENT", Y2_SSE_AB + Y2_LE_AB + Y2_SME_AB),
        ("ENT_REV", Y1_SME_ABCD),
    ]),
    (22, "MBARUSHIMANA J. Baptiste", "Librarian", [
        ("LIBRARY", Y1_SSLE_ABCD + Y1_SME_ABCD + Y1_ECLPE_AB),
    ]),
    (23, "SIBONIYO Innocent", "AO of Education in Social Studies", [
        ("SOS", Y2_ECLPE + Y3_ECLPE),
        ("TMP_SOS_REL", Y1_SSLE_ABCD),
        ("TMP_LANG", Y1_SSLE_ABCD),
        ("FOE", Y3_ECLPE),
        ("HIST", [(1, "SSLE", "C")]),
    ]),
    (24, "NYIRAMASENGESHO Fabiola & CHIKOMO", "AO of Education Geography", [
        ("GEO", Y1_SSLE_ABCD),
        ("TP", [(2, "LE", "B"), (2, "SME", "B")]),
        ("TMP_FRE", [(2, "LE", "B"), (3, "LE", "A")]),
    ]),
    (26, "KAYITESI Jeanne d'Arc", "AO Social Work+PGDE", [
        ("FRE", Y1_SME_ABCD),
        ("TMP_KINY", [(3, "LE", "A")] + Y3_ECLPE),
        ("TMP_REL", [(3, "SSE", "B")] + Y2_ECLPE + Y3_ECLPE),
        ("REL", Y1_SSLE_ABCD + Y2_LE_AB + Y2_ECLPE + Y2_SME_AB),
    ]),
    (27, "MINANI Jean D'amascene", "AO in History with Education", [
        ("FOE", Y2_ECLPE + Y2_SSE_AB),
        ("TMP_SET_SST_CREP", Y2_ECLPE),
        ("TMP_PRE_PRIMARY_MATHS_ENG", Y1_ECLPE_AB),
        ("TP", Y2_ECLPE),
    ]),
    (28, "NDORIMANA Vedaste", "AO of Education with Geography", [
        ("TMP_MATH", Y1_SME_ABCD),
        ("TMP_SET_ICT", Y3_ECLPE + [(3, "SME", "B"), (3, "SME", "C")]),
        ("TP", [(2, "SME", "A")]),
        ("TMP_SET", Y1_SME_ABCD),
        ("TPTL", Y1_SSLE_ABCD + Y1_ECLPE_AB),
    ]),
    (29, "DORISI Caritas", "AO of Arts in Psychopedagogy", [
        ("FOE", Y3_SME_ABC + [(2, "SME", "B")]),
        ("TP", [(2, "SSE", "B")]),
    ]),
    (30, "NIYORUMURI Jean Sauveur", "AO Special Need with Education", [
        ("SNIE", Y2_LE_AB + Y2_SSE_AB + Y2_ECLPE + Y3_ECLPE + Y2_SME_AB + Y3_SME_ABC + Y3_LE_AB + Y3_SSE_AB),
    ]),
    (31, "BIGIRIMANA Juvenal & Lovemore", "Licence en Psychologie et science de l'Education", [
        ("TP", [(2, "LE", "B"), (2, "SME", "B")]),
        ("FOE", [(2, "SME", "A")] + Y3_SSE_AB),
        ("SP", Y1_SME_ABCD),
        ("TMP_MATH", [(3, "SME", "C"), (3, "SME", "B")]),
    ]),
    (32, "BIZIYAREMYE Viateur", "AO Foundation of Education", [
        ("FOE", Y2_LE_AB + Y3_LE_AB),
        ("TMP_CREP", [(3, "LE", "B"), (2, "SSE", "B"), (3, "SSE", "B")]),
    ]),
    (33, "KABANZA Jean Damascene", "AO in English with Education", [
        ("ENG", Y3_SSE_AB + Y3_SME_ABC + Y2_SSE_AB),
        ("TMP_ENG", [(3, "LE", "A")]),
    ]),
    (34, "CHITEKWE Emmah", "", [
        ("SP", Y1_SSLE_ABCD),
    ]),
    (35, "NSENGIYUMVA Daniel", "AO in Special Needs Education & English", [
        ("CREP_FA", Y1_SSLE_ABCD + Y1_ECLPE_AB),
        ("TMP_PRE_PRIMARY", Y1_ECLPE_AB),
        ("LANG_ECD", Y1_ECLPE_AB),
        ("TMP_LANG", Y1_ECLPE_AB),
        ("TMP_CREP", Y1_ECLPE_AB),
    ]),
    (36, "KUBWIMANA Jean Jonathan", "AO of Education in English", [
        ("ENG", Y3_LE_AB + Y2_ECLPE + Y2_LE_AB),
        ("TMP_ENG", [(3, "LE", "B")]),
    ]),
    (37, "HABINGABWA Baudouin", "AO Literature with Education", [
        ("LIT_ENG", [(1, "SSLE", "C"), (1, "SSLE", "D")]),
        ("ENG", Y1_ECLPE_AB + Y3_ECLPE),
    ]),
    (38, "HARERIMANA Athanasie & NCUBE Petronillah", "AO of Education (ART)", [
        ("ENG", Y1_SME_ABCD),
        ("TP", [(2, "LE", "A"), (2, "SSE", "B")]),
        ("ED_PSYCH", Y1_ECLPE_AB + Y1_SSLE_ABCD),
    ]),
    (39, "NZAMURAMBAHO Venant", "AO of Arts in Modern Languages +PGDE", [
        ("KISW", Y2_SME_AB + Y2_SSE_AB + Y2_ECLPE + Y3_ECLPE + Y3_SME_ABC + Y1_ECLPE_AB + Y3_SSE_AB),
        ("ENG", Y2_SME_AB),
    ]),
    (40, "NTIRENGANYA Jean Baptiste", "AO in English & Kiswahili with Education", [
        ("KISW", Y2_LE_AB + Y1_SSLE_ABCD + Y3_LE_AB + Y1_SME_ABCD),
        ("KISW_REV", Y3_LE_AB),
    ]),
    (41, "MUYOMBANO Bertin", "AO in English Linguistics and Literature+PGDE", [
        ("KINY", Y2_SSE_AB + Y2_SME_AB),
        ("LIT_ENG", [(1, "SSLE", "A"), (1, "SSLE", "B")]),
    ]),
    (42, "BUNANI Janvier", "AO Kinyarwanda with Education", [
        ("KINY", Y3_LE_AB + Y2_LE_AB + Y3_ECLPE + Y3_SME_ABC),
        ("TMP_KINY", [(3, "LE", "B")]),
    ]),
    (43, "NYIRANSENGIMANA Athanasie", "AO of Education Kinyarwanda", [
        ("KINY", Y3_SSE_AB + Y1_ECLPE_AB + Y1_SSLE_ABCD + Y2_ECLPE),
    ]),
    (44, "MBARUBUKEYE Jean de la Croix", "AO of Education in French", [
        ("TMP_FRE", [(2, "LE", "A"), (3, "LE", "B")]),
        ("TP", [(2, "LE", "A"), (2, "LE", "B")]),
        ("FRE", Y3_LE_AB + [(1, "SSLE", "A")] + Y2_LE_AB),
    ]),
    (45, "TUAKASHIKILA Edouard", "AO in Sociologie +PGDE", [
        ("FRE", Y1_ECLPE_AB + Y2_ECLPE + Y3_ECLPE + [(1, "SSLE", "B"), (1, "SSLE", "C"), (1, "SSLE", "D")] + Y3_SSE_AB),
    ]),
    (46, "UMUTONI Olive", "AO of Education in Educational Planning and Management", [
        ("TP", Y2_ECLPE),
        ("PET", Y1_SSLE_ABCD + Y1_ECLPE_AB),
        ("FRE", Y2_SSE_AB + Y3_SME_ABC + Y2_SME_AB),
    ]),
    (47, "TUYISHIME Vital", "AO of Science in Physical Education&Sport", [
        ("PES", Y1_ALL + Y2_ALL + Y3_ALL),
        ("TMP_PES", [(3, "SSE", "A"), (3, "SME", "C"), (3, "SME", "B"), (3, "SME", "A"), (3, "SSE", "B")]),
    ]),
    (48, "FMS", "", [
        ("REL", Y3_ECLPE + Y3_LE_AB + Y3_SME_ABC),
    ]),
    (49, "DONALD Shoko", "", [
        ("ELCS", Y1_ALL),
    ]),
    (50, "NCUBE Petronillah", "", [
        ("ELCS", Y2_ALL),
        ("PHY", Y1_SME_ABCD),
    ]),
    (51, "INGABIRE Sandrine", "", [
        ("INT_SC", Y2_LE_AB),
    ]),
]


def _make_username(full_name: str, no: int) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", full_name.lower()).strip("_")
    return slug[:30] or f"teacher_{no}"


async def seed_workload():
    print("Seeding TTC SAVE initial teachers, subjects, classes, and workload assignments...")
    async with AsyncSessionLocal() as session:
        # Resolve active academic year
        ay_res = await session.execute(
            text("SELECT id FROM acad.academic_years WHERE status = 'ACTIVE' ORDER BY id DESC LIMIT 1")
        )
        year_id = ay_res.scalar()
        if not year_id:
            ay_res = await session.execute(text("SELECT id FROM acad.academic_years ORDER BY id DESC LIMIT 1"))
            year_id = ay_res.scalar()
        if not year_id:
            raise RuntimeError("No academic year found. Run `python -m app.cli.seed_dev` first.")

        # Resolve combinations
        comb_rows = (await session.execute(text("SELECT id, code FROM acad.combinations"))).mappings().all()
        comb_ids: Dict[str, int] = {r["code"]: r["id"] for r in comb_rows}

        # Resolve TEACHER role
        teacher_role_id = (
            await session.execute(text("SELECT id FROM iam.roles WHERE code = 'TEACHER'"))
        ).scalar()

        # Ensure all workload subjects exist
        subject_ids: Dict[str, int] = {}
        existing_subjs = (await session.execute(text("SELECT id, code FROM acad.subjects"))).mappings().all()
        for r in existing_subjs:
            subject_ids[r["code"]] = r["id"]

        for code, (name, cat) in WORKLOAD_SUBJECTS.items():
            if code not in subject_ids:
                res = await session.execute(
                    text("""
                        INSERT INTO acad.subjects (code, name, category, is_active)
                        VALUES (:code, :name, :cat, TRUE)
                        ON CONFLICT (code) DO UPDATE SET name = COALESCE(acad.subjects.name, EXCLUDED.name)
                        RETURNING id
                    """),
                    {"code": code, "name": name, "cat": cat},
                )
                subject_ids[code] = res.scalar()

        # Helper to resolve/create a class section
        class_cache: Dict[Tuple[int, str, str], int] = {}
        existing_classes = (
            await session.execute(
                text("""
                    SELECT c.id, c.level_id, cb.code AS comb_code, c.stream
                    FROM acad.classes c
                    JOIN acad.combinations cb ON cb.id = c.combination_id
                    WHERE c.academic_year_id = :yid
                """),
                {"yid": year_id},
            )
        ).mappings().all()
        for r in existing_classes:
            class_cache[(r["level_id"], r["comb_code"], r["stream"])] = r["id"]

        async def get_or_create_class(level_id: int, comb_code: str, stream: str) -> int:
            key = (level_id, comb_code, stream)
            if key in class_cache:
                return class_cache[key]
            # Handle legacy ECDLPE <-> ECLPE mapping if needed
            cid = comb_ids.get(comb_code)
            if not cid and comb_code == "ECLPE":
                cid = comb_ids.get("ECDLPE")
            if not cid:
                res = await session.execute(
                    text("""
                        INSERT INTO acad.combinations (code, name, is_active)
                        VALUES (:code, :code, TRUE)
                        ON CONFLICT (code) DO UPDATE SET code = EXCLUDED.code
                        RETURNING id
                    """),
                    {"code": comb_code},
                )
                cid = res.scalar()
                comb_ids[comb_code] = cid

            display = f"{level_id} {comb_code} {stream}".strip()
            res = await session.execute(
                text("""
                    INSERT INTO acad.classes (academic_year_id, level_id, combination_id, stream, display_name)
                    VALUES (:yid, :lid, :cid, :stream, :dname)
                    ON CONFLICT (academic_year_id, level_id, combination_id, stream)
                    DO UPDATE SET display_name = EXCLUDED.display_name
                    RETURNING id
                """),
                {"yid": year_id, "lid": level_id, "cid": cid, "stream": stream, "dname": display},
            )
            class_id = res.scalar()
            class_cache[key] = class_id
            return class_id

        pw_hash = hash_password("Teacher@2026!")
        teachers_created = 0
        assignments_created = 0

        for no, full_name, _qual, load in WORKLOAD_TEACHERS:
            staff_no = f"TTC-WL-{no:03d}"
            username = _make_username(full_name, no)
            email = f"{username}@ttcsave.rw"

            # Check existing teacher by username or staff_no
            t_res = await session.execute(
                text("""
                    SELECT t.id, t.user_id
                    FROM people.teachers t
                    JOIN iam.users u ON u.id = t.user_id
                    WHERE u.username = :u OR t.staff_no = :sn
                """),
                {"u": username, "sn": staff_no},
            )
            t_row = t_res.mappings().first()

            if t_row:
                teacher_id = t_row["id"]
            else:
                u_res = await session.execute(
                    text("SELECT id FROM iam.users WHERE username = :u"),
                    {"u": username},
                )
                user_id = u_res.scalar()
                if not user_id:
                    user_id = uuid.uuid4()
                    await session.execute(
                        text("""
                            INSERT INTO iam.users (id, username, email, full_name, password_hash, is_active, must_change_password)
                            VALUES (:id, :u, :e, :fn, :pw, TRUE, TRUE)
                        """),
                        {"id": user_id, "u": username, "e": email, "fn": full_name, "pw": pw_hash},
                    )
                if teacher_role_id:
                    await session.execute(
                        text("INSERT INTO iam.user_roles (user_id, role_id) VALUES (:uid, :rid) ON CONFLICT DO NOTHING"),
                        {"uid": user_id, "rid": teacher_role_id},
                    )

                teacher_id = uuid.uuid4()
                await session.execute(
                    text("INSERT INTO people.teachers (id, user_id, staff_no, is_active) VALUES (:id, :uid, :sn, TRUE)"),
                    {"id": teacher_id, "uid": user_id, "sn": staff_no},
                )
                teachers_created += 1

            # Assign courses
            for subj_code, class_list in load:
                subj_id = subject_ids[subj_code]
                for lvl, comb_code, stream in class_list:
                    class_id = await get_or_create_class(lvl, comb_code, stream)
                    ins = await session.execute(
                        text("""
                            INSERT INTO people.teacher_assignments (id, teacher_id, class_id, subject_id)
                            VALUES (gen_random_uuid(), :tid, :cid, :sid)
                            ON CONFLICT (class_id, subject_id, teacher_id) DO NOTHING
                            RETURNING id
                        """),
                        {"tid": teacher_id, "cid": class_id, "sid": subj_id},
                    )
                    if ins.first():
                        assignments_created += 1

        await session.commit()
        print(f"Done! Teachers created: {teachers_created}, Course assignments created: {assignments_created}")


if __name__ == "__main__":
    asyncio.run(seed_workload())
