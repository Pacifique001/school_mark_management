-- TTC SAVE Academic Management System — PostgreSQL 16 reference schema (v0.1, design phase)
-- Rules encoded here come ONLY from observed sheets or are flagged "-- UNCONFIRMED".
-- Apply via Alembic in the real project; this file is the design reference.

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE SCHEMA IF NOT EXISTS iam;
CREATE SCHEMA IF NOT EXISTS acad;
CREATE SCHEMA IF NOT EXISTS people;
CREATE SCHEMA IF NOT EXISTS assess;
CREATE SCHEMA IF NOT EXISTS result;
CREATE SCHEMA IF NOT EXISTS report;
CREATE SCHEMA IF NOT EXISTS ops;

-- ============ ENUMS ============
DO $$ BEGIN
    CREATE TYPE acad.year_status      AS ENUM ('PLANNED','ACTIVE','CLOSED');
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE acad.period_kind      AS ENUM ('PERIODIC','END_TERM_EXAM'); -- sheets supplied = PERIODIC only (continuous assessment)
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE assess.assessment_origin AS ENUM ('TEMPLATE','TEACHER_ADDED'); -- TEMPLATE = periodic report cell; TEACHER_ADDED = extra test
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE assess.assessment_type   AS ENUM ('PERIODIC','TEST','CAT','QUIZ','ASSIGNMENT','PRACTICAL','PROJECT','ORAL','EXAM','OTHER');
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE assess.selection_method  AS ENUM ('SINGLE','AVERAGE','SUM','BEST_N','WEIGHTED');
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE acad.period_status    AS ENUM ('PLANNED','OPEN','MARKS_CLOSED','RESULTS_PUBLISHED','ARCHIVED');
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE people.student_status AS ENUM ('ACTIVE','TRANSFERRED','GRADUATED','SUSPENDED','WITHDRAWN');
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE people.enrol_status   AS ENUM ('ACTIVE','PROMOTED','REPEATED','TRANSFERRED_OUT','WITHDRAWN','GRADUATED');
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE assess.workflow_state AS ENUM ('NOT_ENTERED','DRAFT','SUBMITTED','UNDER_REVIEW','RETURNED','VERIFIED','APPROVED','PUBLISHED');
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE assess.mark_flag      AS ENUM ('PRESENT','ABSENT','EXCUSED','EXEMPT','MALPRACTICE'); -- policy per flag UNCONFIRMED
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE result.run_status     AS ENUM ('PREVIEW','VERIFIED','APPROVED','PUBLISHED','SUPERSEDED');
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE result.rank_method    AS ENUM ('COMPETITION','DENSE');      -- sheets show COMPETITION (1,2,2,4)
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE result.rank_basis     AS ENUM ('TOTAL','PERCENTAGE');       -- UNCONFIRMED which one
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE result.missing_policy AS ENUM ('ZERO','EXCLUDE_FROM_DENOMINATOR','BLOCK_RESULT'); -- sheets behave as ZERO
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE report.remark_role    AS ENUM ('SUBJECT_TEACHER','CLASS_TEACHER','DEAN_STUDIES','DEAN_DISCIPLINE','PRINCIPAL');
EXCEPTION WHEN duplicate_object THEN null; END $$;

DO $$ BEGIN
    CREATE TYPE result.term_source    AS ENUM ('SELECTED_MARKS','PERIODIC_ALL','EXAM');
EXCEPTION WHEN duplicate_object THEN null; END $$;

-- ============ IAM ============
CREATE TABLE IF NOT EXISTS iam.users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  username citext NOT NULL UNIQUE,
  email citext UNIQUE,
  phone text,
  full_name text NOT NULL,
  password_hash text NOT NULL,                 -- argon2id
  is_active boolean NOT NULL DEFAULT true,
  must_change_password boolean NOT NULL DEFAULT true,
  failed_logins int NOT NULL DEFAULT 0,
  locked_until timestamptz,
  last_login_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS iam.roles (
  id smallserial PRIMARY KEY,
  code text NOT NULL UNIQUE,                   -- PRINCIPAL, DEAN_STUDIES, DEAN_DISCIPLINE, BURSAR, SECRETARY, TEACHER, STUDENT, ADMIN
  name text NOT NULL, description text
);

