# TTC SAVE — System Architecture & Technical Specification

**School Code:** 221311 · **Academic Year:** 2026/2027  
**Architecture Style:** Modular Monolith (FastAPI + React SPA + PostgreSQL 16)

---

## 1. Architectural Principles & Boundaries

1. **Strict Layer Decoupling:**
   - **Router:** Handles HTTP serialization, schema validation (Pydantic v2), and authentication/permission checks via dependency injection. Routers never query the database directly.
   - **Service:** Implements business logic, row-level scope enforcement, workflow state transitions, and audit logging. Services never import FastAPI web types (`Request`, `Response`, `HTTPException`).
   - **Repository:** Encapsulates SQLAlchemy 2.0 query logic and database interactions.
   - **Engine Package (`ttc_engine`):** Pure Python package with zero framework and zero database dependencies. Uses standard library `decimal.Decimal` exclusively. 100% unit-testable.

2. **Immutable Academic History:**
   - When students are promoted, a new `acad.enrollments` record is created; past enrollment and results are never altered.
   - Published results (`result_runs`, `term_results`) store full immutable snapshots of inputs (`inputs_snapshot` JSONB), ensuring that subsequent changes to assessment templates, grading profiles, or subject weights never alter historical report cards.

3. **Row-Level Scope Enforcement:**
   - A valid JWT grants broad permissions (e.g., `marks.enter`), but every service call enforces row-level ownership:
     - **Teachers:** Can only view, create, and edit marks/tests for their assigned classes and subjects in `acad.teacher_assignments`.
     - **Students:** Can only view their own enrollment records and officially published results.
     - **Dean of Studies / Principal:** Institution-wide administrative scope.

---

## 2. Calculation Engine Pipeline (`ttc_engine`)

The calculation engine is isolated under `engine/src/ttc_engine/`.

```mermaid
flowchart TD
    subgraph Data Layer
        DB[(PostgreSQL)] --> S[Service Layer]
    end

    subgraph Pure Engine ttc_engine
        S --> V[validate.py<br/>Score <= Max, Non-Negative, Comma Decimals]
        V --> P[periodic.py<br/>Totals, Possibles, Missing Policy]
        V --> SEL[selection.py<br/>Single, Average, Sum, Best N, Weighted]
        P --> G[grading.py<br/>Letter Grades Lower-Inclusive]
        P --> R[ranking.py<br/>Competition 1-2-2-4 / Dense 1-2-2-3]
        SEL --> T[term.py<br/>CA + Exam Aggregation]
        T --> G
        T --> R
    end

    subgraph Snapshot & Output
        G --> SS[Immutable Snapshot JSONB]
        R --> SS
        SS --> DB
    end
```

### Module Responsibilities:
- `models.py`: Immutable dataclasses (`MarkCell`, `SubjectScore`, `StudentPeriodResult`, `TermResult`, `CalculationProfile`).
- `validate.py`: Validates numerical constraints ($0 \le \text{score} \le \text{max}$), normalises comma decimals, verifies that weights sum to $100.00\%$.
- `periodic.py`: Computes continuous assessment totals and percentages. Implements policies: `BLOCK_RESULT`, `ZERO`, `EXCLUDE_FROM_DENOMINATOR`.
- `selection.py`: Applies teacher-selected marks logic to produce the continuous assessment final contribution.
- `term.py`: Combines CA and Exam scores according to active `term_rule_components`.
- `grading.py`: Evaluates grade boundaries (lower-inclusive, e.g., $80.00 \le \text{pct} \le 100 \implies \text{A}$).
- `ranking.py`: Sorts scores and generates integer ranks. Documented deterministic tie-breaking.

---

## 3. Workflow State Machines

### 3.1 Periodic Assessments & Extra Tests
```mermaid
stateDiagram-v2
    [*] --> NOT_ENTERED
    NOT_ENTERED --> DRAFT : Enter score
    DRAFT --> DRAFT : Save progress
    DRAFT --> SUBMITTED : Teacher submits
    SUBMITTED --> UNDER_REVIEW : Dean starts review
    UNDER_REVIEW --> RETURNED : Rejected with comment
    RETURNED --> DRAFT : Teacher re-edits
    UNDER_REVIEW --> VERIFIED : Dean approves
    VERIFIED --> APPROVED : Principal approves
    APPROVED --> PUBLISHED : Results published
    PUBLISHED --> DRAFT : Formal Reopen (Audit Logged)
    APPROVED --> DRAFT : Formal Reopen (Audit Logged)
```

### 3.2 Final Mark Selection
```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> SUBMITTED : Teacher submits selection
    SUBMITTED --> UNDER_REVIEW : Dean reviews pool & preview
    UNDER_REVIEW --> RETURNED : Rejected with reason
    RETURNED --> DRAFT : Teacher adjusts
    UNDER_REVIEW --> VERIFIED : Dean approves (Locks Selection)
```

---

## 4. Background Job Queue Architecture

To maintain high availability without adding Redis to the MVP infrastructure, asynchronous tasks (e.g., bulk report card PDF generation, legacy spreadsheet imports, recalculation runs) are managed via PostgreSQL using `ops.jobs`.

- **Queue Primitive:** `SELECT id, task_type, payload FROM ops.jobs WHERE status = 'PENDING' ORDER BY created_at ASC FOR UPDATE SKIP LOCKED LIMIT 1`.
- **Worker Execution:** A dedicated worker process (`backend/app/worker/runner.py`) polls the queue with an exponential backoff sleep (0.5s to 5s) when idle.
- **Failures & Retries:** Automatic retries up to 3 times before setting status to `FAILED` with captured stack trace.

---

## 5. Security Architecture

1. **Authentication:**
   - Password hashing: **Argon2id** (`argon2-cffi`) with secure parameters (memory cost 65536 KiB, time cost 3 iterations, parallelism 4).
   - Session Tokens: Short-lived JWT access tokens (15-minute expiration) signed with HS256/RS256.
   - Refresh Tokens: Stored in secure `httpOnly`, `SameSite=Strict` cookies. Refresh token rotation detects token reuse and invalidates the entire token family.
   - Account Lockout: 5 consecutive failed login attempts locks account for 15 minutes.

2. **Authorisation & Permissions:**
   - Dependency `require("permission.code")` enforces authorization on every endpoint.
   - Separation of Duties: System `ADMIN` and `BURSAR` roles have **zero** mark editing permissions.

3. **Audit Logging:**
   - Append-only `ops.audit_logs` table. Database role used by application has `INSERT` and `SELECT` rights, but lacks `UPDATE` and `DELETE` on this table.
   - `assess.mark_changes` records every edit to a mark post-submission, including the authorizer, reason, old score, and new score.

4. **Network & Transport Security:**
   - Reverse proxy (Nginx) enforces TLS 1.3, Strict-Transport-Security (HSTS), Content-Security-Policy (CSP), X-Frame-Options: DENY, and X-Content-Type-Options: nosniff.
