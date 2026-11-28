-- ==============================================================================
-- TTC SAVE Academic Marks & Report System — Reference Database Schema
-- Target: PostgreSQL 16
-- Schemas: iam, acad, people, assess, result, report, ops
-- ==============================================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create Schemas
CREATE SCHEMA IF NOT EXISTS iam;
CREATE SCHEMA IF NOT EXISTS acad;
CREATE SCHEMA IF NOT EXISTS people;
CREATE SCHEMA IF NOT EXISTS assess;
CREATE SCHEMA IF NOT EXISTS result;
CREATE SCHEMA IF NOT EXISTS report;
CREATE SCHEMA IF NOT EXISTS ops;

-- ==============================================================================
-- 1. IAM SCHEMA
-- ==============================================================================

CREATE TABLE iam.users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    locked_until TIMESTAMPTZ,
    failed_logins INT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE iam.roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE iam.permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    module VARCHAR(50) NOT NULL,
    description TEXT
);

CREATE TABLE iam.user_roles (
    user_id UUID NOT NULL REFERENCES iam.users(id) ON DELETE CASCADE,
    role_id UUID NOT NULL REFERENCES iam.roles(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, role_id)
);

CREATE TABLE iam.role_permissions (
    role_id UUID NOT NULL REFERENCES iam.roles(id) ON DELETE CASCADE,
    permission_id UUID NOT NULL REFERENCES iam.permissions(id) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_id)
);

CREATE TABLE iam.refresh_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES iam.users(id) ON DELETE CASCADE,
    token_hash VARCHAR(255) NOT NULL UNIQUE,
    family_id UUID NOT NULL,
    is_revoked BOOLEAN NOT NULL DEFAULT FALSE,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_refresh_tokens_family ON iam.refresh_tokens(family_id);
CREATE INDEX idx_refresh_tokens_user ON iam.refresh_tokens(user_id);

CREATE TABLE iam.login_attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL,
    ip_address VARCHAR(45) NOT NULL,
    success BOOLEAN NOT NULL,
    attempt_time TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_login_attempts_email_time ON iam.login_attempts(email, attempt_time);

-- ==============================================================================
-- 2. ACAD SCHEMA
-- ==============================================================================

CREATE TABLE acad.academic_years (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(20) NOT NULL UNIQUE, -- e.g. "2026/2027"
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE acad.terms (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    academic_year_id UUID NOT NULL REFERENCES acad.academic_years(id) ON DELETE CASCADE,
    name VARCHAR(50) NOT NULL, -- "Term 1", "Term 2", "Term 3"
    term_number INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (academic_year_id, term_number)
);

CREATE TYPE acad.period_kind AS ENUM ('PERIODIC', 'END_TERM_EXAM');

CREATE TABLE acad.assessment_periods (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    term_id UUID NOT NULL REFERENCES acad.terms(id) ON DELETE CASCADE,
    name VARCHAR(50) NOT NULL, -- "PR1", "PR2", "PR3", "Exam"
    period_number INT NOT NULL,
    kind acad.period_kind NOT NULL DEFAULT 'PERIODIC',
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (term_id, name)
);

CREATE TABLE acad.levels (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(10) NOT NULL UNIQUE, -- "Y1", "Y2", "Y3"
    name VARCHAR(50) NOT NULL,         -- "Year 1", "Year 2", "Year 3"
    level_order INT NOT NULL UNIQUE
);

CREATE TABLE acad.combinations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(20) NOT NULL UNIQUE, -- "MSE", "SSLE", "ECDLPE", "SME", "SSE", "LE", "ECLPE"
    name VARCHAR(150) NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE acad.classes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(50) NOT NULL, -- e.g. "1 MSE A", "2 SME A", "3 ECLPE"
    level_id UUID NOT NULL REFERENCES acad.levels(id),
    combination_id UUID NOT NULL REFERENCES acad.combinations(id),
    stream VARCHAR(10) NOT NULL DEFAULT 'A',
    academic_year_id UUID NOT NULL REFERENCES acad.academic_years(id),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (name, academic_year_id)
);

CREATE TABLE acad.subjects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(50) NOT NULL UNIQUE, -- e.g. "MATH", "PHY", "BIO", "G_REL"
    name VARCHAR(150),                -- Nullable until confirmed by school
    department VARCHAR(100),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE acad.subject_aliases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    subject_id UUID NOT NULL REFERENCES acad.subjects(id) ON DELETE CASCADE,
    raw_header VARCHAR(100) NOT NULL UNIQUE, -- e.g. "G&RELIGIOUS STUDY", "French"
    notes TEXT
);