CREATE TABLE IF NOT EXISTS iam.permissions (
  id smallserial PRIMARY KEY,
  code text NOT NULL UNIQUE,                   -- e.g. marks.enter, marks.verify, results.publish
  description text
);

CREATE TABLE IF NOT EXISTS iam.role_permissions (
  role_id smallint REFERENCES iam.roles ON DELETE CASCADE,
  permission_id smallint REFERENCES iam.permissions ON DELETE CASCADE,
  PRIMARY KEY (role_id, permission_id)
);

CREATE TABLE IF NOT EXISTS iam.user_roles (
  user_id uuid REFERENCES iam.users ON DELETE CASCADE,
  role_id smallint REFERENCES iam.roles,
  PRIMARY KEY (user_id, role_id)
);

CREATE TABLE IF NOT EXISTS iam.refresh_tokens (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES iam.users ON DELETE CASCADE,
  token_hash text NOT NULL UNIQUE,
  user_agent text, ip inet,
  issued_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz
);

CREATE TABLE IF NOT EXISTS iam.login_attempts (
  id bigserial PRIMARY KEY, username citext, ip inet, success boolean NOT NULL,
  attempted_at timestamptz NOT NULL DEFAULT now()
);

-- ============ ACADEMIC STRUCTURE ============
CREATE TABLE IF NOT EXISTS ops.school_settings (
  id smallint PRIMARY KEY DEFAULT 1 CHECK (id = 1),
  school_code text NOT NULL DEFAULT '221311',
  school_name text NOT NULL DEFAULT 'TTC SAVE',
  logo_object_key text,
  settings jsonb NOT NULL DEFAULT '{}'::jsonb   -- required student fields, enabled remark roles, etc.
);

CREATE TABLE IF NOT EXISTS acad.academic_years (
  id smallserial PRIMARY KEY,
  label text NOT NULL UNIQUE,                  -- '2026/2027'
  starts_on date NOT NULL, ends_on date NOT NULL CHECK (ends_on > starts_on),
  status acad.year_status NOT NULL DEFAULT 'PLANNED'
);

CREATE TABLE IF NOT EXISTS acad.terms (
  id smallserial PRIMARY KEY,
  academic_year_id smallint NOT NULL REFERENCES acad.academic_years,
  number smallint NOT NULL CHECK (number BETWEEN 1 AND 3),
  name text NOT NULL,                          -- 'Term 1 (Oct–Nov)'
  starts_on date, ends_on date,
  UNIQUE (academic_year_id, number)
);

-- "Periodic Report 1/2/3" = the assessment period inside a term (sheets are produced per period)
CREATE TABLE IF NOT EXISTS acad.assessment_periods (
  id serial PRIMARY KEY,
  term_id smallint NOT NULL REFERENCES acad.terms,
  kind acad.period_kind NOT NULL DEFAULT 'PERIODIC',
  sequence smallint NOT NULL CHECK (sequence >= 1),   -- PERIODIC: 1..3 observed; END_TERM_EXAM: 1
  label text NOT NULL,                                -- 'Periodic Report 1' / 'End-of-Term Exam'
  marks_deadline timestamptz,
  status acad.period_status NOT NULL DEFAULT 'PLANNED',
  UNIQUE (term_id, kind, sequence)
);

CREATE TABLE IF NOT EXISTS acad.levels (
  id smallint PRIMARY KEY, name text NOT NULL UNIQUE   -- 1 'Year 1', 2, 3
);

CREATE TABLE IF NOT EXISTS acad.combinations (
  id smallserial PRIMARY KEY,
  code text NOT NULL UNIQUE,                   -- MSE, SSLE, ECDLPE, SME, SSE, LE, ECLPE
  name text NOT NULL,                          -- 'Mathematics and Sciences Education'
  is_active boolean NOT NULL DEFAULT true
);

CREATE TABLE IF NOT EXISTS people.teachers (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL UNIQUE REFERENCES iam.users,
  staff_no text UNIQUE,
  is_active boolean NOT NULL DEFAULT true
);

CREATE TABLE IF NOT EXISTS acad.classes (
  id serial PRIMARY KEY,
  academic_year_id smallint NOT NULL REFERENCES acad.academic_years,
  level_id smallint NOT NULL REFERENCES acad.levels,
  combination_id smallint NOT NULL REFERENCES acad.combinations,
  stream text NOT NULL DEFAULT '',             -- 'A','B' or '' (Y3 ECLPE has none)
  display_name text NOT NULL,                  -- '1 MSE A'
  class_teacher_id uuid REFERENCES people.teachers(id),
  UNIQUE (academic_year_id, level_id, combination_id, stream)
);

