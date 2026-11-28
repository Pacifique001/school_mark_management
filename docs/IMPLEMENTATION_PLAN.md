# TTC SAVE — Implementation Plan & Phase Roadmap

**System:** TTC SAVE Academic Marks Management and Report Generation System  
**School Code:** 221311 · **Academic Year:** 2026/2027  
**Approach:** Phase-by-phase execution with quality gates, automated testing, and runnable state at every milestone.

---

## 1. Phase Breakdown & Milestones

```mermaid
flowchart TD
    P0[Phase 0: Design & Specifications] --> P1[Phase 1: Foundation & Auth]
    P1 --> P2[Phase 2: People & Rosters]
    P2 --> P3[Phase 3: Periodic Marks & Engine]
    P3 --> P3A[Phase 3a: Extra Tests & Selection]
    P3A --> P3B[Phase 3b: Exam & Term Results]
    P3B --> P4[Phase 4: Workflow & Approvals]
    P4 --> P5[Phase 5: Report Cards & PDF]
    P5 --> P6[Phase 6: Dashboards & Analytics]
    P6 --> P7[Phase 7: Optional Extensions]
```

---

## 2. Phase-by-Phase Scope & Acceptance Criteria

### Phase 0: Design & Specifications (Completed)
- **Scope:** Read all legacy sheets, analyze defects, verify schema, templates, and architectural contracts.
- **Deliverables:**
  - `docs/FULL_SYSTEM_STRUCTURE.md`
  - `docs/DATABASE_DESIGN.md` & `db/schema.sql`
  - `docs/ASSESSMENT_TEMPLATES.md` & `db/seed/assessment_templates.seed.json`
  - `docs/UNCONFIRMED_REQUIREMENTS.md`
  - `docs/SYSTEM_ARCHITECTURE.md`
  - `docs/IMPLEMENTATION_PLAN.md`
  - `docs/SYSTEM_REQUIREMENTS.md`
  - `docs/CALCULATION_RULES.md`
  - `docs/RBAC_MATRIX.md`
  - `docs/RUNBOOK.md`
  - `docs/BACKUP_RESTORE.md`
- **Gate:** All open questions documented, contradictions listed, and plan presented.

---

### Phase 1: Foundation (Backend, Database, Auth, Core Setup)
- **Scope:**
  - Repository structure, Docker Compose (PostgreSQL 16, FastAPI backend, Vite React frontend, Nginx).
  - SQLAlchemy 2.0 async models and Alembic migrations from `db/schema.sql`.
  - Core authentication (Argon2id hashing, JWT access token, rotating refresh tokens with cookie storage, lockout protection).
  - RBAC seed loader (8 roles, permissions, initial admin creation CLI).
  - Academic metadata CRUD (years, terms, periods, levels, combinations, classes, subjects, aliases).
  - Frontend shell (Vite, React 18, Tailwind CSS, shadcn/ui components, AuthProvider, protected routes by role).
- **Acceptance Criteria:**
  - `docker compose up` starts database, backend, and frontend cleanly.
  - Admin login succeeds; invalid credentials fail and trigger lockout after 5 attempts.
  - Migrations apply cleanly to an empty database.
  - Seed script successfully populates academic structure (Term 1, PR1–PR3, 7 combinations, 13 classes, 11 templates).
  - Role-based route guards verified by automated API tests.

---

### Phase 2: People & Roster Management
- **Scope:**
  - Student and teacher data models and repositories.
  - Student admission, profile, and enrollment per academic year.
  - Promotion logic: creates new enrollment record without altering past enrollment history.
  - Teacher assignments to class + subject.
  - Import wizard: CSV/Excel upload with preview, duplicate admission number validation, atomic commit, and rejected rows download.
  - Frontend: Students directory, teacher directory, assignments editor, student profile with historical enrollments.
- **Acceptance Criteria:**
  - Import 13 anonymised rosters with 100% data integrity.
  - Teacher row-level scope enforced: teacher can only see assigned classes/subjects.
  - Promotion preserves historical enrollment and marks.

---