-- ==============================================================================
-- 3. PEOPLE SCHEMA
-- ==============================================================================

CREATE TABLE people.students (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    admission_number VARCHAR(50) NOT NULL UNIQUE,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    gender VARCHAR(10),
    date_of_birth DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',
    user_id UUID UNIQUE REFERENCES iam.users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE people.teachers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES iam.users(id) ON DELETE CASCADE,
    staff_code VARCHAR(50) UNIQUE,
    phone VARCHAR(50),
    specialization VARCHAR(150),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE acad.enrollments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES people.students(id) ON DELETE RESTRICT,
    class_id UUID NOT NULL REFERENCES acad.classes(id) ON DELETE RESTRICT,
    academic_year_id UUID NOT NULL REFERENCES acad.academic_years(id) ON DELETE RESTRICT,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE', -- ACTIVE, TRANSFERRED, REPEATING
    enrolled_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (student_id, academic_year_id)
);

CREATE INDEX idx_enrollments_class ON acad.enrollments(class_id);

CREATE TABLE acad.teacher_assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    teacher_id UUID NOT NULL REFERENCES people.teachers(id) ON DELETE CASCADE,
    class_id UUID NOT NULL REFERENCES acad.classes(id) ON DELETE CASCADE,
    subject_id UUID NOT NULL REFERENCES acad.subjects(id) ON DELETE CASCADE,
    academic_year_id UUID NOT NULL REFERENCES acad.academic_years(id) ON DELETE CASCADE,
    UNIQUE (teacher_id, class_id, subject_id, academic_year_id)
);

-- ==============================================================================
-- 4. ASSESS SCHEMA
-- ==============================================================================

CREATE TABLE assess.assessment_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(150) NOT NULL,
    level_id UUID NOT NULL REFERENCES acad.levels(id),
    combination_id UUID NOT NULL REFERENCES acad.combinations(id),
    period_kind acad.period_kind NOT NULL DEFAULT 'PERIODIC',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (level_id, combination_id, period_kind)
);

CREATE TABLE assess.template_columns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_id UUID NOT NULL REFERENCES assess.assessment_templates(id) ON DELETE CASCADE,
    subject_id UUID NOT NULL REFERENCES acad.subjects(id),
    default_max_mark DECIMAL(6,2) NOT NULL CHECK (default_max_mark > 0),
    display_order INT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (template_id, subject_id),
    UNIQUE (template_id, display_order)
);

CREATE TABLE assess.template_period_overrides (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_column_id UUID NOT NULL REFERENCES assess.template_columns(id) ON DELETE CASCADE,
    period_id UUID NOT NULL REFERENCES acad.assessment_periods(id) ON DELETE CASCADE,
    override_max_mark DECIMAL(6,2) NOT NULL CHECK (override_max_mark > 0),
    UNIQUE (template_column_id, period_id)
);

CREATE TABLE assess.class_templates (
    class_id UUID NOT NULL REFERENCES acad.classes(id) ON DELETE CASCADE,
    template_id UUID NOT NULL REFERENCES assess.assessment_templates(id) ON DELETE CASCADE,
    period_kind acad.period_kind NOT NULL,
    PRIMARY KEY (class_id, period_kind)
);

CREATE TYPE assess.assessment_origin AS ENUM ('TEMPLATE', 'TEACHER_ADDED');
CREATE TYPE assess.workflow_state AS ENUM (
    'NOT_ENTERED', 'DRAFT', 'SUBMITTED', 'UNDER_REVIEW', 'RETURNED', 'VERIFIED', 'APPROVED', 'PUBLISHED'
);

CREATE TABLE assess.assessments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    class_id UUID NOT NULL REFERENCES acad.classes(id),
    subject_id UUID NOT NULL REFERENCES acad.subjects(id),
    period_id UUID REFERENCES acad.assessment_periods(id),
    term_id UUID NOT NULL REFERENCES acad.terms(id),
    academic_year_id UUID NOT NULL REFERENCES acad.academic_years(id),
    title VARCHAR(150) NOT NULL,
    origin assess.assessment_origin NOT NULL DEFAULT 'TEMPLATE',
    max_mark DECIMAL(6,2) NOT NULL CHECK (max_mark > 0),
    entry_max DECIMAL(6,2),
    state assess.workflow_state NOT NULL DEFAULT 'NOT_ENTERED',
    eligible_for_final BOOLEAN NOT NULL DEFAULT TRUE,
    row_version INT NOT NULL DEFAULT 1,
    created_by UUID REFERENCES iam.users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_assessments_lookup ON assess.assessments(class_id, subject_id, period_id);