CREATE TABLE IF NOT EXISTS acad.subjects (
  id serial PRIMARY KEY,
  code text NOT NULL UNIQUE,                   -- canonical code, e.g. KINY, TMP_SET
  name text,                                   -- full name once confirmed (NULL = unconfirmed)
  category text,                               -- academic | teaching_practice | cocurricular (UNCONFIRMED)
  is_active boolean NOT NULL DEFAULT true
);

CREATE TABLE IF NOT EXISTS acad.subject_aliases (            -- sheet headers -> canonical subject (import mapping)
  alias text PRIMARY KEY,                      -- 'P.E.', 'PES', 'SN', 'SNIE'
  subject_id int NOT NULL REFERENCES acad.subjects
);

-- ============ ASSESSMENT TEMPLATES (configuration, versioned) ============
CREATE TABLE IF NOT EXISTS assess.assessment_templates (
  id serial PRIMARY KEY,
  academic_year_id smallint NOT NULL REFERENCES acad.academic_years,
  level_id smallint NOT NULL REFERENCES acad.levels,
  combination_id smallint NOT NULL REFERENCES acad.combinations,
  name text NOT NULL,                          -- 'Y1 MSE'
  period_kind acad.period_kind NOT NULL DEFAULT 'PERIODIC', -- exam templates (subjects + max marks) are separate; NOT yet supplied
  version int NOT NULL DEFAULT 1,
  is_locked boolean NOT NULL DEFAULT false,    -- locked once any assessment is generated from it
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (academic_year_id, level_id, combination_id, name, version)
);

CREATE TABLE IF NOT EXISTS assess.template_columns (
  id serial PRIMARY KEY,
  template_id int NOT NULL REFERENCES assess.assessment_templates ON DELETE CASCADE,
  subject_id int NOT NULL REFERENCES acad.subjects,
  sheet_header text NOT NULL,                  -- as printed, e.g. 'TMP Set'
  max_mark numeric(6,2) NOT NULL CHECK (max_mark > 0),
  entry_max numeric(6,2) CHECK (entry_max > 0),-- if teachers enter on another scale (BIO /30 -> /70 observed)
  sort_order smallint NOT NULL,
  group_label text,
  is_optional boolean NOT NULL DEFAULT false,
  counts_in_total boolean NOT NULL DEFAULT true,
  weight numeric(6,4),                         -- NULL = raw-sum method (what sheets use)
  UNIQUE (template_id, subject_id),
  UNIQUE (template_id, sort_order)
);

CREATE TABLE IF NOT EXISTS assess.template_period_overrides ( -- e.g. Y1 MSE PR3 TMP Set 15; Y2 ECLPE PR1 FOE 50
  template_column_id int REFERENCES assess.template_columns ON DELETE CASCADE,
  assessment_period_id int REFERENCES acad.assessment_periods,
  max_mark numeric(6,2) CHECK (max_mark > 0),
  is_enabled boolean NOT NULL DEFAULT true,
  PRIMARY KEY (template_column_id, assessment_period_id)
);

CREATE TABLE IF NOT EXISTS assess.class_templates (          -- one template per class per kind (periodic / exam)
  class_id int REFERENCES acad.classes,
  period_kind acad.period_kind NOT NULL DEFAULT 'PERIODIC',
  template_id int NOT NULL REFERENCES assess.assessment_templates,
  PRIMARY KEY (class_id, period_kind)
);

