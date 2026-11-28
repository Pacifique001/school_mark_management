# TTC SAVE — System Requirements Specification (SRS)

**Target Institution:** TTC SAVE (Teacher Training College in Save, Rwanda)  
**School Code:** 221311 · **Academic Year:** 2026/2027 · **Target Users:** ~430 Students, ~40 Staff

---

## 1. Functional Requirements

### 1.1 Academic Structure & Configuration
- **FR-ACAD-01:** The system shall support hierarchical academic configuration: Academic Year $\to$ Terms $\to$ Assessment Periods (Periodic Reports 1–3, End-of-Term Exam).
- **FR-ACAD-02:** The system shall support multiple combinations (e.g., MSE, SSLE, ECDLPE, SME, SSE, LE, ECLPE) and level years (Years 1, 2, 3) without code modifications.
- **FR-ACAD-03:** Assessment templates shall define subject columns, default maximum marks, display order, and period-specific overrides.
- **FR-ACAD-04:** Dynamic denominators: all totals and percentage calculations shall be computed strictly from the sum of active column maximum marks, rejecting legacy header labels when they conflict.

### 1.2 User Accounts & Role-Based Access
- **FR-AUTH-01:** System shall support 8 distinct roles: `ADMIN`, `PRINCIPAL`, `DEAN_STUDIES`, `DEAN_DISCIPLINE`, `BURSAR`, `SECRETARY`, `TEACHER`, `STUDENT`.
- **FR-AUTH-02:** Authentication shall use Argon2id password hashing and short-lived JWT access tokens with rotating httpOnly refresh cookies.
- **FR-AUTH-03:** Account lockout shall trigger after 5 consecutive failed login attempts.
- **FR-AUTH-04:** Row-level scope enforcement:
  - Teachers shall only view and enter marks for their assigned classes and subjects.
  - Students shall only view their own records and published results.
  - System `ADMIN` and `BURSAR` shall have zero mark editing permissions.

### 1.3 Marks Entry & Assessment Management
- **FR-MARK-01:** The marks entry grid shall display student rows and subject columns labeled with `CODE/MAX` matching familiar school sheet layouts.
- **FR-MARK-02:** The grid shall support keyboard navigation (Tab, Enter, Arrow keys) and bulk paste from Excel/spreadsheets.
- **FR-MARK-03:** Per-cell validation shall reject negative numbers and values exceeding the assessment's maximum mark at both API and database trigger levels.
- **FR-MARK-04:** Comma decimals (e.g. "17,5") shall be automatically normalized to standard period notation with a visual alert.
- **FR-MARK-05:** Optimistic concurrency control via `row_version` to prevent accidental overwrites during concurrent edits.
- **FR-MARK-06:** Teachers shall be able to create extra tests (quizzes, CATs) for their assigned classes within configurable limits.

### 1.4 Selection & Term Aggregation
- **FR-SEL-01:** Teachers shall select which verified assessments (periodic and/or extra tests) contribute to the continuous assessment final mark.
- **FR-SEL-02:** Selection methods shall support: `SINGLE`, `AVERAGE`, `SUM`, `BEST_N`, and `WEIGHTED`.
- **FR-SEL-03:** Term aggregation shall combine continuous assessment and end-of-term exams according to configurable component weights summing to 100%.

### 1.5 Grading, Ranking & Result Snapshotting
- **FR-RES-01:** Missing marks policy shall default to `BLOCK_RESULT` (incomplete results are blocked from generating overall grade and rank).
- **FR-RES-02:** Letter grading shall follow configurable boundaries (defaulting to A: $\ge 80\%$, B: $70-79.99\%$, C: $60-69.99\%$, D: $50-59.99\%$, F: $<50\%$).
- **FR-RES-03:** Ranking shall compute class-level competition ranks (1, 2, 2, 4).
- **FR-RES-04:** Every published result run shall be immutably snapshotted with its full inputs in JSONB.

### 1.6 Reports & Documents
- **FR-REP-01:** Generate official A4 student report cards in PDF format via WeasyPrint including school branding, student details, marks table, remarks, and signatures.
- **FR-REP-02:** Support asynchronous bulk report card generation for entire classes.
- **FR-REP-03:** Export class mark sheets in Excel/CSV matching legacy workbook column order.

---

## 2. Non-Functional Requirements

### 2.1 Security & Compliance
- **NFR-SEC-01:** Parameterized queries and ORM mappings for all database interactions to eliminate SQL injection.
- **NFR-SEC-02:** Audit logging: all sensitive operations (mark edits post-submission, workflow state changes, reopens) recorded in append-only `ops.audit_logs`.
- **NFR-SEC-03:** Anonymized fixtures: no real student names or personal identifying information committed to source control.

### 2.2 Performance & Scalability
- **NFR-PERF-01:** Marks grid rendering virtualized to handle 50+ students and 25+ columns at 60 FPS without DOM lag.
- **NFR-PERF-02:** Calculation engine execution for a 50-student class shall complete in $< 100$ milliseconds.
- **NFR-PERF-03:** Database queries indexed on class, period, student, and teacher assignment keys.

### 2.3 Reliability & Operability
- **NFR-REL-01:** Application stack runnable via Docker Compose (`api`, `web`, `postgres`, `worker`, `nginx`).
- **NFR-REL-02:** Automated database backup script with verifiable restore procedure.