### Phase 3: Periodic Marks Entry & Engine
- **Scope:**
  - Pure Python calculation engine (`engine/src/ttc_engine/`): `periodic`, `grading`, `ranking`, `validate`, `profile`.
  - Assessment generation per class and period from templates.
  - Virtualized marks entry grid in React (virtualized rows, keyboard navigation Tab/Enter/Arrows, copy/paste from Excel, optimistic locking with `row_version`, auto-save debouncing).
  - Marks API: bulk upsert, cell validation, flags (PRESENT, ABSENT, EXCUSED, etc.).
  - Periodic result runs (`result_runs`, `student_period_results`) generating immutable snapshot records.
- **Acceptance Criteria:**
  - Golden tests pass: 1 MSE A PR2 calculation matches real sheet numbers within $\pm 0.1$ tolerance.
  - Negative tests pass: PHY 93/70 rejected; comma decimals normalized; header mismatch overridden by computed max.
  - Marks grid supports 45 students $\times$ 21 columns smoothly.

---

### Phase 3a: Extra Tests & Teacher Selection
- **Scope:**
  - Teacher test pool: teachers can create extra assessments (quizzes, CATs) for their assigned classes.
  - Selection engine (`ttc_engine.selection`): methods `SINGLE`, `AVERAGE`, `SUM`, `BEST_N`, `WEIGHTED`.
  - Selection UI: Assessment pool, live class preview, justification input, submission workflow.
  - Dean review screen: verify or return selection with comment.
- **Acceptance Criteria:**
  - Teacher cannot access or create tests for subjects they do not teach.
  - Only VERIFIED assessments can be included in a final mark selection.
  - Once verified by Dean, selection is locked against further edits.

---

### Phase 3b: Exam & Term Results
- **Scope:**
  - End-of-term exam assessment setup and mark entry.
  - Term aggregation engine (`ttc_engine.term`): merges CA selection + Exam based on configurable weights.
  - Term aggregation rule UI with live validation (weights sum to 100%).
  - Term result snapshots (`result.term_results`).
- **Acceptance Criteria:**
  - Invalid weight sums ($> 100\%$ or $< 100\%$) rejected.
  - Term results remain in `PREVIEW` status while the rule is unconfirmed.

---

### Phase 4: Verification, Approval & Publishing
- **Scope:**
  - Dean of Studies review queue: diff viewer, completion metrics, verify/return.
  - Principal approval workflow (optional setting).
  - Publishing action: freezes result runs and unlocks student portal viewing.
  - Controlled reopen path: requires formal reason and authorizer ID, logs event to `assess.mark_changes`.
  - Full audit trail viewer.
  - In-app notification triggers.
- **Acceptance Criteria:**
  - Mark edits on verified/published assessments blocked at API and database level.
  - Reopen requires reason and logs to audit.
  - Student accounts can only access published results for their own enrollment.

---

### Phase 5: Reports & PDF Generation
- **Scope:**
  - WeasyPrint HTML/CSS report card template (A4 format with official TTC SAVE logo and signature blocks).
  - Background PDF worker (`backend/app/worker/runner.py`) utilizing `ops.jobs`.
  - Single report card download and whole-class bulk ZIP/merged PDF download.
  - Excel/CSV class sheet export matching legacy workbook column order.
- **Acceptance Criteria:**
  - Generated PDF report card matches visual A4 academic layout.
  - Bulk PDF job completes asynchronously without blocking web requests.
  - Downloads protected by signed URLs and permission guards.

---

### Phase 6: Dashboards & Analytics
- **Scope:**
  - Role-tailored dashboards:
    - Principal: school-wide metrics, top performers, struggling students.
    - Dean of Studies: missing marks progress, verification queue.
    - Teacher: assigned classes, pending submissions, returned tasks.
    - Student: personal grades, term breakdown, performance history.
- **Acceptance Criteria:**
  - Dashboards render accurate analytics from live seed/demo data without hardcoding.

---

### Phase 7: Optional Extensions & Operational Readiness
- **Scope:**
  - Attendance and conduct tracking (isolated from marks).
  - Production Docker Compose, backup and restore runbooks, automated daily cron.