CREATE TYPE assess.mark_flag AS ENUM ('PRESENT', 'ABSENT', 'EXCUSED', 'EXEMPT', 'MALPRACTICE');

CREATE TABLE assess.marks (
    assessment_id UUID NOT NULL REFERENCES assess.assessments(id) ON DELETE CASCADE,
    enrollment_id UUID NOT NULL REFERENCES acad.enrollments(id) ON DELETE CASCADE,
    entered_value VARCHAR(50),
    score DECIMAL(6,3),
    flag assess.mark_flag NOT NULL DEFAULT 'PRESENT',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (assessment_id, enrollment_id)
);

CREATE TABLE assess.mark_changes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    assessment_id UUID NOT NULL REFERENCES assess.assessments(id),
    enrollment_id UUID NOT NULL REFERENCES acad.enrollments(id),
    old_score DECIMAL(6,3),
    new_score DECIMAL(6,3),
    old_flag assess.mark_flag,
    new_flag assess.mark_flag,
    reason TEXT NOT NULL,
    changed_by UUID NOT NULL REFERENCES iam.users(id),
    authorised_by UUID NOT NULL REFERENCES iam.users(id),
    changed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TYPE assess.selection_method AS ENUM ('SINGLE', 'AVERAGE', 'SUM', 'BEST_N', 'WEIGHTED');

CREATE TABLE assess.final_mark_selections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    class_id UUID NOT NULL REFERENCES acad.classes(id),
    subject_id UUID NOT NULL REFERENCES acad.subjects(id),
    term_id UUID NOT NULL REFERENCES acad.terms(id),
    method assess.selection_method NOT NULL DEFAULT 'AVERAGE',
    contributes_max DECIMAL(6,2) NOT NULL CHECK (contributes_max > 0),
    justification TEXT NOT NULL,
    state assess.workflow_state NOT NULL DEFAULT 'DRAFT',
    best_n_count INT,
    created_by UUID NOT NULL REFERENCES iam.users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (class_id, subject_id, term_id)
);

CREATE TABLE assess.final_mark_selection_items (
    selection_id UUID NOT NULL REFERENCES assess.final_mark_selections(id) ON DELETE CASCADE,
    assessment_id UUID NOT NULL REFERENCES assess.assessments(id) ON DELETE RESTRICT,
    weight DECIMAL(5,2),
    PRIMARY KEY (selection_id, assessment_id)
);

CREATE TABLE assess.final_mark_selection_overrides (
    selection_id UUID NOT NULL REFERENCES assess.final_mark_selections(id) ON DELETE CASCADE,
    enrollment_id UUID NOT NULL REFERENCES acad.enrollments(id) ON DELETE CASCADE,
    assessment_id UUID NOT NULL REFERENCES assess.assessments(id) ON DELETE RESTRICT,
    override_score DECIMAL(6,3) NOT NULL,
    reason TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (selection_id, enrollment_id, assessment_id)
);

CREATE TABLE assess.approvals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_type VARCHAR(50) NOT NULL, -- "ASSESSMENT", "SELECTION", "RESULT_RUN", "TERM_RESULT"
    entity_id UUID NOT NULL,
    from_state VARCHAR(50) NOT NULL,
    to_state VARCHAR(50) NOT NULL,
    actor_id UUID NOT NULL REFERENCES iam.users(id),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ==============================================================================
-- 5. RESULT SCHEMA
-- ==============================================================================

CREATE TABLE result.calculation_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL UNIQUE,
    missing_mark_policy VARCHAR(50) NOT NULL DEFAULT 'BLOCK_RESULT', -- BLOCK_RESULT, ZERO, EXCLUDE_FROM_DENOMINATOR
    decimal_places INT NOT NULL DEFAULT 1,
    rounding_mode VARCHAR(20) NOT NULL DEFAULT 'ROUND_HALF_UP',
    ranking_method VARCHAR(20) NOT NULL DEFAULT 'COMPETITION', -- COMPETITION, DENSE
    ranking_basis VARCHAR(20) NOT NULL DEFAULT 'TOTAL',         -- TOTAL, PERCENTAGE
    ranking_scope VARCHAR(20) NOT NULL DEFAULT 'CLASS',         -- CLASS, COMBINATION, LEVEL
    is_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE result.grading_scales (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL UNIQUE,
    is_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE result.grade_boundaries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    grading_scale_id UUID NOT NULL REFERENCES result.grading_scales(id) ON DELETE CASCADE,
    grade VARCHAR(10) NOT NULL,
    min_percentage DECIMAL(5,2) NOT NULL, -- lower inclusive
    max_percentage DECIMAL(5,2) NOT NULL,
    display_order INT NOT NULL,
    description VARCHAR(50),
    UNIQUE (grading_scale_id, grade)
);

