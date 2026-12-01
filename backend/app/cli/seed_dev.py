import asyncio
import json
import os
import uuid
from decimal import Decimal
from sqlalchemy import text
from app.core.db import AsyncSessionLocal
from app.core.security import hash_password


async def seed():
    print("Starting development database seeding for TTC SAVE...")

    # Resolve seed files directory
    base_dir = os.path.dirname(os.path.abspath(__file__))
    seed_dir = os.path.abspath(os.path.join(base_dir, "..", "..", "..", "db", "seed"))
    if not os.path.exists(seed_dir):
        seed_dir = "/db/seed"

    async with AsyncSessionLocal() as session:
        # 1. School settings
        print("1. Seeding school settings...")
        settings_stmt = text("""
            INSERT INTO ops.school_settings (id, school_code, school_name, settings)
            VALUES (1, '221311', 'TTC SAVE', '{"selection.allow_per_student_override": false, "workflow.require_principal_approval": true}')
            ON CONFLICT (id) DO NOTHING
        """)
        await session.execute(settings_stmt)

        # 2. Roles & Permissions
        print("2. Seeding roles and permissions...")
        roles_path = os.path.join(seed_dir, "roles_permissions.json")
        if os.path.exists(roles_path):
            with open(roles_path, "r", encoding="utf-8") as f:
                rp_data = json.load(f)

            for role in rp_data["roles"]:
                r_stmt = text("""
                    INSERT INTO iam.roles (code, name, description)
                    VALUES (:code, :name, :description)
                    ON CONFLICT (code) DO UPDATE SET name = EXCLUDED.name, description = EXCLUDED.description
                """)
                await session.execute(r_stmt, role)

            for perm in rp_data["permissions"]:
                p_stmt = text("""
                    INSERT INTO iam.permissions (code, description)
                    VALUES (:code, :description)
                    ON CONFLICT (code) DO UPDATE SET description = EXCLUDED.description
                """)
                await session.execute(p_stmt, {
                    "code": perm["code"],
                    "description": perm.get("description") or perm.get("name"),
                })

            # Map permissions to roles
            for role_code, perm_codes in rp_data["mapping"].items():
                r_id_res = await session.execute(text("SELECT id FROM iam.roles WHERE code = :code"), {"code": role_code})
                role_id = r_id_res.scalar()
                for p_code in perm_codes:
                    p_id_res = await session.execute(text("SELECT id FROM iam.permissions WHERE code = :code"), {"code": p_code})
                    perm_id = p_id_res.scalar()
                    if role_id and perm_id:
                        rp_link = text("INSERT INTO iam.role_permissions (role_id, permission_id) VALUES (:rid, :pid) ON CONFLICT DO NOTHING")
                        await session.execute(rp_link, {"rid": role_id, "pid": perm_id})

        # 3. Academic Structure
        print("3. Seeding academic year, terms, periods, levels, and combinations...")
        # Academic Year 2026/2027
        ay_stmt = text("""
            INSERT INTO acad.academic_years (label, starts_on, ends_on, status)
            VALUES ('2026/2027', '2026-09-01', '2027-07-31', 'ACTIVE')
            ON CONFLICT (label) DO UPDATE SET status = 'ACTIVE'
            RETURNING id
        """)
        ay_res = await session.execute(ay_stmt)
        year_id = ay_res.scalar()
        if not year_id:
            ay_res = await session.execute(text("SELECT id FROM acad.academic_years WHERE label = '2026/2027'"))
            year_id = ay_res.scalar()

        # Term 1
        t_stmt = text("""
            INSERT INTO acad.terms (academic_year_id, number, name, starts_on, ends_on)
            VALUES (:yid, 1, 'Term 1 (Oct–Nov)', '2026-09-01', '2026-11-30')
            ON CONFLICT (academic_year_id, number) DO UPDATE SET name = EXCLUDED.name
            RETURNING id
        """)
        t_res = await session.execute(t_stmt, {"yid": year_id})
        term_id = t_res.scalar()
        if not term_id:
            t_res = await session.execute(text("SELECT id FROM acad.terms WHERE academic_year_id = :yid AND number = 1"), {"yid": year_id})
            term_id = t_res.scalar()

        # Assessment Periods
        periods = [
            {"term_id": term_id, "kind": "PERIODIC", "sequence": 1, "label": "Periodic Report 1"},
            {"term_id": term_id, "kind": "PERIODIC", "sequence": 2, "label": "Periodic Report 2"},
            {"term_id": term_id, "kind": "PERIODIC", "sequence": 3, "label": "Periodic Report 3"},
            {"term_id": term_id, "kind": "END_TERM_EXAM", "sequence": 1, "label": "End-of-Term Exam"},
        ]
        period_ids = {}
        for p in periods:
            p_stmt = text("""
                INSERT INTO acad.assessment_periods (term_id, kind, sequence, label, status)
                VALUES (:term_id, CAST(:kind AS acad.period_kind), :sequence, :label, 'OPEN')
                ON CONFLICT (term_id, kind, sequence) DO UPDATE SET label = EXCLUDED.label
                RETURNING id
            """)
            p_res = await session.execute(p_stmt, p)
            pid = p_res.scalar()
            if not pid:
                p_res = await session.execute(text("SELECT id FROM acad.assessment_periods WHERE term_id = :tid AND kind = CAST(:k AS acad.period_kind) AND sequence = :seq"), {"tid": term_id, "k": p["kind"], "seq": p["sequence"]})
                pid = p_res.scalar()
            period_ids[p["label"]] = pid

        # Levels
        level_ids = {}
        for l_num in [1, 2, 3]:
            l_stmt = text("""
                INSERT INTO acad.levels (id, name)
                VALUES (:id, :name)
                ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name
            """)
            await session.execute(l_stmt, {"id": l_num, "name": f"Year {l_num}"})
            level_ids[l_num] = l_num

        # Combinations
        combs = [
            ("MSE", "Mathematics and Sciences Education"),
            ("SSLE", "Social Sciences and Languages Education"),
            ("ECDLPE", "ECD and Lower Primary Education"),
            ("SME", "Science and Mathematics Education"),
            ("SSE", "Social Sciences Education"),
            ("LE", "Languages Education"),
            ("ECLPE", "Early Childhood & Lower Primary Education"),
        ]
        comb_ids = {}
        for code, name in combs:
            c_stmt = text("""
                INSERT INTO acad.combinations (code, name, is_active)
                VALUES (:code, :name, TRUE)
                ON CONFLICT (code) DO UPDATE SET name = EXCLUDED.name
                RETURNING id
            """)
            c_res = await session.execute(c_stmt, {"code": code, "name": name})
            cid = c_res.scalar()
            if not cid:
                c_res = await session.execute(text("SELECT id FROM acad.combinations WHERE code = :code"), {"code": code})
                cid = c_res.scalar()
            comb_ids[code] = cid

        # Classes (13 sections)
        print("4. Seeding 13 class sections...")
        class_defs = [
            (1, "MSE", "A", "1 MSE A"),
            (1, "MSE", "B", "1 MSE B"),
            (1, "ECDLPE", "A", "1 ECDLPE A"),
            (1, "SSLE", "A", "1 SSLE A"),
            (2, "SME", "A", "2 SME A"),
            (2, "SSE", "A", "2 SSE A"),
            (2, "LE", "A", "2 LE A"),
            (2, "ECLPE", "A", "2 ECLPE A"),
            (3, "SME", "A", "3 SME A"),
            (3, "SSE", "A", "3 SSE A"),
            (3, "LE", "A", "3 LE A"),
            (3, "LE", "B", "3 LE (LE 3)"),
            (3, "ECLPE", "", "3 ECLPE"),
        ]
        class_ids = {}
        for l_num, c_code, stream, d_name in class_defs:
            cls_stmt = text("""
                INSERT INTO acad.classes (academic_year_id, level_id, combination_id, stream, display_name)
                VALUES (:yid, :lid, :cid, :stream, :dname)
                ON CONFLICT (academic_year_id, level_id, combination_id, stream) DO UPDATE SET display_name = EXCLUDED.display_name
                RETURNING id
            """)
            cls_res = await session.execute(
                cls_stmt,
                {"yid": year_id, "lid": level_ids[l_num], "cid": comb_ids[c_code], "stream": stream, "dname": d_name},
            )
            cls_id = cls_res.scalar()
            if not cls_id:
                cls_res = await session.execute(
                    text("SELECT id FROM acad.classes WHERE academic_year_id = :yid AND level_id = :lid AND combination_id = :cid AND stream = :stream"),
                    {"yid": year_id, "lid": level_ids[l_num], "cid": comb_ids[c_code], "stream": stream},
                )
                cls_id = cls_res.scalar()
            class_ids[d_name] = cls_id

        # 5. Assessment Templates & Columns
        print("5. Seeding assessment templates and columns from JSON seed...")
        tmpl_path = os.path.join(seed_dir, "assessment_templates.seed.json")
        if os.path.exists(tmpl_path):
            with open(tmpl_path, "r", encoding="utf-8") as f:
                templates_json = json.load(f)

            for key, t_data in templates_json.items():
                level_num = t_data["level"]
                comb_code = t_data["combination"]
                t_name = f"Y{level_num} {comb_code} Periodic Template"

                tmpl_stmt = text("""
                    INSERT INTO assess.assessment_templates (academic_year_id, level_id, combination_id, name, period_kind, version)
                    VALUES (:yid, :lid, :cid, :name, 'PERIODIC', 1)
                    ON CONFLICT (academic_year_id, level_id, combination_id, name, version) DO UPDATE SET is_locked = FALSE
                    RETURNING id
                """)
                tmpl_res = await session.execute(
                    tmpl_stmt,
                    {"yid": year_id, "lid": level_ids[level_num], "cid": comb_ids[comb_code], "name": t_name},
                )
                tmpl_id = tmpl_res.scalar()
                if not tmpl_id:
                    tmpl_res = await session.execute(
                        text("SELECT id FROM assess.assessment_templates WHERE academic_year_id = :yid AND level_id = :lid AND combination_id = :cid AND name = :name"),
                        {"yid": year_id, "lid": level_ids[level_num], "cid": comb_ids[comb_code], "name": t_name},
                    )
                    tmpl_id = tmpl_res.scalar()

                # Bind template to relevant classes
                for cls_name in t_data.get("classes", []):
                    # match class
                    for c_dname, c_id in class_ids.items():
                        if c_dname in cls_name or cls_name in c_dname:
                            bind_stmt = text("""
                                INSERT INTO assess.class_templates (class_id, period_kind, template_id)
                                VALUES (:cid, 'PERIODIC', :tid)
                                ON CONFLICT (class_id, period_kind) DO UPDATE SET template_id = EXCLUDED.template_id
                            """)
                            await session.execute(bind_stmt, {"cid": c_id, "tid": tmpl_id})

                # Insert subjects and template columns
                for col in t_data["columns"]:
                    s_code = col["subject_code"]
                    s_stmt = text("""
                        INSERT INTO acad.subjects (code, is_active)
                        VALUES (:code, TRUE)
                        ON CONFLICT (code) DO NOTHING
                        RETURNING id
                    """)
                    s_res = await session.execute(s_stmt, {"code": s_code})
                    sub_id = s_res.scalar()
                    if not sub_id:
                        s_res = await session.execute(text("SELECT id FROM acad.subjects WHERE code = :code"), {"code": s_code})
                        sub_id = s_res.scalar()

                    # Header alias
                    a_stmt = text("""
                        INSERT INTO acad.subject_aliases (alias, subject_id)
                        VALUES (:alias, :sid)
                        ON CONFLICT (alias) DO NOTHING
                    """)
                    await session.execute(a_stmt, {"alias": col["sheet_header"], "sid": sub_id})

                    # Template column
                    tc_stmt = text("""
                        INSERT INTO assess.template_columns (template_id, subject_id, sheet_header, max_mark, sort_order)
                        VALUES (:tid, :sid, :header, :max_mark, :sort_order)
                        ON CONFLICT (template_id, subject_id) DO UPDATE SET max_mark = EXCLUDED.max_mark
                        RETURNING id
                    """)
                    tc_res = await session.execute(
                        tc_stmt,
                        {
                            "tid": tmpl_id,
                            "sid": sub_id,
                            "header": col["sheet_header"],
                            "max_mark": col["max_mark"],
                            "sort_order": col["sort_order"],
                        },
                    )
                    col_id = tc_res.scalar()
                    if not col_id:
                        tc_res = await session.execute(
                            text("SELECT id FROM assess.template_columns WHERE template_id = :tid AND subject_id = :sid"),
                            {"tid": tmpl_id, "sid": sub_id},
                        )
                        col_id = tc_res.scalar()

                    # Overrides
                    overrides = t_data.get("period_overrides", {})
                    for p_name, o_data in overrides.items():
                        if col["sheet_header"] in o_data:
                            override_max = o_data[col["sheet_header"]]
                            pid = period_ids.get("Periodic Report 3" if p_name == "PR3" else "Periodic Report 1")
                            if pid and col_id:
                                o_stmt = text("""
                                    INSERT INTO assess.template_period_overrides (template_column_id, assessment_period_id, max_mark)
                                    VALUES (:tcid, :pid, :max)
                                    ON CONFLICT (template_column_id, assessment_period_id) DO UPDATE SET max_mark = EXCLUDED.max_mark
                                """)
                                await session.execute(o_stmt, {"tcid": col_id, "pid": pid, "max": override_max})

        # 6. Grading Scale & Calculation Profile (Inferred, Unconfirmed)
        print("6. Seeding grading scale and calculation profile...")
        gs_stmt = text("""
            INSERT INTO result.grading_scales (name, applies_to, academic_year_id, pass_threshold, is_confirmed)
            VALUES ('INFERRED_5_BAND', 'OVERALL', :yid, 50.00, FALSE)
            RETURNING id
        """)
        try:
            gs_res = await session.execute(gs_stmt, {"yid": year_id})
            gs_id = gs_res.scalar()
        except Exception:
            gs_res = await session.execute(text("SELECT id FROM result.grading_scales WHERE name = 'INFERRED_5_BAND'"))
            gs_id = gs_res.scalar()

        if gs_id:
            boundaries = [
                ("A", 80.0, 100.0, "Distinction", True),
                ("B", 70.0, 79.99, "Very Good", True),
                ("C", 60.0, 69.99, "Good", True),
                ("D", 50.0, 59.99, "Pass", True),
                ("F", 0.0, 49.99, "Fail", False),
            ]
            for g, min_p, max_p, desc, isp in boundaries:
                b_stmt = text("""
                    INSERT INTO result.grade_boundaries (scale_id, grade, min_pct, max_pct, description, is_pass)
                    VALUES (:sid, :g, :min_p, :max_p, :desc, :isp)
                    ON CONFLICT (scale_id, grade) DO NOTHING
                """)
                await session.execute(b_stmt, {"sid": gs_id, "g": g, "min_p": min_p, "max_p": max_p, "desc": desc, "isp": isp})

            cp_stmt = text("""
                INSERT INTO result.calculation_profiles (
                    name, academic_year_id, method, missing_policy, absent_policy,
                    rounding_dp, rank_method, rank_basis, rank_scope, is_confirmed, grading_scale_id
                ) VALUES (
                    'DEFAULT_INFERRED_PROFILE', :yid, 'RAW_SUM', 'BLOCK_RESULT', 'BLOCK_RESULT',
                    1, 'COMPETITION', 'TOTAL', 'CLASS', FALSE, :gs_id
                )
                RETURNING id
            """)
            try:
                await session.execute(cp_stmt, {"yid": year_id, "gs_id": gs_id})
            except Exception:
                pass

        # 7. Term Aggregation Rule (Default 50% CA + 50% Exam, Unconfirmed)
        print("7. Seeding term aggregation rule (50% CA + 50% Exam, unconfirmed)...")
        tr_stmt = text("""
            INSERT INTO result.term_aggregation_rules (academic_year_id, name, per_subject, is_confirmed)
            VALUES (:yid, 'DEFAULT_50_50_RULE', TRUE, FALSE)
            RETURNING id
        """)
        try:
            tr_res = await session.execute(tr_stmt, {"yid": year_id})
            tr_id = tr_res.scalar()
            if tr_id:
                await session.execute(
                    text("INSERT INTO result.term_rule_components (rule_id, source, weight_pct) VALUES (:rid, 'SELECTED_MARKS', 50.00)"),
                    {"rid": tr_id},
                )
                await session.execute(
                    text("INSERT INTO result.term_rule_components (rule_id, source, weight_pct) VALUES (:rid, 'EXAM', 50.00)"),
                    {"rid": tr_id},
                )
        except Exception:
            pass

        # 8. Dev Accounts (One per role)
        print("8. Seeding dev test accounts (password: DevPassword123!)...")
        pw_hash = hash_password("DevPassword123!")
        dev_users = [
            ("admin", "admin@ttcsave.rw", "System Administrator", "ADMIN"),
            ("principal", "principal@ttcsave.rw", "Principal Uwizeyimana", "PRINCIPAL"),
            ("dean_studies", "dean.studies@ttcsave.rw", "Dean of Studies Karangwa", "DEAN_STUDIES"),
            ("dean_discipline", "dean.discipline@ttcsave.rw", "Dean of Discipline Mukamana", "DEAN_DISCIPLINE"),
            ("bursar", "bursar@ttcsave.rw", "School Bursar Gasana", "BURSAR"),
            ("secretary", "secretary@ttcsave.rw", "School Secretary Umutoni", "SECRETARY"),
            ("teacher_math", "teacher.math@ttcsave.rw", "Teacher Nshimiyimana (Math)", "TEACHER"),
            ("student_demo", "student.sample@ttcsave.rw", "Student Mugisha", "STUDENT"),
        ]

        for u_name, email, full_name, role_code in dev_users:
            u_check = await session.execute(text("SELECT id FROM iam.users WHERE username = :u"), {"u": u_name})
            user_id = u_check.scalar()
            if not user_id:
                user_id = uuid.uuid4()
                ins_u = text("""
                    INSERT INTO iam.users (id, username, email, full_name, password_hash, is_active, must_change_password)
                    VALUES (:id, :u, :e, :fn, :pw, TRUE, FALSE)
                """)
                await session.execute(ins_u, {"id": user_id, "u": u_name, "e": email, "fn": full_name, "pw": pw_hash})

            # Assign role
            r_id_res = await session.execute(text("SELECT id FROM iam.roles WHERE code = :code"), {"code": role_code})
            r_id = r_id_res.scalar()
            if r_id:
                await session.execute(
                    text("INSERT INTO iam.user_roles (user_id, role_id) VALUES (:uid, :rid) ON CONFLICT DO NOTHING"),
                    {"uid": user_id, "rid": r_id},
                )

            # If teacher, create teacher record
            if role_code == "TEACHER":
                t_check = await session.execute(text("SELECT id FROM people.teachers WHERE user_id = :uid"), {"uid": user_id})
                t_id = t_check.scalar()
                if not t_id:
                    t_id = uuid.uuid4()
                    await session.execute(
                        text("INSERT INTO people.teachers (id, user_id, staff_no, is_active) VALUES (:id, :uid, 'TTC-T-001', TRUE)"),
                        {"id": t_id, "uid": user_id},
                    )
                # Assign to 1 MSE A Math
                mse_class_id = class_ids.get("1 MSE A")
                sub_res = await session.execute(text("SELECT id FROM acad.subjects WHERE code = 'MATH'"))
                math_sub_id = sub_res.scalar()
                if mse_class_id and math_sub_id:
                    await session.execute(
                        text("""
                            INSERT INTO people.teacher_assignments (id, teacher_id, class_id, subject_id)
                            VALUES (gen_random_uuid(), :tid, :cid, :sid)
                            ON CONFLICT DO NOTHING
                        """),
                        {"tid": t_id, "cid": mse_class_id, "sid": math_sub_id},
                    )

        await session.commit()
        print("Successfully completed development database seeding!")


if __name__ == "__main__":
    asyncio.run(seed())
