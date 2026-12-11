from typing import Dict, List, Optional, Tuple
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError, ConflictError
from app.core.audit import log_audit_event
from .schemas import StudentCreateRequest, StudentUpdateRequest


class StudentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_student(self, req: StudentCreateRequest, author_id: Optional[str] = None) -> Dict:
        adm = req.admission_no.strip()
        chk_stmt = text("SELECT id FROM people.students WHERE admission_no = :adm")
        res = await self.db.execute(chk_stmt, {"adm": adm})
        if res.first():
            raise ConflictError(f"Student with admission number '{adm}' already exists")

        student_id = uuid.uuid4()
        parts = req.full_name.strip().split(None, 1)
        surname = parts[0] if parts else req.full_name.strip()
        given_names = parts[1] if len(parts) > 1 else ""

        await self.db.execute(
            text("""
                INSERT INTO people.students (
                    id, admission_no, full_name, surname, given_names, gender,
                    date_of_birth, phone, status, created_at, updated_at
                ) VALUES (
                    :id, :adm, :full_name, :surname, :given, :gender,
                    :dob, :phone, CAST(:status AS people.student_status), NOW(), NOW()
                )
            """),
            {
                "id": student_id,
                "adm": adm,
                "full_name": req.full_name.strip(),
                "surname": surname,
                "given": given_names,
                "gender": req.gender,
                "dob": req.date_of_birth,
                "phone": req.phone.strip() if req.phone else None,
                "status": req.status or "ACTIVE",
            },
        )

        if req.guardian_name and req.guardian_name.strip():
            await self.db.execute(
                text("""
                    INSERT INTO people.guardians (id, student_id, full_name, relationship, phone, address)
                    VALUES (gen_random_uuid(), :sid, :gname, :rel, :gphone, :gaddr)
                """),
                {
                    "sid": student_id,
                    "gname": req.guardian_name.strip(),
                    "rel": req.guardian_relationship or "Parent",
                    "gphone": req.guardian_phone.strip() if req.guardian_phone else None,
                    "gaddr": req.guardian_address.strip() if req.guardian_address else None,
                },
            )

        if req.class_id:
            await self.db.execute(
                text("""
                    INSERT INTO people.enrollments (id, student_id, class_id, status, joined_on)
                    VALUES (gen_random_uuid(), :sid, :cid, 'ACTIVE', CURRENT_DATE)
                    ON CONFLICT (student_id, class_id) DO NOTHING
                """),
                {"sid": student_id, "cid": req.class_id},
            )

        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="STUDENT_CREATED",
                resource_type="people.students",
                resource_id=str(student_id),
                payload_after={"admission_no": adm, "full_name": req.full_name.strip()},
            )

        await self.db.commit()
        return await self.get_student(student_id)

    async def get_student(self, student_id: uuid.UUID) -> Dict:
        stmt = text("""
            SELECT s.id, s.admission_no, s.full_name, s.gender, s.date_of_birth,
                   s.phone, s.status::text AS status, s.created_at, s.updated_at,
                   e.class_id, c.display_name AS class_name, l.name AS level_name,
                   cb.code AS combination_code,
                   g.full_name AS guardian_name, g.phone AS guardian_phone
            FROM people.students s
            LEFT JOIN people.enrollments e ON e.student_id = s.id AND e.status = 'ACTIVE'
            LEFT JOIN acad.classes c ON c.id = e.class_id
            LEFT JOIN acad.levels l ON l.id = c.level_id
            LEFT JOIN acad.combinations cb ON cb.id = c.combination_id
            LEFT JOIN LATERAL (
                SELECT full_name, phone FROM people.guardians
                WHERE student_id = s.id LIMIT 1
            ) g ON TRUE
            WHERE s.id = :id
        """)
        res = await self.db.execute(stmt, {"id": student_id})
        row = res.mappings().first()
        if not row:
            raise NotFoundError(f"Student '{student_id}' not found")
        return dict(row)

    async def list_students(
        self,
        class_id: Optional[int] = None,
        search: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[List[Dict], int]:
        where_clauses = ["1=1"]
        params: Dict = {"limit": limit, "offset": offset}

        if class_id:
            where_clauses.append("e.class_id = :class_id")
            params["class_id"] = class_id
        if search:
            where_clauses.append("(s.full_name ILIKE :search OR s.admission_no ILIKE :search)")
            params["search"] = f"%{search}%"

        where_str = " AND ".join(where_clauses)
        query = f"""
            SELECT s.id, s.admission_no, s.full_name, s.gender, s.date_of_birth,
                   s.phone, s.status::text AS status, s.created_at, s.updated_at,
                   e.class_id, c.display_name AS class_name, l.name AS level_name,
                   cb.code AS combination_code,
                   g.full_name AS guardian_name, g.phone AS guardian_phone
            FROM people.students s
            LEFT JOIN people.enrollments e ON e.student_id = s.id AND e.status = 'ACTIVE'
            LEFT JOIN acad.classes c ON c.id = e.class_id
            LEFT JOIN acad.levels l ON l.id = c.level_id
            LEFT JOIN acad.combinations cb ON cb.id = c.combination_id
            LEFT JOIN LATERAL (
                SELECT full_name, phone FROM people.guardians
                WHERE student_id = s.id LIMIT 1
            ) g ON TRUE
            WHERE {where_str}
            ORDER BY s.full_name ASC
            LIMIT :limit OFFSET :offset
        """
        count_query = f"""
            SELECT COUNT(DISTINCT s.id)
            FROM people.students s
            LEFT JOIN people.enrollments e ON e.student_id = s.id AND e.status = 'ACTIVE'
            WHERE {where_str}
        """

        res = await self.db.execute(text(query), params)
        rows = [dict(r) for r in res.mappings().all()]
        cnt_res = await self.db.execute(
            text(count_query), {k: v for k, v in params.items() if k not in ("limit", "offset")}
        )
        total = cnt_res.scalar() or 0
        return rows, total

    async def update_student(
        self, student_id: uuid.UUID, req: StudentUpdateRequest, author_id: Optional[str] = None
    ) -> Dict:
        current = await self.get_student(student_id)

        if req.admission_no and req.admission_no.strip() != current["admission_no"]:
            chk = await self.db.execute(
                text("SELECT id FROM people.students WHERE admission_no = :adm AND id != :id"),
                {"adm": req.admission_no.strip(), "id": student_id},
            )
            if chk.first():
                raise ConflictError(f"Admission number '{req.admission_no.strip()}' already in use")

        updates = []
        params: Dict = {"id": student_id}
        if req.admission_no is not None:
            updates.append("admission_no = :adm")
            params["adm"] = req.admission_no.strip()
        if req.full_name is not None:
            updates.append("full_name = :fn")
            params["fn"] = req.full_name.strip()
        if req.gender is not None:
            updates.append("gender = :gen")
            params["gen"] = req.gender
        if req.date_of_birth is not None:
            updates.append("date_of_birth = :dob")
            params["dob"] = req.date_of_birth
        if req.phone is not None:
            updates.append("phone = :ph")
            params["ph"] = req.phone.strip() or None
        if req.status is not None:
            updates.append("status = CAST(:st AS people.student_status)")
            params["st"] = req.status

        if updates:
            updates.append("updated_at = NOW()")
            await self.db.execute(
                text(f"UPDATE people.students SET {', '.join(updates)} WHERE id = :id"),
                params,
            )

        if req.class_id is not None and req.class_id != current.get("class_id"):
            await self.db.execute(
                text("UPDATE people.enrollments SET status = 'PROMOTED', left_on = CURRENT_DATE WHERE student_id = :sid AND status = 'ACTIVE'"),
                {"sid": student_id},
            )
            await self.db.execute(
                text("""
                    INSERT INTO people.enrollments (id, student_id, class_id, status, joined_on)
                    VALUES (gen_random_uuid(), :sid, :cid, 'ACTIVE', CURRENT_DATE)
                    ON CONFLICT (student_id, class_id) DO UPDATE SET status = 'ACTIVE', left_on = NULL
                """),
                {"sid": student_id, "cid": req.class_id},
            )

        if req.guardian_name is not None:
            existing_g = (
                await self.db.execute(
                    text("SELECT id FROM people.guardians WHERE student_id = :sid LIMIT 1"),
                    {"sid": student_id},
                )
            ).scalar()
            if existing_g:
                await self.db.execute(
                    text("""
                        UPDATE people.guardians
                        SET full_name = :gn, relationship = COALESCE(:rel, relationship),
                            phone = COALESCE(:gp, phone), address = COALESCE(:ga, address)
                        WHERE id = :gid
                    """),
                    {
                        "gid": existing_g,
                        "gn": req.guardian_name.strip(),
                        "rel": req.guardian_relationship,
                        "gp": req.guardian_phone,
                        "ga": req.guardian_address,
                    },
                )
            elif req.guardian_name.strip():
                await self.db.execute(
                    text("""
                        INSERT INTO people.guardians (id, student_id, full_name, relationship, phone, address)
                        VALUES (gen_random_uuid(), :sid, :gn, :rel, :gp, :ga)
                    """),
                    {
                        "sid": student_id,
                        "gn": req.guardian_name.strip(),
                        "rel": req.guardian_relationship or "Parent",
                        "gp": req.guardian_phone,
                        "ga": req.guardian_address,
                    },
                )

        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="STUDENT_UPDATED",
                resource_type="people.students",
                resource_id=str(student_id),
                payload_after=req.model_dump(exclude_none=True, mode="json"),
            )

        await self.db.commit()
        return await self.get_student(student_id)

    async def delete_student(self, student_id: uuid.UUID, author_id: Optional[str] = None) -> None:
        current = await self.get_student(student_id)
        await self.db.execute(text("DELETE FROM people.guardians WHERE student_id = :sid"), {"sid": student_id})
        await self.db.execute(text("DELETE FROM people.enrollments WHERE student_id = :sid"), {"sid": student_id})
        await self.db.execute(text("DELETE FROM people.students WHERE id = :sid"), {"sid": student_id})

        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="STUDENT_DELETED",
                resource_type="people.students",
                resource_id=str(student_id),
                payload_before={"admission_no": current["admission_no"], "full_name": current["full_name"]},
            )
        await self.db.commit()

    async def get_student_profile(self, student_id: uuid.UUID) -> Dict:
        base = await self.get_student(student_id)

        # Guardians
        g_rows = (
            await self.db.execute(
                text("SELECT full_name, relationship, phone, address FROM people.guardians WHERE student_id = :sid"),
                {"sid": student_id},
            )
        ).mappings().all()

        # Enrollment history
        e_rows = (
            await self.db.execute(
                text("""
                    SELECT e.id AS enrollment_id, e.class_id, c.display_name AS class_name,
                           l.name AS level_name, cb.code AS combination_code,
                           ay.label AS academic_year, e.status::text AS status, e.joined_on
                    FROM people.enrollments e
                    JOIN acad.classes c ON c.id = e.class_id
                    JOIN acad.levels l ON l.id = c.level_id
                    JOIN acad.combinations cb ON cb.id = c.combination_id
                    JOIN acad.academic_years ay ON ay.id = c.academic_year_id
                    WHERE e.student_id = :sid
                    ORDER BY e.joined_on DESC
                """),
                {"sid": student_id},
            )
        ).mappings().all()

        # Recent marks / class performance
        m_rows = (
            await self.db.execute(
                text("""
                    SELECT s.code AS subject_code, s.name AS subject_name,
                           a.title AS assessment_title,
                           CAST(m.score AS FLOAT) AS score,
                           CAST(a.max_mark AS FLOAT) AS max_mark,
                           CASE WHEN m.score IS NOT NULL AND a.max_mark > 0
                                THEN ROUND((m.score / a.max_mark) * 100, 1)::float
                                ELSE NULL END AS percentage
                    FROM assess.marks m
                    JOIN people.enrollments e ON e.id = m.enrollment_id
                    JOIN assess.assessments a ON a.id = m.assessment_id
                    JOIN acad.subjects s ON s.id = a.subject_id
                    WHERE e.student_id = :sid
                    ORDER BY m.updated_at DESC
                    LIMIT 25
                """),
                {"sid": student_id},
            )
        ).mappings().all()

        # Latest period/term rank if any
        r_row = (
            await self.db.execute(
                text("""
                    SELECT CAST(spr.percentage AS FLOAT) AS pct, spr.rank, rr.class_size
                    FROM result.student_period_results spr
                    JOIN result.result_runs rr ON rr.id = spr.run_id
                    JOIN people.enrollments e ON e.id = spr.enrollment_id
                    WHERE e.student_id = :sid
                    ORDER BY rr.computed_at DESC
                    LIMIT 1
                """),
                {"sid": student_id},
            )
        ).mappings().first()

        marks_list = [dict(r) for r in m_rows]
        avg_pct = None
        if r_row and r_row["pct"] is not None:
            avg_pct = r_row["pct"]
        else:
            scored = [m["percentage"] for m in marks_list if m["percentage"] is not None]
            if scored:
                avg_pct = round(sum(scored) / len(scored), 1)

        base["guardians"] = [dict(r) for r in g_rows]
        base["enrollments"] = [dict(r) for r in e_rows]
        base["recent_marks"] = marks_list
        base["average_percentage"] = avg_pct
        base["latest_rank"] = r_row["rank"] if r_row else None
        base["class_size"] = r_row["class_size"] if r_row else None
        return base

    async def transfer_student_class(
        self, student_id: uuid.UUID, target_class_id: int, author_id: Optional[str] = None
    ) -> Dict:
        """Moves an existing student to target_class_id (or enrolls if not yet enrolled) without re-registration."""
        s_row = (
            await self.db.execute(
                text("SELECT id, full_name FROM people.students WHERE id = :sid"),
                {"sid": student_id},
            )
        ).mappings().first()
        if not s_row:
            raise NotFoundError(f"Student '{student_id}' not found")

        c_row = (
            await self.db.execute(
                text("SELECT id, display_name FROM acad.classes WHERE id = :cid"),
                {"cid": target_class_id},
            )
        ).mappings().first()
        if not c_row:
            raise NotFoundError(f"Class '{target_class_id}' not found")

        # Check if already actively enrolled in target class
        existing_target = (
            await self.db.execute(
                text("""
                    SELECT id, status FROM people.enrollments
                    WHERE student_id = :sid AND class_id = :cid
                    LIMIT 1
                """),
                {"sid": student_id, "cid": target_class_id},
            )
        ).mappings().first()

        # Find current active enrollment
        cur_active = (
            await self.db.execute(
                text("""
                    SELECT id, class_id FROM people.enrollments
                    WHERE student_id = :sid AND status = 'ACTIVE'
                    ORDER BY joined_on DESC NULLS LAST
                    LIMIT 1
                """),
                {"sid": student_id},
            )
        ).mappings().first()

        if existing_target:
            await self.db.execute(
                text("UPDATE people.enrollments SET status = 'ACTIVE' WHERE id = :eid"),
                {"eid": existing_target["id"]},
            )
            if cur_active and cur_active["id"] != existing_target["id"]:
                await self.db.execute(
                    text("UPDATE people.enrollments SET status = 'TRANSFERRED' WHERE id = :eid"),
                    {"eid": cur_active["id"]},
                )
        elif cur_active:
            await self.db.execute(
                text("UPDATE people.enrollments SET class_id = :cid WHERE id = :eid"),
                {"cid": target_class_id, "eid": cur_active["id"]},
            )
        else:
            await self.db.execute(
                text("""
                    INSERT INTO people.enrollments (id, student_id, class_id, status)
                    VALUES (gen_random_uuid(), :sid, :cid, 'ACTIVE')
                """),
                {"sid": student_id, "cid": target_class_id},
            )

        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="STUDENT_CLASS_TRANSFERRED",
                resource_type="people.enrollments",
                resource_id=str(student_id),
                payload_after={"target_class_id": target_class_id, "class_name": c_row["display_name"]},
            )
        await self.db.commit()
        return {
            "student_id": str(student_id),
            "student_name": s_row["full_name"],
            "class_id": target_class_id,
            "class_name": c_row["display_name"],
            "message": f"{s_row['full_name']} is now enrolled in {c_row['display_name']}.",
        }

    async def remove_all_from_class(self, class_id: int, author_id: Optional[str] = None) -> Dict:
        c_row = (
            await self.db.execute(
                text("SELECT id, display_name FROM acad.classes WHERE id = :cid"),
                {"cid": class_id},
            )
        ).mappings().first()
        if not c_row:
            raise NotFoundError(f"Class '{class_id}' not found")

        res = await self.db.execute(
            text("""
                UPDATE people.enrollments
                SET status = 'WITHDRAWN', left_on = CURRENT_DATE
                WHERE class_id = :cid AND status = 'ACTIVE'
                RETURNING student_id
            """),
            {"cid": class_id},
        )
        removed_ids = [str(r["student_id"]) for r in res.mappings().all()]
        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="CLASS_ALL_STUDENTS_REMOVED",
                resource_type="people.enrollments",
                resource_id=str(class_id),
                payload_after={"class_name": c_row["display_name"], "removed_count": len(removed_ids)},
            )
        await self.db.commit()
        return {
            "class_id": class_id,
            "class_name": c_row["display_name"],
            "removed_count": len(removed_ids),
            "message": f"Removed {len(removed_ids)} student(s) from {c_row['display_name']}.",
        }

    async def list_withdrawn_for_class(self, class_id: int) -> List[Dict]:
        rows = (
            await self.db.execute(
                text("""
                    SELECT s.id::text AS id, s.admission_no, s.full_name
                    FROM people.enrollments e
                    JOIN people.students s ON s.id = e.student_id
                    WHERE e.class_id = :cid AND e.status = 'WITHDRAWN'
                    ORDER BY s.full_name ASC
                """),
                {"cid": class_id},
            )
        ).mappings().all()
        return [dict(r) for r in rows]

    async def bulk_enroll_in_class(
        self,
        class_id: int,
        student_ids: Optional[List[uuid.UUID]] = None,
        re_enroll_withdrawn: bool = False,
        author_id: Optional[str] = None,
    ) -> Dict:
        c_row = (
            await self.db.execute(
                text("SELECT id, display_name FROM acad.classes WHERE id = :cid"),
                {"cid": class_id},
            )
        ).mappings().first()
        if not c_row:
            raise NotFoundError(f"Class '{class_id}' not found")

        count = 0
        if re_enroll_withdrawn:
            res = await self.db.execute(
                text("""
                    UPDATE people.enrollments
                    SET status = 'ACTIVE', left_on = NULL
                    WHERE class_id = :cid AND status = 'WITHDRAWN'
                    RETURNING student_id
                """),
                {"cid": class_id},
            )
            count = len(res.fetchall())
        elif student_ids:
            for sid in student_ids:
                await self.transfer_student_class(sid, class_id, author_id=None)
                count += 1

        if author_id:
            await log_audit_event(
                self.db,
                user_id=uuid.UUID(author_id) if isinstance(author_id, str) else author_id,
                action="CLASS_BULK_ENROLLED",
                resource_type="people.enrollments",
                resource_id=str(class_id),
                payload_after={"class_name": c_row["display_name"], "enrolled_count": count},
            )
        await self.db.commit()
        return {
            "class_id": class_id,
            "class_name": c_row["display_name"],
            "enrolled_count": count,
            "message": f"Enrolled {count} student(s) into {c_row['display_name']}.",
        }
