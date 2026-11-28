# TTC SAVE — Database Design and Entity Relationship Specification

**School Code:** 221311 · **Database Engine:** PostgreSQL 16  
**Architecture:** Multi-Schema Modular Monolith  
**Schemas:** `iam`, `acad`, `people`, `assess`, `result`, `report`, `ops`

---

## 1. Schema Overview

The database design strictly enforces academic data integrity, immutable audit history, strict role-based access, and flexible configuration.

```mermaid
erDiagram
    iam_users ||--o{ iam_user_roles : has
    iam_roles ||--o{ iam_user_roles : assigned_to
    iam_roles ||--o{ iam_role_permissions : grants
    iam_permissions ||--o{ iam_role_permissions : mapped

    acad_academic_years ||--o{ acad_terms : contains
    acad_terms ||--o{ acad_assessment_periods : contains
    acad_levels ||--o{ acad_classes : classifies
    acad_combinations ||--o{ acad_classes : combines
    acad_combinations ||--o{ assess_assessment_templates : templates

    people_students ||--o{ acad_enrollments : enrolled
    acad_classes ||--o{ acad_enrollments : rosters
    people_teachers ||--o{ acad_teacher_assignments : assigned
    acad_classes ||--o{ acad_teacher_assignments : teaches
    acad_subjects ||--o{ acad_teacher_assignments : subject

    assess_assessment_templates ||--o{ assess_template_columns : defines
    assess_assessment_templates ||--o{ assess_class_templates : binds
    assess_assessments ||--o{ assess_marks : scores
    acad_enrollments ||--o{ assess_marks : receives

    assess_final_mark_selections ||--o{ assess_final_mark_selection_items : aggregates
    assess_assessments ||--o{ assess_final_mark_selection_items : includes

    result_result_runs ||--o{ result_student_period_results : snapshots
    result_result_runs ||--o{ result_student_subject_results : details
    result_term_aggregation_rules ||--o{ result_term_rule_components : weights
    result_term_results ||--o{ result_term_subject_results : compiles
```

---

## 2. Schemas & Table Directory

### 2.1 Schema: `iam` (Identity & Access Management)
- `users`: Core account table (`id` UUID, `email`, `password_hash` using Argon2id, `full_name`, `is_active`, `locked_until`, `failed_logins`, timestamps).
- `roles`: System roles (`ADMIN`, `PRINCIPAL`, `DEAN_STUDIES`, `DEAN_DISCIPLINE`, `BURSAR`, `SECRETARY`, `TEACHER`, `STUDENT`).
- `permissions`: Fine-grained permission codes (`marks.enter`, `marks.verify`, `selection.submit`, `results.approve`, `results.publish`, `results.reopen`, etc.).
- `user_roles`: User-role assignments.
- `role_permissions`: Role-permission mappings.
- `refresh_tokens`: Rotating JWT refresh tokens with family tracking and revocation.
- `login_attempts`: Rate limiting and audit tracking for authentication.

### 2.2 Schema: `acad` (Academic Structure)
- `academic_years`: E.g., `2026/2027`, start and end dates, status (`ACTIVE`, `ARCHIVED`).
- `terms`: E.g., `Term 1`, `Term 2`, `Term 3`, dates, active flag.
- `assessment_periods`: Discrete periods within a term (`PR1`, `PR2`, `PR3`, `END_TERM_EXAM`).
  - `kind`: Enum `PERIODIC | END_TERM_EXAM`.
- `levels`: E.g., `Year 1`, `Year 2`, `Year 3`.
- `combinations`: `MSE`, `SSLE`, `ECDLPE`, `SME`, `SSE`, `LE`, `ECLPE`.
- `classes`: Class sections (e.g., `1 MSE A`, `2 SME A`, `3 ECLPE`).
- `subjects`: Master subject catalogue (`code`, `name`, `department`, `is_active`).
- `subject_aliases`: Legacy sheet header mapping (e.g., `G&RELIGIOUS STUDY` $\to$ `G_REL`).
- `enrollments`: Student enrollment in a class for a specific academic year (Immutable historical records).
- `teacher_assignments`: Teacher assignments to `(class_id, subject_id, academic_year_id)`.

### 2.3 Schema: `people` (Students, Guardians & Teachers)
- `students`: `id` (UUID), `admission_number` (Unique index), `first_name`, `last_name`, `gender`, `dob`, `status`.
- `guardians`: Contact information, relationship, phone, email.
- `teachers`: Teacher profile linked to `iam.users`.