-- ============ PEOPLE ============
CREATE TABLE IF NOT EXISTS people.students (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  admission_no text UNIQUE,                    -- NOT in sheets; must be supplied (UNCONFIRMED source)
  user_id uuid UNIQUE REFERENCES iam.users,
  full_name text NOT NULL,                     -- sheets use 'SURNAME Given' with inconsistent case
  surname text, given_names text,
  gender char(1) CHECK (gender IN ('F','M')),
  date_of_birth date,
  admission_date date,
  photo_object_key text,
  phone text,
  status people.student_status NOT NULL DEFAULT 'ACTIVE',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS students_name_trgm ON people.students USING gin (full_name gin_trgm_ops);

CREATE TABLE IF NOT EXISTS people.guardians (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id uuid NOT NULL REFERENCES people.students ON DELETE CASCADE,
  full_name text NOT NULL, relationship text, phone text, address text
);

CREATE TABLE IF NOT EXISTS people.enrollments (              -- history is never overwritten; promotion = new row
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id uuid NOT NULL REFERENCES people.students,
  class_id int NOT NULL REFERENCES acad.classes,
  status people.enrol_status NOT NULL DEFAULT 'ACTIVE',
  joined_on date NOT NULL DEFAULT current_date,   -- mid-year joiners exist (ECDLPE A PR1 had 34, PR3 36)
  left_on date,
  promoted_from uuid REFERENCES people.enrollments,
  UNIQUE (student_id, class_id)
);

CREATE UNIQUE INDEX IF NOT EXISTS one_active_enrollment_per_student_year
  ON people.enrollments (student_id) WHERE status = 'ACTIVE';

CREATE TABLE IF NOT EXISTS people.teacher_assignments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  teacher_id uuid NOT NULL REFERENCES people.teachers,
  class_id int NOT NULL REFERENCES acad.classes,
  subject_id int NOT NULL REFERENCES acad.subjects,
  valid_from_period int REFERENCES acad.assessment_periods,
  valid_to_period int REFERENCES acad.assessment_periods,
  UNIQUE (class_id, subject_id, teacher_id)
);

-- ============ ASSESSMENTS & MARKS ============
CREATE TABLE IF NOT EXISTS assess.assessments (               -- periodic-report cell OR a teacher-added extra test
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  origin assess.assessment_origin NOT NULL DEFAULT 'TEMPLATE',
  assessment_type assess.assessment_type NOT NULL DEFAULT 'PERIODIC',
  title text NOT NULL,                          -- 'MATH — Periodic Report 2' / 'Algebra test 1'
  class_id int NOT NULL REFERENCES acad.classes,
  term_id smallint NOT NULL REFERENCES acad.terms,
  assessment_period_id int REFERENCES acad.assessment_periods,   -- NULL for teacher-added tests
  template_column_id int REFERENCES assess.template_columns,     -- NULL for teacher-added tests
  subject_id int NOT NULL REFERENCES acad.subjects,
  teacher_assignment_id uuid REFERENCES people.teacher_assignments,
  held_on date,
  conducted_at timestamptz,
  max_mark numeric(6,2) NOT NULL CHECK (max_mark > 0),      -- frozen snapshot at generation/creation
  entry_max numeric(6,2),
  counts_in_total boolean NOT NULL DEFAULT true,            -- periodic sheet total (legacy behaviour)
  eligible_for_final boolean NOT NULL DEFAULT true,         -- may appear in a final-report selection
  state assess.workflow_state NOT NULL DEFAULT 'NOT_ENTERED',
  created_by uuid REFERENCES iam.users, created_at timestamptz NOT NULL DEFAULT now(),
  submitted_at timestamptz, verified_at timestamptz, locked_at timestamptz,
  row_version int NOT NULL DEFAULT 1,
  CHECK ( (origin = 'TEMPLATE'      AND assessment_period_id IS NOT NULL AND template_column_id IS NOT NULL)
       OR (origin = 'TEACHER_ADDED' AND teacher_assignment_id IS NOT NULL) )
);

CREATE UNIQUE INDEX IF NOT EXISTS assessments_one_per_template_cell
  ON assess.assessments (class_id, assessment_period_id, template_column_id) WHERE origin = 'TEMPLATE';
CREATE INDEX IF NOT EXISTS assessments_class_subject_term ON assess.assessments (class_id, subject_id, term_id);
CREATE INDEX IF NOT EXISTS assessments_teacher ON assess.assessments (teacher_assignment_id);

CREATE TABLE IF NOT EXISTS assess.marks (
  assessment_id uuid NOT NULL REFERENCES assess.assessments ON DELETE CASCADE,
  enrollment_id uuid NOT NULL REFERENCES people.enrollments,
  entered_value numeric(7,2),                  -- as typed (entry_max scale); NULL = not entered (NOT zero)
  score numeric(7,3),                          -- scaled to assessment.max_mark; keeps hidden decimals the sheets show rounded
  flag assess.mark_flag NOT NULL DEFAULT 'PRESENT',
  comment text,
  entered_by uuid REFERENCES iam.users,
  updated_at timestamptz NOT NULL DEFAULT now(),
  row_version int NOT NULL DEFAULT 1,
  PRIMARY KEY (assessment_id, enrollment_id),
  CHECK (entered_value IS NULL OR entered_value >= 0)
);

