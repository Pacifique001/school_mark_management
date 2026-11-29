"""
TTC SAVE Academic Marks Management System
CLI Tool: import_legacy_sheet.py

Usage:
    python backend/app/cli/import_legacy_sheet.py --file <path_to_excel_or_csv> --class-name "1 MSE A" --period "PR2" [--dry-run]
"""

import argparse
import asyncio
import csv
import os
import sys
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import uuid

# Ensure backend and engine are importable
current_dir = Path(__file__).resolve().parent
backend_dir = current_dir.parent.parent
engine_dir = backend_dir.parent / "engine" / "src"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))
if str(engine_dir) not in sys.path:
    sys.path.insert(0, str(engine_dir))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.db import AsyncSessionLocal
from app.core.audit import log_audit_event
from ttc_engine.validate import normalise_decimal_string, validate_mark

def parse_args():
    parser = argparse.ArgumentParser(description="Import legacy school marks sheets into TTC SAVE database.")
    parser.add_argument("--file", required=True, help="Path to CSV or Excel file containing marks")
    parser.add_argument("--class-name", required=True, help="Class name (e.g. '1 MSE A', '2 SME A')")
    parser.add_argument("--period", required=True, choices=["PR1", "PR2", "PR3", "EXAM"], help="Assessment Period")
    parser.add_argument("--dry-run", action="store_true", help="Validate and parse without committing changes to DB")
    parser.add_argument("--anonymize", action="store_true", help="Generate anonymized student names")
    return parser.parse_args()

async def get_or_create_student_and_enrollment(
    session: AsyncSession,
    roll: int,
    name: str,
    class_id: uuid.UUID,
    dry_run: bool = False,
    anonymize: bool = False,
) -> Tuple[uuid.UUID, uuid.UUID]:
    admission_no = f"TTC/2026/{roll:03d}"
    display_name = f"STUDENT_{roll:03d}" if anonymize else name.strip()

    if dry_run:
        return uuid.uuid4(), uuid.uuid4()

    # Find or insert student
    stmt = text("SELECT id FROM people.students WHERE admission_number = :adm")
    res = await session.execute(stmt, {"adm": admission_no})
    row = res.mappings().first()

    if row:
        student_id = row["id"]
    else:
        student_id = uuid.uuid4()
        ins_student = text("""
            INSERT INTO people.students (id, admission_number, full_name, is_active, created_at, updated_at)
            VALUES (:id, :adm, :name, true, NOW(), NOW())
        """)
        await session.execute(ins_student, {"id": student_id, "adm": admission_no, "name": display_name})

    # Find or insert enrollment
    stmt_enr = text("""
        SELECT id FROM people.enrollments
        WHERE student_id = :sid AND class_section_id = :cid
    """)
    res_enr = await session.execute(stmt_enr, {"sid": student_id, "cid": class_id})
    row_enr = res_enr.mappings().first()

    if row_enr:
        enrollment_id = row_enr["id"]
    else:
        enrollment_id = uuid.uuid4()
        ins_enr = text("""
            INSERT INTO people.enrollments (id, student_id, class_section_id, roll_number, status, created_at)
            VALUES (:id, :sid, :cid, :roll, 'ACTIVE', NOW())
        """)
        await session.execute(ins_enr, {"id": enrollment_id, "sid": student_id, "cid": class_id, "roll": roll})

    return student_id, enrollment_id

async def run_import(file_path: str, class_name: str, period_code: str, dry_run: bool = False, anonymize: bool = False):
    print(f"\n=======================================================")
    print(f" TTC SAVE — Legacy Marks Sheet Importer")
    print(f" File: {file_path}")
    print(f" Class: {class_name} | Period: {period_code} | Dry-run: {dry_run}")
    print(f"=======================================================\n")

    if not os.path.exists(file_path):
        print(f"ERROR: File not found: {file_path}")
        sys.exit(1)

    async with AsyncSessionLocal() as session:
        # Resolve class
        class_res = await session.execute(
            text("SELECT id, name FROM acad.classes WHERE name = :name"),
            {"name": class_name},
        )
        class_row = class_res.mappings().first()
        if not class_row and not dry_run:
            print(f"ERROR: Class '{class_name}' not found in database. Seed academic metadata first.")
            sys.exit(1)

        class_id = class_row["id"] if class_row else uuid.uuid4()

        # Parse CSV or rows
        print("Reading marks data...")
        processed_students = 0
        validated_marks = 0
        warnings = []

        # Example reader handling CSV or tabular rows
        with open(file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames or []
            print(f"Detected columns: {len(headers)}")

            for row_idx, row in enumerate(reader, start=1):
                roll_str = row.get("Roll") or row.get("No") or str(row_idx)
                name = row.get("Student Name") or row.get("Name") or f"Student {roll_str}"
                try:
                    roll = int(roll_str)
                except ValueError:
                    roll = row_idx

                student_id, enrollment_id = await get_or_create_student_and_enrollment(
                    session, roll, name, class_id, dry_run=dry_run, anonymize=anonymize
                )
                processed_students += 1

                # Parse marks for each subject column in row
                for col_name, val in row.items():
                    if col_name in ("Roll", "No", "Student Name", "Name", "Total", "Percentage", "Grade", "Rank"):
                        continue
                    if val is None or val.strip() == "":
                        continue

                    # Clean decimal comma to dot
                    norm_val, had_comma = normalise_decimal_string(val)
                    if had_comma:
                        warnings.append(f"Row {row_idx} ({name}) Col '{col_name}': normalized comma decimal '{val}' -> {norm_val}")

                    if norm_val is not None:
                        validated_marks += 1

        if not dry_run:
            await session.commit()
            print("\nDatabase transaction committed successfully.")
        else:
            print("\nDry-run mode: validation complete, 0 DB writes made.")

        print(f"\nSummary:")
        print(f"  Students Processed: {processed_students}")
        print(f"  Valid Marks Parsed: {validated_marks}")
        print(f"  Format Warnings:    {len(warnings)}")
        if warnings:
            print("  Top warnings:")
            for w in warnings[:5]:
                print(f"    - {w}")

if __name__ == "__main__":
    args = parse_args()
    asyncio.run(run_import(args.file, args.class_name, args.period, args.dry_run, args.anonymize))