### 2.4 Schema: `assess` (Assessments, Marks & Selections)
- `assessment_templates`: Templates defining columns per level + combination + period kind.
- `template_columns`: Columns belonging to a template (`subject_id`, `default_max_mark`, `display_order`, `is_active`).
- `template_period_overrides`: Period-specific max marks (e.g., `TMP Set` is 20 in PR1/PR2, 15 in PR3).
- `class_templates`: Association between a class, period kind, and assessment template.
- `assessments`:
  - `id` (UUID), `class_id`, `subject_id`, `period_id`, `term_id`, `academic_year_id`.
  - `origin`: `TEMPLATE` (periodic column) or `TEACHER_ADDED` (extra test).
  - `max_mark` (DECIMAL 6,2, frozen snapshot), `entry_max` (optional conversion divisor).
  - `state`: `NOT_ENTERED`, `DRAFT`, `SUBMITTED`, `UNDER_REVIEW`, `RETURNED`, `VERIFIED`, `APPROVED`, `PUBLISHED`.
  - `row_version`: Integer for optimistic locking.
- `marks`:
  - Composite PK: `(assessment_id, enrollment_id)`.
  - `entered_value` (VARCHAR for raw entry), `score` (DECIMAL 6,3 scaled value).
  - `flag`: `PRESENT`, `ABSENT`, `EXCUSED`, `EXEMPT`, `MALPRACTICE`.
- `mark_changes`: Audit table for any change to marks after initial submission (stores previous score, new score, reason, changed_by, authorised_by).
- `final_mark_selections`:
  - Teacher's chosen marks for the final term report per class + subject + term.
  - `method`: `SINGLE`, `AVERAGE`, `SUM`, `BEST_N`, `WEIGHTED`.
  - `contributes_max`: Target max mark contributed to final CA.
  - `justification`: Text justification submitted to Dean of Studies.
  - `state`: `DRAFT`, `SUBMITTED`, `UNDER_REVIEW`, `RETURNED`, `VERIFIED`.
- `final_mark_selection_items`: Specific assessments selected (`assessment_id`, optional `weight`).
- `final_mark_selection_overrides`: Per-student override records (disabled by default via setting).
- `approvals`: Workflow event history (transition, actor, notes, timestamp).

### 2.5 Schema: `result` (Engine Calculation & Term Aggregation)
- `calculation_profiles`: Configurable policies (`missing_mark_policy`, `rounding_places`, `ranking_method`, `ranking_scope`, `is_confirmed`).
- `grading_scales`: Defined grade scales (e.g., `DEFAULT_5_BAND`).
- `grade_boundaries`: `letter` (`A`, `B`, `C`, `D`, `F`), `min_percentage` (lower-inclusive), `max_percentage`.
- `result_runs`: Immutable calculation run records for a class + period.
- `student_period_results`: Summary per student (`total_score`, `total_possible`, `percentage`, `grade`, `rank`, `completeness_status`).
- `student_subject_results`: Subject breakdown within a run.
- `term_aggregation_rules`: Class/level aggregation rules combining CA and Exam.
- `term_rule_components`: Components (`SELECTED_MARKS`, `PERIODIC_ALL`, `EXAM`) and weights (summing to 100).
- `term_results`: Snapshot of final term results per student.
- `term_subject_components`: Frozen inputs from each source.
- `term_subject_results`: Final aggregated subject scores.

### 2.6 Schema: `report` (Report Cards & Documents)
- `report_templates`: Jinja2/HTML templates for A4 report cards and class mark sheets.
- `report_cards`: Generated report card metadata, PDF file path, SHA-256 hash.
- `report_card_remarks`: Remarks by Teacher, Dean of Studies, Dean of Discipline, Principal.

### 2.7 Schema: `ops` (System Operations & Audit)
- `audit_logs`: Append-only audit log for sensitive events (`user_id`, `action`, `resource`, `payload_before`, `payload_after`, `ip_address`, `timestamp`).
- `school_settings`: Key-value configuration table (`is_confirmed` flags, security parameters).
- `jobs`: PostgreSQL-backed job queue (`FOR UPDATE SKIP LOCKED`) for PDF generation and batch imports.
- `import_batches`: Batch upload metadata, preview rows, rejected rows.
- `import_rows`: Per-row staging and validation outcome.

---

## 3. Database Triggers & Guard Rules

1. **`trg_check_score_validity`**: Enforces `score >= 0` and `score <= max_mark` at the database level on every INSERT or UPDATE to `assess.marks`.
2. **`trg_guard_mark_edits_by_workflow_state`**: Rejects direct updates to `assess.marks` if the parent assessment state is `SUBMITTED`, `UNDER_REVIEW`, `VERIFIED`, `APPROVED`, or `PUBLISHED`, unless the assessment has been formally moved to reopen state.
3. **`trg_verify_selection_items`**: Verifies that before a `final_mark_selection` is marked `VERIFIED`, all linked assessments match the selection's class, subject, and term, and are themselves in `VERIFIED` state.
4. **`trg_term_rule_components_weight_sum`**: Validates that all active components in a `term_aggregation_rule` sum to exactly 100%.