CREATE TABLE IF NOT EXISTS assess.mark_changes (              -- append-only; every edit after SUBMITTED, plus all edits when locked
  id bigserial PRIMARY KEY,
  assessment_id uuid NOT NULL, enrollment_id uuid NOT NULL,
  old_value numeric(7,3), new_value numeric(7,3),
  old_flag assess.mark_flag, new_flag assess.mark_flag,
  reason text, state_at_change assess.workflow_state NOT NULL,
  changed_by uuid NOT NULL REFERENCES iam.users,
  changed_at timestamptz NOT NULL DEFAULT now(),
  authorised_by uuid REFERENCES iam.users
);

CREATE TABLE IF NOT EXISTS assess.approvals (                 -- workflow transitions (history of state machine)
  id bigserial PRIMARY KEY,
  assessment_id uuid REFERENCES assess.assessments,
  class_id int REFERENCES acad.classes,
  assessment_period_id int REFERENCES acad.assessment_periods,
  from_state assess.workflow_state, to_state assess.workflow_state NOT NULL,
  actor_id uuid NOT NULL REFERENCES iam.users,
  note text, acted_at timestamptz NOT NULL DEFAULT now()
);

-- ============ FINAL-REPORT MARK SELECTION (teacher chooses what counts) ============
CREATE TABLE IF NOT EXISTS assess.final_mark_selections (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  class_id int NOT NULL REFERENCES acad.classes,
  term_id smallint NOT NULL REFERENCES acad.terms,
  subject_id int NOT NULL REFERENCES acad.subjects,
  teacher_assignment_id uuid NOT NULL REFERENCES people.teacher_assignments,
  method assess.selection_method NOT NULL DEFAULT 'AVERAGE',
  best_n smallint CHECK (best_n IS NULL OR best_n >= 1),   -- for BEST_N
  contributes_max numeric(6,2) NOT NULL CHECK (contributes_max > 0), -- marks this subject adds to the final report
  justification text,                                      -- teacher's reason (audited)
  state assess.workflow_state NOT NULL DEFAULT 'DRAFT',
  submitted_at timestamptz, verified_by uuid REFERENCES iam.users, verified_at timestamptz,
  row_version int NOT NULL DEFAULT 1,
  UNIQUE (class_id, term_id, subject_id)
);

CREATE TABLE IF NOT EXISTS assess.final_mark_selection_items (
  selection_id uuid REFERENCES assess.final_mark_selections ON DELETE CASCADE,
  assessment_id uuid REFERENCES assess.assessments,
  weight numeric(6,4),                                     -- for WEIGHTED; NULL otherwise
  PRIMARY KEY (selection_id, assessment_id)
);

CREATE TABLE IF NOT EXISTS assess.final_mark_student_overrides (
  selection_id uuid REFERENCES assess.final_mark_selections ON DELETE CASCADE,
  enrollment_id uuid REFERENCES people.enrollments,
  assessment_id uuid REFERENCES assess.assessments,
  is_included boolean NOT NULL,
  reason text NOT NULL, decided_by uuid NOT NULL REFERENCES iam.users, decided_at timestamptz DEFAULT now(),
  PRIMARY KEY (selection_id, enrollment_id, assessment_id)
);

-- ============ GRADING / CALCULATION CONFIG ============
CREATE TABLE IF NOT EXISTS result.grading_scales (
  id serial PRIMARY KEY,
  name text NOT NULL, applies_to text NOT NULL CHECK (applies_to IN ('OVERALL','SUBJECT')),
  academic_year_id smallint REFERENCES acad.academic_years,
  pass_threshold numeric(5,2),                 -- UNCONFIRMED
  is_confirmed boolean NOT NULL DEFAULT false
);

CREATE TABLE IF NOT EXISTS result.grade_boundaries (
  scale_id int REFERENCES result.grading_scales ON DELETE CASCADE,
  grade text NOT NULL, min_pct numeric(5,2) NOT NULL, max_pct numeric(6,2),
  description text, is_pass boolean,
  PRIMARY KEY (scale_id, grade)
);

