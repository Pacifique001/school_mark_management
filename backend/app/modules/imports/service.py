import csv
import io
from html.parser import HTMLParser
from datetime import date, datetime
from typing import Dict, List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.audit import log_audit_event
from .schemas import RosterImportRequest, RosterImportReport

class ImportService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def import_roster(self, req: RosterImportRequest, author_id: Optional[str] = None) -> RosterImportReport:
        report = RosterImportReport(
            total_processed=len(req.rows),
            created_students=0,
            existing_students=0,
            enrolled_students=0,
            skipped_duplicates=0,
            errors=[],
        )

        for idx, row in enumerate(req.rows, start=1):
            adm = row.admission_number.strip()
            if not adm:
                report.errors.append(f"Row {idx}: Admission number is required")
                continue

            # Lookup student by admission number
            s_stmt = text("SELECT id FROM people.students WHERE admission_number = :adm")
            s_res = await self.db.execute(s_stmt, {"adm": adm})
            s_row = s_res.mappings().first()

            if s_row:
                student_id = s_row["id"]
                report.existing_students += 1
            else:
                student_id = uuid.uuid4()
                ins_s = text("""
                    INSERT INTO people.students (
                        id, admission_number, first_name, last_name, gender,
                        guardian_phone, is_active, created_at, updated_at
                    ) VALUES (
                        :id, :adm, :fname, :lname, :gender,
                        :phone, TRUE, NOW(), NOW()
                    )
                """)
                await self.db.execute(
                    ins_s,
                    {
                        "id": student_id,
                        "adm": adm,
                        "fname": row.first_name.strip(),
                        "lname": row.last_name.strip(),
                        "gender": row.gender,
                        "phone": row.guardian_phone.strip() if row.guardian_phone else None,
                    },
                )
                report.created_students += 1

            # Check enrollment
            e_chk = text("""
                SELECT id FROM acad.enrollments
                WHERE student_id = :sid AND academic_year_id = :yid
            """)
            e_res = await self.db.execute(e_chk, {"sid": student_id, "yid": req.academic_year_id})
            e_row = e_res.mappings().first()

            if e_row:
                report.skipped_duplicates += 1
            else:
                ins_e = text("""
                    INSERT INTO acad.enrollments (
                        id, student_id, class_section_id, academic_year_id,
                        roll_number, status, enrolled_at, created_at, updated_at
                    ) VALUES (
                        :id, :sid, :cid, :yid,
                        :roll, 'ACTIVE', CURRENT_DATE, NOW(), NOW()
                    )
                """)
                await self.db.execute(
                    ins_e,
                    {
                        "id": uuid.uuid4(),
                        "sid": student_id,
                        "cid": req.class_section_id,
                        "yid": req.academic_year_id,
                        "roll": row.roll_number,
                    },
                )
                report.enrolled_students += 1

        if author_id:
            await log_audit_event(
                self.db,
                user_id=author_id,
                action="ROSTER_IMPORTED",
                entity_type="acad.enrollments",
                entity_id=req.class_section_id,
                details={
                    "total": report.total_processed,
                    "created": report.created_students,
                    "enrolled": report.enrolled_students,
                },
            )

        await self.db.commit()
        return report

    @staticmethod
    def build_excel_template() -> bytes:
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Student_Roster"
        headers = [
            "AdmissionNo",
            "FullName",
            "Gender",
            "DateOfBirth",
            "Phone",
            "GuardianName",
            "GuardianPhone",
        ]
        ws.append(headers)
        ws.append([
            "TTC/2026/001",
            "UWASE Alice",
            "F",
            "2008-04-12",
            "+250788000001",
            "MUKAMANA Jeanne",
            "+250788111111",
        ])
        ws.append([
            "TTC/2026/002",
            "MUGISHA Jean de Dieu",
            "M",
            "2008-07-21",
            "+250788000002",
            "HABIMANA Paul",
            "+250788222222",
        ])
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    async def import_students_file(
        self,
        filename: str,
        content: bytes,
        class_id: Optional[int] = None,
        author_id: Optional[str] = None,
    ) -> Dict:
        rows_data: List[Dict[str, str]] = []
        lower_name = (filename or "").lower()

        if lower_name.endswith(".xlsx") or lower_name.endswith(".xlsm"):
            import openpyxl
            wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
            ws = wb.active
            raw_rows = list(ws.iter_rows(values_only=True))
            if not raw_rows:
                return {"total_processed": 0, "created_students": 0, "existing_students": 0, "enrolled_students": 0, "errors": ["Empty Excel workbook"]}
            headers = [str(h or "").strip().lower().replace(" ", "").replace("_", "") for h in raw_rows[0]]
            for r in raw_rows[1:]:
                if not any(r):
                    continue
                row_dict = {headers[i]: str(r[i]).strip() if r[i] is not None else "" for i in range(min(len(headers), len(r)))}
                rows_data.append(row_dict)
        elif b"<table" in content.lower() or b"<tr" in content.lower():
            class _TableParser(HTMLParser):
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

            parser = _TableParser()
            parser.feed(content.decode("utf-8-sig", errors="replace"))
            if parser.rows:
                header_idx = 0
                for i, r in enumerate(parser.rows):
                    norm = [c.strip().lower().replace(" ", "").replace("_", "") for c in r]
                    if any(k in norm for k in ("studentcode", "admissionno", "admissionnumber", "names", "fullname")):
                        header_idx = i
                        break
                headers = [h.strip().lower().replace(" ", "").replace("_", "") for h in parser.rows[header_idx]]
                for r in parser.rows[header_idx + 1:]:
                    row_dict = {headers[i]: r[i].strip() for i in range(min(len(headers), len(r)))}
                    if any(row_dict.values()):
                        rows_data.append(row_dict)
        else:
            text_data = content.decode("utf-8-sig", errors="replace")
            reader = csv.DictReader(io.StringIO(text_data))
            for r in reader:
                row_dict = {(k or "").strip().lower().replace(" ", "").replace("_", ""): (v or "").strip() for k, v in r.items()}
                if any(row_dict.values()):
                    rows_data.append(row_dict)

        created = 0
        existing = 0
        enrolled = 0
        seen_keys = set()
        errors: List[str] = []

        for idx, r in enumerate(rows_data, start=2):
            adm = (
                r.get("admissionno")
                or r.get("admissionnumber")
                or r.get("registrationnumber")
                or r.get("regno")
                or r.get("studentcode")
                or ""
            ).strip()
            full_name = (
                r.get("fullname")
                or r.get("studentname")
                or r.get("names")
                or r.get("name")
                or ""
            ).strip()
            if not full_name:
                fn = r.get("firstname") or r.get("givennames") or ""
                ln = r.get("lastname") or r.get("surname") or ""
                full_name = f"{ln} {fn}".strip()
            gender = (r.get("gender") or r.get("sex") or "").upper()[:1]
            dob_str = r.get("dateofbirth") or r.get("dob") or ""
            phone = r.get("phone") or ""
            g_name = r.get("guardianname") or r.get("parentname") or ""
            g_phone = r.get("guardianphone") or r.get("parentphone") or ""

            if not adm:
                errors.append(f"Row {idx}: AdmissionNo / Student Code is required")
                continue
            if not full_name:
                errors.append(f"Row {idx} ({adm}): FullName is required")
                continue
            if gender and gender not in ("M", "F"):
                gender = ""

            dedup_key = (adm.lower(), full_name.lower())
            if adm.lower() in seen_keys or full_name.lower() in seen_keys or dedup_key in seen_keys:
                continue
            seen_keys.add(adm.lower())
            seen_keys.add(full_name.lower())
            seen_keys.add(dedup_key)

            dob_val: Optional[date] = None
            if dob_str:
                for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S"):
                    try:
                        dob_val = datetime.strptime(dob_str[:10], fmt[:8] if fmt.endswith("%H:%M:%S") else fmt).date()
                        break
                    except ValueError:
                        continue

            s_res = await self.db.execute(
                text("SELECT id FROM people.students WHERE admission_no = :adm OR LOWER(full_name) = LOWER(:fn) LIMIT 1"),
                {"adm": adm, "fn": full_name},
            )
            s_id = s_res.scalar()
            if s_id:
                existing += 1
            else:
                s_id = uuid.uuid4()
                parts = full_name.split(None, 1)
                surname = parts[0] if parts else full_name
                given = parts[1] if len(parts) > 1 else ""
                await self.db.execute(
                    text("""
                        INSERT INTO people.students (
                            id, admission_no, full_name, surname, given_names,
                            gender, date_of_birth, phone, status, created_at, updated_at
                        ) VALUES (
                            :id, :adm, :fn, :sur, :giv,
                            :gen, :dob, :ph, 'ACTIVE', NOW(), NOW()
                        )
                    """),
                    {
                        "id": s_id,
                        "adm": adm,
                        "fn": full_name,
                        "sur": surname,
                        "giv": given,
                        "gen": gender or None,
                        "dob": dob_val,
                        "ph": phone or None,
                    },
                )
                created += 1

                if g_name:
                    await self.db.execute(
                        text("""
                            INSERT INTO people.guardians (id, student_id, full_name, relationship, phone)
                            VALUES (gen_random_uuid(), :sid, :gn, 'Parent', :gp)
                        """),
                        {"sid": s_id, "gn": g_name, "gp": g_phone or None},
                    )

            if class_id:
                enr_res = await self.db.execute(
                    text("SELECT id, status FROM people.enrollments WHERE student_id = :sid AND class_id = :cid"),
                    {"sid": s_id, "cid": class_id},
                )
                enr_row = enr_res.mappings().first()
                if not enr_row:
                    await self.db.execute(
                        text("UPDATE people.enrollments SET status = 'PROMOTED', left_on = CURRENT_DATE WHERE student_id = :sid AND status = 'ACTIVE'"),
                        {"sid": s_id},
                    )
                    await self.db.execute(
                        text("""
                            INSERT INTO people.enrollments (id, student_id, class_id, status, joined_on)
                            VALUES (gen_random_uuid(), :sid, :cid, 'ACTIVE', CURRENT_DATE)
                        """),
                        {"sid": s_id, "cid": class_id},
                    )
                    enrolled += 1
                elif enr_row["status"] != "ACTIVE":
                    await self.db.execute(
                        text("UPDATE people.enrollments SET status = 'PROMOTED', left_on = CURRENT_DATE WHERE student_id = :sid AND status = 'ACTIVE'"),
                        {"sid": s_id},
                    )
                    await self.db.execute(
                        text("UPDATE people.enrollments SET status = 'ACTIVE', left_on = NULL WHERE id = :eid"),
                        {"eid": enr_row["id"]},
                    )
                    enrolled += 1

        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="ROSTER_EXCEL_IMPORTED",
                resource_type="people.students",
                payload_after={"filename": filename, "created": created, "existing": existing, "enrolled": enrolled},
            )

        await self.db.commit()
        return {
            "total_processed": len(rows_data),
            "created_students": created,
            "existing_students": existing,
            "enrolled_students": enrolled,
            "created": created,
            "enrolled": enrolled,
            "errors": errors,
        }
