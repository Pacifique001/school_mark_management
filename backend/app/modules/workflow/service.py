from typing import Dict, List, Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.errors import NotFoundError, ConflictError, ForbiddenError
from app.core.audit import log_audit_event
from .schemas import WorkflowActionRequest, WorkflowReopenRequest

VALID_TRANSITIONS = {
    "NOT_ENTERED": ["DRAFT"],
    "DRAFT": ["SUBMITTED"],
    "SUBMITTED": ["UNDER_REVIEW", "RETURNED", "VERIFIED"],
    "UNDER_REVIEW": ["RETURNED", "VERIFIED"],
    "RETURNED": ["DRAFT"],
    "VERIFIED": ["APPROVED", "PUBLISHED"],
    "APPROVED": ["PUBLISHED"],
    "PUBLISHED": [],
}

class WorkflowService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _get_assessment(self, assessment_id: uuid.UUID) -> Dict:
        stmt = text("""
            SELECT id, class_id AS class_section_id, subject_id, title AS name, state, row_version
            FROM assess.assessments
            WHERE id = :id
        """)
        res = await self.db.execute(stmt, {"id": assessment_id})
        row = res.mappings().first()
        if not row:
            raise NotFoundError(f"Assessment '{assessment_id}' not found")
        return dict(row)

    async def _record_approval(
        self,
        assessment_id: uuid.UUID,
        from_state: str,
        to_state: str,
        user_id: uuid.UUID,
        comment: Optional[str] = None,
    ):
        stmt = text("""
            INSERT INTO assess.approvals (
                assessment_id, from_state, to_state, actor_id, note, acted_at
            ) VALUES (
                :aid, :from_s, :to_s, :uid, :comment, NOW()
            )
        """)
        await self.db.execute(
            stmt,
            {
                "aid": assessment_id,
                "from_s": from_state,
                "to_s": to_state,
                "uid": user_id,
                "comment": comment,
            },
        )

    async def transition_assessment(
        self,
        assessment_id: uuid.UUID,
        target_state: str,
        user_id: str,
        user_roles: List[str],
        comment: Optional[str] = None,
    ) -> Dict:
        current = await self._get_assessment(assessment_id)
        curr_state = current["state"]

        if target_state not in VALID_TRANSITIONS.get(curr_state, []):
            raise ConflictError(
                f"Invalid workflow transition from '{curr_state}' to '{target_state}'"
            )

        # Enforce role scoping
        if target_state == "SUBMITTED" and not any(r in user_roles for r in ("TEACHER", "ADMIN")):
            raise ForbiddenError("Only teachers or administrators can submit marks")
        if target_state == "VERIFIED":
            if not any(r in user_roles for r in ("DEAN_STUDIES", "PRINCIPAL", "ADMIN")):
                raise ForbiddenError("Only Dean of Studies or Principal can verify marks")
            # Enforce Class Teacher approval gate if a class teacher is assigned to this class
            if curr_state == "SUBMITTED":
                ct_res = await self.db.execute(
                    text("SELECT class_teacher_id FROM acad.classes WHERE id = :cid"),
                    {"cid": current["class_section_id"]},
                )
                ct_row = ct_res.mappings().first()
                if ct_row and ct_row["class_teacher_id"] is not None:
                    raise ConflictError(
                        "Marks must first be approved by the Class Teacher before DOS final verification"
                    )
        if target_state == "RETURNED" and not any(r in user_roles for r in ("DEAN_STUDIES", "PRINCIPAL", "ADMIN")):
            raise ForbiddenError("Only Dean of Studies or Principal can return marks")
        if target_state == "APPROVED" and not any(r in user_roles for r in ("PRINCIPAL", "ADMIN")):
            raise ForbiddenError("Only Principal can approve marks")
        if target_state == "PUBLISHED" and not any(r in user_roles for r in ("PRINCIPAL", "DEAN_STUDIES", "ADMIN")):
            raise ForbiddenError("Insufficient permission to publish assessment marks")

        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id

        # Update assessment state
        update_stmt = text("""
            UPDATE assess.assessments
            SET state = :state
            WHERE id = :id
            RETURNING id, title AS name, state, row_version
        """)
        res = await self.db.execute(update_stmt, {"id": assessment_id, "state": target_state})
        row = res.mappings().one()

        # Record approval transition
        await self._record_approval(assessment_id, curr_state, target_state, uid, comment)

        # Audit log
        await log_audit_event(
            self.db,
            user_id=uid,
            action=f"WORKFLOW_ASSESSMENT_{target_state}",
            resource_type="assess.assessments",
            resource_id=str(assessment_id),
            payload_before={"state": curr_state},
            payload_after={"state": target_state, "comment": comment},
        )

        await self.db.commit()
        return dict(row)

    async def reopen_assessment(
        self,
        assessment_id: uuid.UUID,
        reason: str,
        user_id: str,
        user_roles: List[str],
    ) -> Dict:
        if not any(r in user_roles for r in ("PRINCIPAL", "DEAN_STUDIES", "ADMIN")):
            raise ForbiddenError("Only Principal, Dean of Studies, or Admin can authorize reopening marks")

        current = await self._get_assessment(assessment_id)
        if current["state"] not in ("VERIFIED", "APPROVED", "PUBLISHED"):
            raise ConflictError(
                f"Cannot reopen assessment in '{current['state']}' state; must be VERIFIED, APPROVED, or PUBLISHED"
            )

        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        new_version = current["row_version"] + 1

        update_stmt = text("""
            UPDATE assess.assessments
            SET state = 'DRAFT', row_version = :version
            WHERE id = :id
            RETURNING id, title AS name, state, row_version
        """)
        res = await self.db.execute(update_stmt, {"id": assessment_id, "version": new_version})
        row = res.mappings().one()

        await self._record_approval(assessment_id, current["state"], "DRAFT", uid, f"REOPEN: {reason}")

        await log_audit_event(
            self.db,
            user_id=uid,
            action="WORKFLOW_ASSESSMENT_REOPENED",
            resource_type="assess.assessments",
            resource_id=str(assessment_id),
            payload_before={"state": current["state"], "row_version": current["row_version"]},
            payload_after={"state": "DRAFT", "row_version": new_version, "reason": reason},
        )

        await self.db.commit()
        return dict(row)

    async def get_history(self, assessment_id: uuid.UUID) -> List[Dict]:
        stmt = text("""
            SELECT a.id, a.assessment_id, a.class_id, a.from_state, a.to_state,
                   a.actor_id AS changed_by, u.full_name AS changer_name,
                   a.note AS comment, a.acted_at AS created_at
            FROM assess.approvals a
            JOIN iam.users u ON u.id = a.actor_id
            WHERE a.assessment_id = :aid
            ORDER BY a.acted_at DESC
        """)
        res = await self.db.execute(stmt, {"aid": assessment_id})
        return [dict(r) for r in res.mappings().all()]

    async def get_class_teacher_assessments(self, user_id: str, user_roles: List[str]) -> Dict:
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        is_admin_or_dos = any(r in user_roles for r in ("DEAN_STUDIES", "PRINCIPAL", "ADMIN"))

        if is_admin_or_dos:
            cls_stmt = text("""
                SELECT c.id, c.display_name AS code, c.display_name AS name, c.level_id,
                       u.full_name AS class_teacher_name
                FROM acad.classes c
                LEFT JOIN people.teachers t ON t.id = c.class_teacher_id
                LEFT JOIN iam.users u ON u.id = t.user_id
                WHERE c.class_teacher_id IS NOT NULL
                ORDER BY c.level_id, c.display_name
            """)
            cls_res = await self.db.execute(cls_stmt)
        else:
            cls_stmt = text("""
                SELECT c.id, c.display_name AS code, c.display_name AS name, c.level_id,
                       u.full_name AS class_teacher_name
                FROM acad.classes c
                JOIN people.teachers t ON t.id = c.class_teacher_id
                JOIN iam.users u ON u.id = t.user_id
                WHERE t.user_id = :uid
                ORDER BY c.level_id, c.display_name
            """)
            cls_res = await self.db.execute(cls_stmt, {"uid": uid})

        classes = [dict(r) for r in cls_res.mappings().all()]
        for c in classes:
            c["id"] = str(c["id"])

        if not classes:
            return {"classes": [], "assessments": []}

        class_ids = [int(c["id"]) for c in classes]
        stmt = text("""
            SELECT a.id, a.class_id AS class_section_id, c.display_name AS class_code, c.display_name AS class_name,
                   a.subject_id, s.code AS subject_code, s.name AS subject_name,
                   a.term_id, t.name AS term_name,
                   a.title AS assessment_name, a.assessment_type::text AS category, a.max_mark, a.state,
                   COALESCE(a.submitted_at, a.created_at) AS updated_at,
                   u.full_name AS teacher_name,
                   (SELECT COUNT(*) FROM people.enrollments e
                    WHERE e.class_id = a.class_id AND e.status = 'ACTIVE') AS enrolled_count,
                   (SELECT COUNT(*) FROM people.enrollments e
                    JOIN assess.marks m ON m.enrollment_id = e.id AND m.assessment_id = a.id
                    WHERE e.class_id = a.class_id AND e.status = 'ACTIVE'
                      AND (m.flag IN ('ABSENT', 'EXCUSED') OR m.score IS NOT NULL)) AS marks_entered_count
            FROM assess.assessments a
            JOIN acad.classes c ON c.id = a.class_id
            JOIN acad.subjects s ON s.id = a.subject_id
            LEFT JOIN acad.terms t ON t.id = a.term_id
            LEFT JOIN iam.users u ON u.id = a.created_by
            WHERE a.class_id = ANY(:cids)
            ORDER BY
                CASE a.state
                    WHEN 'SUBMITTED' THEN 1
                    WHEN 'UNDER_REVIEW' THEN 2
                    WHEN 'RETURNED' THEN 3
                    WHEN 'DRAFT' THEN 4
                    ELSE 5
                END,
                c.display_name, s.name, COALESCE(a.submitted_at, a.created_at) DESC
        """)
        res = await self.db.execute(stmt, {"cids": class_ids})
        assessments = []
        for r in res.mappings().all():
            item = dict(r)
            item["id"] = str(item["id"])
            item["class_section_id"] = str(item["class_section_id"])
            item["subject_id"] = str(item["subject_id"])
            item["term_id"] = str(item["term_id"]) if item["term_id"] else None
            item["max_mark"] = float(item["max_mark"]) if item["max_mark"] is not None else 0.0
            enrolled = int(item["enrolled_count"] or 0)
            entered = int(item["marks_entered_count"] or 0)
            item["enrolled_count"] = enrolled
            item["marks_entered_count"] = entered
            item["missing_marks_count"] = max(0, enrolled - entered)
            assessments.append(item)

        return {"classes": classes, "assessments": assessments}

    async def _verify_class_teacher_access(self, class_id: uuid.UUID, uid: uuid.UUID, user_roles: List[str]):
        if any(r in user_roles for r in ("ADMIN", "DEAN_STUDIES", "PRINCIPAL")):
            return
        stmt = text("""
            SELECT 1
            FROM acad.classes c
            JOIN people.teachers t ON t.id = c.class_teacher_id
            WHERE c.id = :cid AND t.user_id = :uid
        """)
        res = await self.db.execute(stmt, {"cid": class_id, "uid": uid})
        if not res.first():
            raise ForbiddenError("Only the assigned Class Teacher for this class can review and approve its marks")

    async def class_teacher_approve(
        self,
        assessment_id: uuid.UUID,
        user_id: str,
        user_roles: List[str],
        comment: Optional[str] = None,
    ) -> Dict:
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        current = await self._get_assessment(assessment_id)
        if current["state"] != "SUBMITTED":
            raise ConflictError(
                f"Assessment must be in 'SUBMITTED' state for Class Teacher approval (currently '{current['state']}')"
            )

        await self._verify_class_teacher_access(current["class_section_id"], uid, user_roles)

        # Ensure all active enrolled students have marks (or are marked absent)
        missing_stmt = text("""
            SELECT st.id, st.full_name, st.admission_no
            FROM people.enrollments e
            JOIN people.students st ON st.id = e.student_id
            LEFT JOIN assess.marks m ON m.enrollment_id = e.id AND m.assessment_id = :aid
            WHERE e.class_id = :cid
              AND e.status = 'ACTIVE'
              AND (m.enrollment_id IS NULL OR (m.flag = 'PRESENT' AND m.score IS NULL))
            ORDER BY st.full_name
        """)
        missing_res = await self.db.execute(
            missing_stmt,
            {"aid": assessment_id, "cid": current["class_section_id"]},
        )
        missing = [dict(r) for r in missing_res.mappings().all()]
        if missing:
            preview = ", ".join(m["full_name"] for m in missing[:5])
            extra = f" and {len(missing) - 5} more" if len(missing) > 5 else ""
            raise ConflictError(
                f"Cannot approve: {len(missing)} student(s) are missing marks ({preview}{extra}). Return to teacher or complete marks first."
            )

        res = await self.db.execute(
            text("""
                UPDATE assess.assessments
                SET state = 'UNDER_REVIEW'
                WHERE id = :id
                RETURNING id, title AS name, state, row_version
            """),
            {"id": assessment_id},
        )
        row = res.mappings().one()

        note = comment or "Class Teacher verified all students have marks; forwarded to DOS for final check"
        await self._record_approval(assessment_id, "SUBMITTED", "UNDER_REVIEW", uid, note)
        await log_audit_event(
            self.db,
            user_id=uid,
            action="WORKFLOW_ASSESSMENT_CLASS_TEACHER_APPROVED",
            resource_type="assess.assessments",
            resource_id=str(assessment_id),
            payload_before={"state": "SUBMITTED"},
            payload_after={"state": "UNDER_REVIEW", "comment": note},
        )
        await self.db.commit()
        return dict(row)

    async def class_teacher_return(
        self,
        assessment_id: uuid.UUID,
        user_id: str,
        user_roles: List[str],
        comment: str,
    ) -> Dict:
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        current = await self._get_assessment(assessment_id)
        if current["state"] not in ("SUBMITTED", "UNDER_REVIEW"):
            raise ConflictError(
                f"Cannot return assessment in '{current['state']}' state"
            )

        await self._verify_class_teacher_access(current["class_section_id"], uid, user_roles)

        res = await self.db.execute(
            text("""
                UPDATE assess.assessments
                SET state = 'RETURNED'
                WHERE id = :id
                RETURNING id, title AS name, state, row_version
            """),
            {"id": assessment_id},
        )
        row = res.mappings().one()

        await self._record_approval(assessment_id, current["state"], "RETURNED", uid, comment)
        await log_audit_event(
            self.db,
            user_id=uid,
            action="WORKFLOW_ASSESSMENT_CLASS_TEACHER_RETURNED",
            resource_type="assess.assessments",
            resource_id=str(assessment_id),
            payload_before={"state": current["state"]},
            payload_after={"state": "RETURNED", "comment": comment},
        )
        await self.db.commit()
        return dict(row)

    async def get_dos_assessments(self, class_id: Optional[int] = None) -> Dict:
        cls_res = await self.db.execute(
            text("""
                SELECT c.id, c.display_name, c.level_id,
                       u.full_name AS class_teacher_name
                FROM acad.classes c
                LEFT JOIN people.teachers t ON t.id = c.class_teacher_id
                LEFT JOIN iam.users u ON u.id = t.user_id
                ORDER BY c.level_id, c.display_name
            """)
        )
        classes = [
            {
                "id": int(r["id"]),
                "display_name": r["display_name"],
                "class_teacher_name": r["class_teacher_name"],
            }
            for r in cls_res.mappings().all()
        ]

        base_filter = """
            (
                a.state IN ('UNDER_REVIEW', 'VERIFIED', 'APPROVED', 'PUBLISHED')
                OR (a.state = 'SUBMITTED' AND c.class_teacher_id IS NULL)
            )
        """
        where_clause = f"WHERE {base_filter} AND a.class_id = :cid" if class_id is not None else f"WHERE {base_filter}"
        params = {"cid": class_id} if class_id is not None else {}

        stmt = text(f"""
            SELECT a.id, a.class_id AS class_section_id, c.display_name AS class_name,
                   a.subject_id, s.code AS subject_code, s.name AS subject_name,
                   a.term_id, t.name AS term_name,
                   a.title AS assessment_name, a.assessment_type::text AS category, a.max_mark, a.state,
                   COALESCE(a.submitted_at, a.created_at) AS updated_at,
                   u.full_name AS teacher_name,
                   ctu.full_name AS class_teacher_name,
                   (SELECT COUNT(*) FROM people.enrollments e
                    WHERE e.class_id = a.class_id AND e.status = 'ACTIVE') AS enrolled_count,
                   (SELECT COUNT(*) FROM people.enrollments e
                    JOIN assess.marks m ON m.enrollment_id = e.id AND m.assessment_id = a.id
                    WHERE e.class_id = a.class_id AND e.status = 'ACTIVE'
                      AND (m.flag IN ('ABSENT', 'EXCUSED') OR m.score IS NOT NULL)) AS marks_entered_count
            FROM assess.assessments a
            JOIN acad.classes c ON c.id = a.class_id
            JOIN acad.subjects s ON s.id = a.subject_id
            LEFT JOIN acad.terms t ON t.id = a.term_id
            LEFT JOIN iam.users u ON u.id = a.created_by
            LEFT JOIN people.teachers ct ON ct.id = c.class_teacher_id
            LEFT JOIN iam.users ctu ON ctu.id = ct.user_id
            {where_clause}
            ORDER BY
                c.level_id, c.display_name,
                CASE a.state
                    WHEN 'UNDER_REVIEW' THEN 1
                    WHEN 'SUBMITTED' THEN 2
                    WHEN 'VERIFIED' THEN 3
                    WHEN 'APPROVED' THEN 4
                    WHEN 'PUBLISHED' THEN 5
                    WHEN 'RETURNED' THEN 6
                    ELSE 7
                END,
                s.code, COALESCE(a.submitted_at, a.created_at) DESC
        """)
        res = await self.db.execute(stmt, params)
        assessments = []
        for r in res.mappings().all():
            item = dict(r)
            item["id"] = str(item["id"])
            item["class_section_id"] = int(item["class_section_id"])
            item["subject_id"] = int(item["subject_id"])
            item["term_id"] = int(item["term_id"]) if item["term_id"] is not None else None
            item["max_mark"] = float(item["max_mark"]) if item["max_mark"] is not None else 0.0
            enrolled = int(item["enrolled_count"] or 0)
            entered = int(item["marks_entered_count"] or 0)
            item["enrolled_count"] = enrolled
            item["marks_entered_count"] = entered
            item["missing_marks_count"] = max(0, enrolled - entered)
            assessments.append(item)

        return {"classes": classes, "assessments": assessments}

    async def get_dos_assessment_marks(self, assessment_id: uuid.UUID) -> Dict:
        a_res = await self.db.execute(
            text("""
                SELECT a.id, a.class_id AS class_section_id, c.display_name AS class_name,
                       s.code AS subject_code, s.name AS subject_name,
                       a.title AS assessment_name, a.max_mark, a.state
                FROM assess.assessments a
                JOIN acad.classes c ON c.id = a.class_id
                JOIN acad.subjects s ON s.id = a.subject_id
                WHERE a.id = :aid
            """),
            {"aid": assessment_id},
        )
        a_row = a_res.mappings().first()
        if not a_row:
            raise NotFoundError(f"Assessment '{assessment_id}' not found")

        m_res = await self.db.execute(
            text("""
                SELECT st.id AS student_id, st.admission_no, st.full_name,
                       m.score AS raw_mark,
                       (m.flag IN ('ABSENT', 'EXCUSED')) AS is_absent,
                       m.comment
                FROM people.enrollments e
                JOIN people.students st ON st.id = e.student_id
                LEFT JOIN assess.marks m ON m.enrollment_id = e.id AND m.assessment_id = :aid
                WHERE e.class_id = :cid AND e.status = 'ACTIVE'
                ORDER BY st.full_name
            """),
            {"aid": assessment_id, "cid": a_row["class_section_id"]},
        )
        students = []
        for r in m_res.mappings().all():
            students.append({
                "student_id": str(r["student_id"]),
                "admission_no": r["admission_no"],
                "full_name": r["full_name"],
                "raw_mark": float(r["raw_mark"]) if r["raw_mark"] is not None else None,
                "is_absent": bool(r["is_absent"]) if r["is_absent"] is not None else False,
                "comment": r["comment"],
            })

        return {
            "assessment": {
                "id": str(a_row["id"]),
                "class_name": a_row["class_name"],
                "subject_code": a_row["subject_code"],
                "subject_name": a_row["subject_name"],
                "assessment_name": a_row["assessment_name"],
                "max_mark": float(a_row["max_mark"]) if a_row["max_mark"] is not None else 0.0,
                "state": a_row["state"],
            },
            "students": students,
        }

    async def dos_request_change(
        self,
        assessment_id: uuid.UUID,
        user_id: str,
        user_roles: List[str],
        comment: str,
    ) -> Dict:
        if not any(r in user_roles for r in ("DEAN_STUDIES", "PRINCIPAL", "ADMIN")):
            raise ForbiddenError("Only DOS, Principal, or Admin can request a mark change")

        current = await self._get_assessment(assessment_id)
        if current["state"] not in ("SUBMITTED", "UNDER_REVIEW", "VERIFIED", "APPROVED", "PUBLISHED"):
            raise ConflictError(
                f"Cannot request change for assessment in '{current['state']}' state"
            )

        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        new_version = current["row_version"] + 1
        res = await self.db.execute(
            text("""
                UPDATE assess.assessments
                SET state = 'RETURNED', row_version = :ver
                WHERE id = :id
                RETURNING id, title AS name, state, row_version
            """),
            {"id": assessment_id, "ver": new_version},
        )
        row = res.mappings().one()

        await self._record_approval(assessment_id, current["state"], "RETURNED", uid, f"CHANGE REQUEST / CLAIM: {comment}")
        await log_audit_event(
            self.db,
            user_id=uid,
            action="WORKFLOW_ASSESSMENT_CHANGE_REQUESTED",
            resource_type="assess.assessments",
            resource_id=str(assessment_id),
            payload_before={"state": current["state"], "row_version": current["row_version"]},
            payload_after={"state": "RETURNED", "row_version": new_version, "comment": comment},
        )
        await self.db.commit()
        return dict(row)

    async def _build_class_periodic_marks_data(
        self,
        class_id: int,
        user_id: str,
        user_roles: List[str],
        term_id: Optional[int] = None,
        period_id: Optional[int] = None,
    ) -> Dict:
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        await self._verify_class_teacher_access(class_id, uid, user_roles)

        cls_row = (
            await self.db.execute(
                text("""
                    SELECT c.id, c.display_name, u.full_name AS class_teacher_name
                    FROM acad.classes c
                    LEFT JOIN people.teachers t ON t.id = c.class_teacher_id
                    LEFT JOIN iam.users u ON u.id = t.user_id
                    WHERE c.id = :cid
                """),
                {"cid": class_id},
            )
        ).mappings().first()
        if not cls_row:
            raise NotFoundError(f"Class '{class_id}' not found")

        students = [
            dict(r)
            for r in (
                await self.db.execute(
                    text("""
                        SELECT e.id AS enrollment_id, st.admission_no, st.full_name
                        FROM people.enrollments e
                        JOIN people.students st ON st.id = e.student_id
                        WHERE e.class_id = :cid AND e.status = 'ACTIVE'
                        ORDER BY st.full_name
                    """),
                    {"cid": class_id},
                )
            ).mappings().all()
        ]

        filters = [
            "a.class_id = :cid",
            "EXISTS (SELECT 1 FROM assess.marks m WHERE m.assessment_id = a.id AND (m.score IS NOT NULL OR m.flag IN ('ABSENT', 'EXCUSED')))",
        ]
        params: Dict = {"cid": class_id}
        if term_id is not None:
            filters.append("a.term_id = :tid")
            params["tid"] = term_id
        if period_id is not None:
            filters.append("a.assessment_period_id = :pid")
            params["pid"] = period_id
        where_sql = " AND ".join(filters)

        assessments = [
            dict(r)
            for r in (
                await self.db.execute(
                    text(f"""
                        SELECT a.id, s.code AS subject_code, s.name AS subject_name,
                               a.title AS assessment_name, a.assessment_type::text AS category,
                               COALESCE(ap.label, '') AS period_label,
                               a.max_mark, a.state
                        FROM assess.assessments a
                        JOIN acad.subjects s ON s.id = a.subject_id
                        LEFT JOIN acad.assessment_periods ap ON ap.id = a.assessment_period_id
                        WHERE {where_sql}
                        ORDER BY s.name, a.created_at, a.title
                    """),
                    params,
                )
            ).mappings().all()
        ]

        marks_map: Dict[tuple, Dict] = {}
        if assessments:
            a_ids = [a["id"] for a in assessments]
            m_rows = (
                await self.db.execute(
                    text("""
                        SELECT m.assessment_id, m.enrollment_id,
                               m.score AS raw_mark,
                               (m.flag IN ('ABSENT', 'EXCUSED')) AS is_absent
                        FROM assess.marks m
                        WHERE m.assessment_id = ANY(:aids)
                    """),
                    {"aids": a_ids},
                )
            ).mappings().all()
            for r in m_rows:
                marks_map[(r["assessment_id"], r["enrollment_id"])] = dict(r)

        ranked_rows = []
        for st in students:
            marks_by_assessment: Dict[str, Any] = {}
            tot_obt = 0.0
            tot_max = 0.0
            for a in assessments:
                m = marks_map.get((a["id"], st["enrollment_id"]))
                max_m = float(a["max_mark"] or 0)
                aid_str = str(a["id"])
                if not m:
                    marks_by_assessment[aid_str] = None
                elif m["is_absent"]:
                    marks_by_assessment[aid_str] = "ABS"
                elif m["raw_mark"] is not None:
                    val = float(m["raw_mark"])
                    marks_by_assessment[aid_str] = val
                    tot_obt += val
                    tot_max += max_m
                else:
                    marks_by_assessment[aid_str] = None
            pct = round((tot_obt / tot_max) * 100.0, 1) if tot_max > 0 else 0.0
            ranked_rows.append({
                "admission_no": st["admission_no"] or "",
                "full_name": st["full_name"],
                "marks": marks_by_assessment,
                "total_obtained": round(tot_obt, 2) if tot_max > 0 else None,
                "total_max": round(tot_max, 2) if tot_max > 0 else None,
                "percentage": pct if tot_max > 0 else None,
                "_sort_obt": tot_obt if tot_max > 0 else -1.0,
                "_sort_pct": pct if tot_max > 0 else -1.0,
            })

        # Sort highest marks to lowest marks
        ranked_rows.sort(key=lambda r: (-r["_sort_obt"], -r["_sort_pct"], r["full_name"]))
        for idx, r in enumerate(ranked_rows, start=1):
            r["rank"] = idx
            r.pop("_sort_obt", None)
            r.pop("_sort_pct", None)

        return {
            "class_id": class_id,
            "class_name": cls_row["display_name"],
            "class_teacher_name": cls_row["class_teacher_name"] or "—",
            "assessments": [
                {
                    "id": str(a["id"]),
                    "subject_code": a["subject_code"],
                    "subject_name": a["subject_name"],
                    "assessment_name": a["assessment_name"],
                    "category": a["category"],
                    "max_mark": float(a["max_mark"] or 0),
                    "state": a["state"],
                }
                for a in assessments
            ],
            "students": ranked_rows,
        }

    async def get_class_teacher_periodic_report(
        self,
        class_id: int,
        user_id: str,
        user_roles: List[str],
        term_id: Optional[int] = None,
        period_id: Optional[int] = None,
    ) -> Dict:
        return await self._build_class_periodic_marks_data(
            class_id=class_id,
            user_id=user_id,
            user_roles=user_roles,
            term_id=term_id,
            period_id=period_id,
        )

    async def export_class_teacher_marks_excel(
        self,
        class_id: int,
        user_id: str,
        user_roles: List[str],
        term_id: Optional[int] = None,
        period_id: Optional[int] = None,
    ) -> tuple[bytes, str]:
        import io
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment

        data = await self._build_class_periodic_marks_data(
            class_id=class_id,
            user_id=user_id,
            user_roles=user_roles,
            term_id=term_id,
            period_id=period_id,
        )
        assessments = data["assessments"]
        students = data["students"]

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Periodic Marks"

        ws.append(["TTC SAVE (221311) — Class Teacher Periodic Marks Report (Ranked High to Low)"])
        ws["A1"].font = Font(bold=True, size=13)
        ws.append([f"Class: {data['class_name']}", f"Class Teacher: {data['class_teacher_name']}"])
        ws["A2"].font = Font(bold=True)
        ws.append([])

        headers = ["Rank", "Student Code", "Student Name"]
        for a in assessments:
            max_m = float(a["max_mark"] or 0)
            max_lbl = int(max_m) if max_m.is_integer() else max_m
            headers.append(f"{a['subject_name']} ({a['assessment_name']} /{max_lbl})")
        headers.extend(["Total Obtained", "Total Max", "Percentage (%)"])
        ws.append(headers)

        header_fill = PatternFill(start_color="0F4C5C", end_color="0F4C5C", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=4, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center" if col_idx != 3 else "left")

        for st in students:
            row_vals: List = [st["rank"], st["admission_no"], st["full_name"]]
            for a in assessments:
                val = st["marks"].get(a["id"])
                row_vals.append("" if val is None else val)
            row_vals.extend([
                st["total_obtained"] if st["total_obtained"] is not None else "",
                st["total_max"] if st["total_max"] is not None else "",
                st["percentage"] if st["percentage"] is not None else "",
            ])
            ws.append(row_vals)

        for col in ws.columns:
            max_len = 0
            col_letter = col[0].column_letter
            for cell in col:
                val = str(cell.value or "")
                if len(val) > max_len:
                    max_len = len(val)
            ws.column_dimensions[col_letter].width = min(max(max_len + 3, 10), 40)

        import re
        buf = io.BytesIO()
        wb.save(buf)
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(data["class_name"])).strip("_") or "Class"
        return buf.getvalue(), f"{safe_name}_Periodic_Marks.xlsx"

    async def get_below_half_marks(
        self,
        user_id: str,
        user_roles: List[str],
        class_id: Optional[int] = None,
        assessment_type: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Dict:
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        is_leadership = any(r in user_roles for r in ("ADMIN", "DEAN_STUDIES", "PRINCIPAL"))

        filters = [
            "e.status = 'ACTIVE'",
            "m.flag = 'PRESENT'",
            "m.score IS NOT NULL",
            "a.max_mark > 0",
            "m.score < (a.max_mark / 2.0)",
        ]
        params: Dict[str, Any] = {}

        if not is_leadership:
            filters.append("""
                (
                    c.class_teacher_id IN (SELECT id FROM people.teachers WHERE user_id = :uid)
                    OR EXISTS (
                        SELECT 1 FROM people.teacher_assignments ta
                        JOIN people.teachers t ON t.id = ta.teacher_id
                        WHERE t.user_id = :uid
                          AND ta.class_id = a.class_id
                          AND ta.subject_id = a.subject_id
                    )
                )
            """)
            params["uid"] = uid

        if class_id is not None:
            filters.append("a.class_id = :cid")
            params["cid"] = class_id

        if assessment_type:
            filters.append("a.assessment_type::text = :atype")
            params["atype"] = assessment_type.upper()

        if search and search.strip():
            filters.append("(st.full_name ILIKE :q OR st.admission_no ILIKE :q)")
            params["q"] = f"%{search.strip()}%"

        where_sql = " AND ".join(filters)

        stmt = text(f"""
            SELECT st.id AS student_id, st.admission_no, st.full_name AS student_name,
                   c.id AS class_id, c.display_name AS class_name,
                   s.id AS subject_id, s.code AS subject_code, s.name AS subject_name,
                   a.id AS assessment_id, a.title AS assessment_title,
                   a.assessment_type::text AS assessment_type,
                   m.score, a.max_mark, a.state
            FROM assess.marks m
            JOIN assess.assessments a ON a.id = m.assessment_id
            JOIN people.enrollments e ON e.id = m.enrollment_id
            JOIN people.students st ON st.id = e.student_id
            JOIN acad.classes c ON c.id = a.class_id
            JOIN acad.subjects s ON s.id = a.subject_id
            WHERE {where_sql}
            ORDER BY (m.score / a.max_mark) ASC, c.display_name, st.full_name
            LIMIT 500
        """)
        rows = (await self.db.execute(stmt, params)).mappings().all()

        records = []
        by_type: Dict[str, int] = {}
        classes_seen: Dict[int, str] = {}
        for r in rows:
            score = float(r["score"])
            max_mark = float(r["max_mark"])
            half_mark = round(max_mark / 2.0, 2)
            pct = round((score / max_mark) * 100.0, 1) if max_mark > 0 else 0.0
            atype = r["assessment_type"]
            by_type[atype] = by_type.get(atype, 0) + 1
            classes_seen[int(r["class_id"])] = r["class_name"]
            records.append({
                "student_id": str(r["student_id"]),
                "admission_no": r["admission_no"] or "",
                "student_name": r["student_name"],
                "class_id": int(r["class_id"]),
                "class_name": r["class_name"],
                "subject_id": int(r["subject_id"]),
                "subject_code": r["subject_code"],
                "subject_name": r["subject_name"],
                "assessment_id": str(r["assessment_id"]),
                "assessment_title": r["assessment_title"],
                "assessment_type": atype,
                "score": round(score, 2),
                "max_mark": round(max_mark, 2),
                "half_mark": half_mark,
                "percentage": pct,
                "state": r["state"],
            })

        return {
            "total": len(records),
            "by_type": by_type,
            "classes": [{"id": cid, "display_name": name} for cid, name in sorted(classes_seen.items(), key=lambda x: x[1])],
            "records": records,
        }