CREATE TABLE result.result_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    class_id UUID NOT NULL REFERENCES acad.classes(id),
    period_id UUID NOT NULL REFERENCES acad.assessment_periods(id),
    profile_id UUID NOT NULL REFERENCES result.calculation_profiles(id),
    grading_scale_id UUID NOT NULL REFERENCES result.grading_scales(id),
    is_live BOOLEAN NOT NULL DEFAULT TRUE,
    inputs_snapshot JSONB NOT NULL,
    executed_by UUID NOT NULL REFERENCES iam.users(id),
    executed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Unique constraint ensuring only one live run per class + period
CREATE UNIQUE INDEX uq_live_result_run ON result.result_runs(class_id, period_id) WHERE is_live = TRUE;

CREATE TABLE result.student_period_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    result_run_id UUID NOT NULL REFERENCES result.result_runs(id) ON DELETE CASCADE,
    enrollment_id UUID NOT NULL REFERENCES acad.enrollments(id),
    total_score DECIMAL(8,3),
    total_possible DECIMAL(8,3) NOT NULL,
    percentage DECIMAL(5,1),
    grade VARCHAR(10),
    rank INT,
    missing_count INT NOT NULL DEFAULT 0,
    completeness_status VARCHAR(20) NOT NULL, -- COMPLETE, INCOMPLETE, BLOCKED
    PRIMARY KEY (result_run_id, enrollment_id)
);

CREATE TABLE result.student_subject_results (
    result_run_id UUID NOT NULL REFERENCES result.result_runs(id) ON DELETE CASCADE,
    enrollment_id UUID NOT NULL REFERENCES acad.enrollments(id),
    subject_id UUID NOT NULL REFERENCES acad.subjects(id),
    assessment_id UUID REFERENCES assess.assessments(id),
    score DECIMAL(6,3),
    max_mark DECIMAL(6,2) NOT NULL,
    flag assess.mark_flag NOT NULL DEFAULT 'PRESENT',
    PRIMARY KEY (result_run_id, enrollment_id, subject_id)
);

CREATE TABLE result.term_aggregation_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    academic_year_id UUID NOT NULL REFERENCES acad.academic_years(id),
    term_id UUID NOT NULL REFERENCES acad.terms(id),
    is_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TYPE result.term_component_source AS ENUM ('SELECTED_MARKS', 'PERIODIC_ALL', 'EXAM');

CREATE TABLE result.term_rule_components (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_id UUID NOT NULL REFERENCES result.term_aggregation_rules(id) ON DELETE CASCADE,
    source result.term_component_source NOT NULL,
    weight DECIMAL(5,2) NOT NULL CHECK (weight >= 0 AND weight <= 100),
    UNIQUE (rule_id, source)
);

CREATE TABLE result.term_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    class_id UUID NOT NULL REFERENCES acad.classes(id),
    term_id UUID NOT NULL REFERENCES acad.terms(id),
    rule_id UUID NOT NULL REFERENCES result.term_aggregation_rules(id),
    enrollment_id UUID NOT NULL REFERENCES acad.enrollments(id),
    total_score DECIMAL(8,3),
    total_possible DECIMAL(8,3) NOT NULL,
    percentage DECIMAL(5,1),
    grade VARCHAR(10),
    rank INT,
    state assess.workflow_state NOT NULL DEFAULT 'DRAFT',
    inputs_snapshot JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (class_id, term_id, enrollment_id)
);

CREATE TABLE result.term_subject_results (
    term_result_id UUID NOT NULL REFERENCES result.term_results(id) ON DELETE CASCADE,
    subject_id UUID NOT NULL REFERENCES acad.subjects(id),
    ca_score DECIMAL(6,3),
    ca_max DECIMAL(6,2),
    exam_score DECIMAL(6,3),
    exam_max DECIMAL(6,2),
    final_score DECIMAL(6,3),
    final_max DECIMAL(6,2),
    percentage DECIMAL(5,1),
    grade VARCHAR(10),
    PRIMARY KEY (term_result_id, subject_id)
);

-- ==============================================================================
-- 6. REPORT SCHEMA
-- ==============================================================================