CREATE TABLE IF NOT EXISTS result.calculation_profiles (
  id serial PRIMARY KEY,
  name text NOT NULL, academic_year_id smallint REFERENCES acad.academic_years,
  method text NOT NULL DEFAULT 'RAW_SUM' CHECK (method IN ('RAW_SUM','WEIGHTED')),
  missing_policy result.missing_policy NOT NULL DEFAULT 'BLOCK_RESULT',
  absent_policy result.missing_policy NOT NULL DEFAULT 'BLOCK_RESULT',
  rounding_dp smallint NOT NULL DEFAULT 1,
  rank_method result.rank_method NOT NULL DEFAULT 'COMPETITION',
  rank_basis result.rank_basis NOT NULL DEFAULT 'TOTAL',
  rank_scope text NOT NULL DEFAULT 'CLASS' CHECK (rank_scope IN ('CLASS','COMBINATION','LEVEL')),
  rank_include_zero_students boolean NOT NULL DEFAULT false,
  denominator_rule text NOT NULL DEFAULT 'SUM_OF_ENABLED_MAX',
  grading_scale_id int REFERENCES result.grading_scales,
  is_confirmed boolean NOT NULL DEFAULT false
);

-- ============ RESULTS (immutable snapshots) ============
CREATE TABLE IF NOT EXISTS result.result_runs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  class_id int NOT NULL REFERENCES acad.classes,
  assessment_period_id int NOT NULL REFERENCES acad.assessment_periods,
  calculation_profile_id int NOT NULL REFERENCES result.calculation_profiles,
  status result.run_status NOT NULL DEFAULT 'PREVIEW',
  input_hash text NOT NULL,                    -- hash of marks+config; detects stale results
  class_size int NOT NULL,
  computed_by uuid REFERENCES iam.users, computed_at timestamptz NOT NULL DEFAULT now(),
  verified_by uuid REFERENCES iam.users, verified_at timestamptz,
  approved_by uuid REFERENCES iam.users, approved_at timestamptz,
  published_by uuid REFERENCES iam.users, published_at timestamptz
);

CREATE UNIQUE INDEX IF NOT EXISTS one_live_run_per_class_period
  ON result.result_runs (class_id, assessment_period_id)
  WHERE status IN ('VERIFIED','APPROVED','PUBLISHED');

CREATE TABLE IF NOT EXISTS result.student_period_results (
  run_id uuid REFERENCES result.result_runs ON DELETE CASCADE,
  enrollment_id uuid REFERENCES people.enrollments,
  total_obtained numeric(8,3), total_possible numeric(8,2) NOT NULL,
  percentage numeric(6,3), grade text,
  rank int, is_complete boolean NOT NULL, missing_count int NOT NULL DEFAULT 0,
  pass_fail boolean,
  PRIMARY KEY (run_id, enrollment_id)
);