CREATE TABLE report.report_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL UNIQUE,
    template_content TEXT NOT NULL,
    css_content TEXT,
    is_default BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE report.report_cards (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    term_result_id UUID REFERENCES result.term_results(id) ON DELETE CASCADE,
    period_result_id UUID REFERENCES result.result_runs(id) ON DELETE CASCADE,
    enrollment_id UUID NOT NULL REFERENCES acad.enrollments(id),
    file_path VARCHAR(255) NOT NULL,
    sha256_hash VARCHAR(64) NOT NULL,
    generated_by UUID NOT NULL REFERENCES iam.users(id),
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE report.report_card_remarks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_card_id UUID NOT NULL REFERENCES report.report_cards(id) ON DELETE CASCADE,
    role_code VARCHAR(50) NOT NULL, -- TEACHER, DEAN_STUDIES, DEAN_DISCIPLINE, PRINCIPAL
    author_id UUID NOT NULL REFERENCES iam.users(id),
    remark TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ==============================================================================
-- 7. OPS SCHEMA
-- ==============================================================================

CREATE TABLE ops.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES iam.users(id),
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100) NOT NULL,
    resource_id UUID,
    payload_before JSONB,
    payload_after JSONB,
    ip_address VARCHAR(45),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_resource ON ops.audit_logs(resource_type, resource_id);
CREATE INDEX idx_audit_action_time ON ops.audit_logs(action, created_at);

CREATE TABLE ops.school_settings (
    key VARCHAR(100) PRIMARY KEY,
    value JSONB NOT NULL,
    description TEXT,
    is_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ops.jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_type VARCHAR(100) NOT NULL,
    payload JSONB NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING', -- PENDING, RUNNING, COMPLETED, FAILED
    error_message TEXT,
    attempts INT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ
);

CREATE INDEX idx_ops_jobs_queue ON ops.jobs(status, created_at) WHERE status = 'PENDING';

CREATE TABLE ops.import_batches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_type VARCHAR(50) NOT NULL, -- STUDENTS, TEACHERS, MARKS, LEGACY_SHEET
    file_name VARCHAR(255) NOT NULL,
    total_rows INT NOT NULL DEFAULT 0,
    valid_rows INT NOT NULL DEFAULT 0,
    rejected_rows INT NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'PREVIEW', -- PREVIEW, COMMITTED, CANCELLED
    created_by UUID NOT NULL REFERENCES iam.users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ops.import_rows (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_id UUID NOT NULL REFERENCES ops.import_batches(id) ON DELETE CASCADE,
    row_number INT NOT NULL,
    raw_data JSONB NOT NULL,
    parsed_data JSONB,
    is_valid BOOLEAN NOT NULL DEFAULT TRUE,
    validation_error TEXT
);

-- ==============================================================================
-- 8. TRIGGERS & PROCEDURES
-- ==============================================================================

-- Trigger 1: Score validity check against assessment max_mark
CREATE OR REPLACE FUNCTION assess.fn_check_mark_score()
RETURNS TRIGGER AS $$
DECLARE
    v_max DECIMAL(6,2);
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

CREATE TRIGGER trg_check_mark_score
BEFORE INSERT OR UPDATE ON assess.marks
FOR EACH ROW EXECUTE FUNCTION assess.fn_check_mark_score();

-- Trigger 2: Guard mark writes when assessment is submitted, verified, approved or published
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

CREATE TRIGGER trg_guard_mark_edits
BEFORE INSERT OR UPDATE ON assess.marks
FOR EACH ROW EXECUTE FUNCTION assess.fn_guard_mark_edits_by_workflow();

-- Trigger 3: Verify term rule component weights sum to 100
CREATE OR REPLACE FUNCTION result.fn_check_term_weights()
RETURNS TRIGGER AS $$
DECLARE
    v_sum DECIMAL(6,2);
BEGIN
    SELECT COALESCE(SUM(weight), 0) INTO v_sum
    FROM result.term_rule_components
    WHERE rule_id = NEW.rule_id AND id != NEW.id;
    
    v_sum := v_sum + NEW.weight;
    
    -- Allow intermediate saves up to 100, but warn/prevent over 100
    IF v_sum > 100.00 THEN
        RAISE EXCEPTION 'Sum of term rule component weights exceeds 100%% (current sum: %)', v_sum;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_check_term_weights
BEFORE INSERT OR UPDATE ON result.term_rule_components
FOR EACH ROW EXECUTE FUNCTION result.fn_check_term_weights();