CREATE TABLE IF NOT EXISTS result.student_subject_results (
  run_id uuid, enrollment_id uuid,
  assessment_id uuid NOT NULL REFERENCES assess.assessments,
  subject_id int NOT NULL REFERENCES acad.subjects,
  score numeric(7,3), max_mark numeric(6,2) NOT NULL, percentage numeric(6,3),
  grade text, subject_rank int, flag assess.mark_flag,
  PRIMARY KEY (run_id, enrollment_id, assessment_id),
  FOREIGN KEY (run_id, enrollment_id) REFERENCES result.student_period_results ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS result.term_aggregation_rules (
  id serial PRIMARY KEY,
  academic_year_id smallint REFERENCES acad.academic_years,
  level_id smallint REFERENCES acad.levels,             -- NULL = all levels
  combination_id smallint REFERENCES acad.combinations, -- NULL = all combinations
  name text NOT NULL,
  per_subject boolean NOT NULL DEFAULT true,
  is_confirmed boolean NOT NULL DEFAULT false
);

CREATE TABLE IF NOT EXISTS result.term_rule_components (
  rule_id int REFERENCES result.term_aggregation_rules ON DELETE CASCADE,
  source result.term_source NOT NULL,
  weight_pct numeric(5,2) NOT NULL CHECK (weight_pct > 0 AND weight_pct <= 100),
  required boolean NOT NULL DEFAULT true,
  PRIMARY KEY (rule_id, source)
);

CREATE TABLE IF NOT EXISTS result.term_results (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  term_id smallint NOT NULL REFERENCES acad.terms,
  enrollment_id uuid NOT NULL REFERENCES people.enrollments,
  rule_id int NOT NULL REFERENCES result.term_aggregation_rules,
  exam_run_id uuid REFERENCES result.result_runs,
  total numeric(8,3), total_possible numeric(8,2), percentage numeric(6,3),
  grade text, rank int, class_size int,
  is_complete boolean NOT NULL DEFAULT false,
  status result.run_status NOT NULL DEFAULT 'PREVIEW',
  UNIQUE (term_id, enrollment_id)
);

CREATE TABLE IF NOT EXISTS result.term_subject_components (
  term_result_id uuid REFERENCES result.term_results ON DELETE CASCADE,
  subject_id int REFERENCES acad.subjects,
  source result.term_source,
  selection_id uuid REFERENCES assess.final_mark_selections,
  inputs jsonb NOT NULL,                         -- [{assessment_id,title,score,max}] frozen snapshot
  score numeric(7,3), max_mark numeric(6,2), weight_pct numeric(5,2),
  PRIMARY KEY (term_result_id, subject_id, source)
);

CREATE TABLE IF NOT EXISTS result.term_subject_results (
  term_result_id uuid REFERENCES result.term_results ON DELETE CASCADE,
  subject_id int REFERENCES acad.subjects,
  final_score numeric(7,3), final_max numeric(6,2), percentage numeric(6,3), grade text, subject_rank int,
  PRIMARY KEY (term_result_id, subject_id)
);

-- ============ REPORTS ============
CREATE TABLE IF NOT EXISTS report.report_templates (
  id serial PRIMARY KEY, name text NOT NULL, html_template text NOT NULL, css text,
  config jsonb NOT NULL DEFAULT '{}'::jsonb,   -- visible columns, remark roles, signature blocks
  version int NOT NULL DEFAULT 1, is_active boolean NOT NULL DEFAULT false
);

CREATE TABLE IF NOT EXISTS report.report_cards (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  enrollment_id uuid NOT NULL REFERENCES people.enrollments,
  term_id smallint REFERENCES acad.terms,
  assessment_period_id int REFERENCES acad.assessment_periods, -- set for a periodic report card
  term_result_id uuid REFERENCES result.term_results,           -- set for an end-of-term report card
  run_id uuid REFERENCES result.result_runs,
  template_id int NOT NULL REFERENCES report.report_templates,
  CHECK (run_id IS NOT NULL OR term_result_id IS NOT NULL),
  pdf_object_key text, pdf_sha256 text,
  generated_by uuid REFERENCES iam.users, generated_at timestamptz,
  UNIQUE (enrollment_id, run_id, term_result_id, template_id)
);

CREATE TABLE IF NOT EXISTS report.report_card_remarks (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  enrollment_id uuid NOT NULL REFERENCES people.enrollments,
  assessment_period_id int NOT NULL REFERENCES acad.assessment_periods,
  role report.remark_role NOT NULL,
  subject_id int REFERENCES acad.subjects,
  body text NOT NULL, author_id uuid NOT NULL REFERENCES iam.users,
  updated_at timestamptz NOT NULL DEFAULT now()
);

-- ============ DISCIPLINE / ATTENDANCE (kept apart from marks) ============
CREATE TABLE IF NOT EXISTS people.attendance (
  enrollment_id uuid REFERENCES people.enrollments, assessment_period_id int REFERENCES acad.assessment_periods,
  days_present smallint, days_absent smallint, recorded_by uuid REFERENCES iam.users,
  PRIMARY KEY (enrollment_id, assessment_period_id)
);

CREATE TABLE IF NOT EXISTS people.discipline_records (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  enrollment_id uuid NOT NULL REFERENCES people.enrollments,
  occurred_on date NOT NULL, category text, description text,
  conduct_grade text, recorded_by uuid NOT NULL REFERENCES iam.users
);

-- ============ OPS ============
CREATE TABLE IF NOT EXISTS ops.import_batches (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  kind text NOT NULL CHECK (kind IN ('STUDENTS','TEACHERS','ENROLLMENTS','ASSIGNMENTS','MARKS','LEGACY_SHEET')),
  filename text, file_sha256 text, status text NOT NULL DEFAULT 'PREVIEW',
  column_mapping jsonb, summary jsonb, created_by uuid REFERENCES iam.users, created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ops.import_rows (
  batch_id uuid REFERENCES ops.import_batches ON DELETE CASCADE, row_no int,
  raw jsonb NOT NULL, errors jsonb, accepted boolean, PRIMARY KEY (batch_id, row_no)
);

CREATE TABLE IF NOT EXISTS ops.notifications (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES iam.users,
  kind text NOT NULL, payload jsonb NOT NULL, read_at timestamptz, created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ops.audit_logs (                   -- append-only (REVOKE UPDATE, DELETE); optional hash chain
  id bigserial PRIMARY KEY,
  at timestamptz NOT NULL DEFAULT now(),
  actor_id uuid, actor_role text, ip inet,
  action text NOT NULL, entity text NOT NULL, entity_id text,
  before jsonb, after jsonb, reason text,
  prev_hash text, row_hash text
);

CREATE INDEX IF NOT EXISTS audit_entity ON ops.audit_logs (entity, entity_id, at DESC);

CREATE TABLE IF NOT EXISTS ops.jobs (                         -- background jobs: bulk PDF, recalculation, imports
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), kind text NOT NULL, params jsonb,
  status text NOT NULL DEFAULT 'QUEUED', progress int DEFAULT 0, result_key text, error text,
  created_by uuid REFERENCES iam.users, created_at timestamptz DEFAULT now(), finished_at timestamptz
);

-- ============ TRIGGERS & PROCEDURES ============

-- Score <= max_mark trigger
CREATE OR REPLACE FUNCTION assess.fn_check_mark_score()
RETURNS TRIGGER AS $$
DECLARE
    v_max numeric(6,2);
BEGIN
    IF NEW.score IS NOT NULL THEN
        SELECT max_mark INTO v_max FROM assess.assessments WHERE id = NEW.assessment_id;
        IF NEW.score < 0 THEN
            RAISE EXCEPTION 'Mark score cannot be negative (score: %)', NEW.score;
        END IF;
        IF NEW.score > v_max THEN
            RAISE EXCEPTION 'Mark score % exceeds assessment maximum of %', NEW.score, v_max;
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_check_mark_score ON assess.marks;
CREATE TRIGGER trg_check_mark_score
BEFORE INSERT OR UPDATE ON assess.marks
FOR EACH ROW EXECUTE FUNCTION assess.fn_check_mark_score();

-- Guard mark writes when assessment is submitted, verified, approved or published
CREATE OR REPLACE FUNCTION assess.fn_guard_mark_edits_by_workflow()
RETURNS TRIGGER AS $$
DECLARE
    v_state assess.workflow_state;
BEGIN
    SELECT state INTO v_state FROM assess.assessments WHERE id = NEW.assessment_id;
    IF v_state IN ('SUBMITTED', 'UNDER_REVIEW', 'VERIFIED', 'APPROVED', 'PUBLISHED') THEN
        RAISE EXCEPTION 'Cannot edit marks for assessment in state % without reopening', v_state;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_guard_mark_edits ON assess.marks;
CREATE TRIGGER trg_guard_mark_edits
BEFORE INSERT OR UPDATE ON assess.marks
FOR EACH ROW EXECUTE FUNCTION assess.fn_guard_mark_edits_by_workflow();

-- Verify term rule component weights sum to 100
CREATE OR REPLACE FUNCTION result.fn_check_term_weights()
RETURNS TRIGGER AS $$
DECLARE
    v_sum numeric(6,2);
BEGIN
    SELECT COALESCE(SUM(weight_pct), 0) INTO v_sum
    FROM result.term_rule_components
    WHERE rule_id = NEW.rule_id AND source != NEW.source;
    
    v_sum := v_sum + NEW.weight_pct;
    
    IF v_sum > 100.00 THEN
        RAISE EXCEPTION 'Sum of term rule component weights exceeds 100%% (current sum: %)', v_sum;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_check_term_weights ON result.term_rule_components;
CREATE TRIGGER trg_check_term_weights
BEFORE INSERT OR UPDATE ON result.term_rule_components
FOR EACH ROW EXECUTE FUNCTION result.fn_check_term_weights();
