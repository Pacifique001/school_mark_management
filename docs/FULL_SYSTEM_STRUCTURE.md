# TTC SAVE — Full System Structure & Architecture (master document)

Version 0.3 · Design phase · School 221311-TTC SAVE · Academic year 2026/2027
Companion files: `DATABASE_DESIGN.md` (ERD) · `schema.sql` · `ASSESSMENT_TEMPLATES.md` · `seed/assessment_templates.seed.json` · `UNCONFIRMED_REQUIREMENTS.md` · `SYSTEM_ARCHITECTURE.md` (technical detail)

Items marked **[TBC]** depend on school answers; they are built as configuration, not code.

---

## 1. System purpose and scope

Digitise TTC SAVE's marks sheets and reporting while keeping its real workflow:

1. Teachers record **Periodic Report 1, 2, 3** marks per subject (continuous assessment, as in the 13 supplied sheets).
2. After the periodic reports, teachers may add **extra tests** and **choose which marks go to the final report**.
3. The **end-of-term exam** is recorded separately. **[TBC: sheets not yet supplied]**
4. A **term result** combines the verified sources by a configurable rule. **[TBC: weights/formula]**
5. Results pass **Dean of Studies verification → Principal approval → publication**, then **report cards** are generated.

In scope: users/roles, academic structure, students, teachers, enrollment/promotion, templates, mark entry, extra tests, selection, calculation, grading, ranking, workflow, reports, dashboards, import/export, notifications, audit, discipline/attendance (kept separate from marks). Optional later: finance, SMS/email, parent portal.

## 2. The academic term as a timeline

```mermaid
flowchart LR
  A[Term opens<br/>templates bound to classes] --> B[PR1 marks<br/>enter → submit → verify]
  B --> C[PR2 marks]
  C --> D[PR3 marks]
  D --> E[Extra tests<br/>teachers add + enter marks]
  E --> F[Teacher selection<br/>choose marks for final report]
  F --> G[Dean verifies selections]
  G --> H[End-of-term exam marks<br/>enter → submit → verify]
  H --> I[Term result computed<br/>PREVIEW]
  I --> J[Dean verify → Principal approve]
  J --> K[Publish + lock]
  K --> L[Report cards<br/>PDF single / bulk]
  K --> M[Students view results]
```
Periodic report cards can also be issued after each periodic period if the school wants them **[TBC]**.

## 3. Actors and what each sees

| Role | Home dashboard | Main work |
|---|---|---|
| Principal | School performance, approval queue, top/struggling students | Approve, publish, reopen, view all, audit |
| Dean of Studies | Submission progress, missing marks, verification queue | Configure academics, assign teachers, review/return/verify marks and selections |
| Dean of Discipline | Discipline tasks | Conduct, attendance, remarks (kept apart from marks) |
| Bursar | Admin lists | Configurable; **no mark permissions** |
| Secretary | Registration/enrollment stats | Students, teacher records, class lists, imports, printing |
| Teacher | My classes, my subjects, deadlines, returned items | Enter marks, create tests, choose final-report marks, submit, comment |
| Student | Published results, history | View own results, download report cards |
| System admin | Health, users, backups | Accounts, roles, settings (no mark edit) |

## 4. Logical architecture (layers)

```mermaid
flowchart TB
  subgraph Presentation
    W[React SPA<br/>role-based navigation · responsive]
  end
  subgraph Application[FastAPI application — modular monolith]
    R[Routers / API v1<br/>auth · validation · RBAC deps]
    S[Service layer<br/>business rules · workflow · row-level scope]
    E[Engine package ttc_engine<br/>calculation · grading · ranking · selection · term]
    Rp[Repositories / SQLAlchemy]
    J[Background worker<br/>PDF · recalculation · imports · exports]
  end
  subgraph Data
    PG[(PostgreSQL 16<br/>schemas: iam acad people assess result report ops)]
    OS[(File storage: PDFs, photos, logo, uploads)]
  end
  W --> R --> S --> Rp --> PG
  S --> E
  S -. enqueue .-> PG
  J --> PG
  J --> E
  J --> OS
  S --> OS
```
Rules: routers never touch the DB; services never import web framework types; **engine has no imports from DB or web** (pure, unit-testable); every mutation goes through a service that checks permission **and** row-level scope, then writes an audit record.

## 5. Module catalogue (backend)

| Module | Responsibility | Key tables |
|---|---|---|
| auth | login, refresh rotation, lockout, password reset | users, refresh_tokens, login_attempts |
| users_roles | RBAC, permission codes | roles, permissions, user_roles, role_permissions |
| academic | years, terms, periods (PERIODIC / END_TERM_EXAM), levels, combinations, classes, subjects, aliases | academic_years … subject_aliases |
| templates | assessment templates, columns, period overrides, validation (max mismatch, label vs sum), clone/version | assessment_templates, template_columns, template_period_overrides, class_templates |
| students | registration, search, bulk import, guardians, photo | students, guardians |
| teachers | accounts, profiles | teachers |
| enrollment | enrol, transfer, promote (new row, never edit history) | enrollments |
| assignments | teacher ↔ class ↔ subject | teacher_assignments |
| assessments | generate periodic assessments from template; completion tracking | assessments |
| test_pool | teacher-added tests (CAT/quiz/test…) | assessments (origin TEACHER_ADDED) |
| marks | grid read, bulk upsert, validation, Excel paste/import, flags, change log | marks, mark_changes |
| selections | teacher chooses marks for final report; method; submit/verify | final_mark_selections, …_items, …_overrides |
| workflow | state machine, approvals, controlled reopen | approvals |
| grading | scales and boundaries | grading_scales, grade_boundaries |
| results | result runs, snapshots, term aggregation | result_runs, student_*_results, term_* |
| reports | templates, PDF, bulk jobs, Excel/CSV | report_templates, report_cards, report_card_remarks |
| analytics | dashboard queries / SQL views | (read only) |
| discipline | conduct, attendance | discipline_records, attendance |
| notifications | in-app inbox | notifications |
| imports | generic preview→validate→commit pipeline, rejected-row export | import_batches, import_rows |
| audit | append-only audit log, query | audit_logs |
| settings | school settings, switches | school_settings |

## 6. Calculation engine structure

```
ttc_engine/
  models.py        immutable dataclasses (Decimal only)
  periodic.py      cells → totals, percentage, missing/absent policy
  selection.py     chosen assessments + method (SINGLE|AVERAGE|SUM|BEST_N|WEIGHTED) → subject score
  term.py          components (SELECTED_MARKS | PERIODIC_ALL | EXAM) + weights → term result
  grading.py       percentage → grade via boundaries (lower-inclusive)
  ranking.py       COMPETITION | DENSE · basis TOTAL|PERCENTAGE · scope CLASS|COMBINATION|LEVEL
  validate.py      score ≤ max, non-negative, decimal normalisation, weight sums = 100
  profile.py       CalculationProfile (all policies are parameters; nothing hard-coded)
```
Output of each run is stored as an immutable snapshot (`result_runs`, `term_results`) with the exact inputs (`inputs` JSON), so published reports never change when configuration changes later.

## 7. Workflow state machines

**Marks (per assessment):** NOT_ENTERED → DRAFT → SUBMITTED → UNDER_REVIEW → (RETURNED → DRAFT) | VERIFIED → APPROVED → PUBLISHED; controlled reopen from APPROVED/PUBLISHED needs reason + authoriser and writes `mark_changes`.

**Selection (per class + subject + term):** DRAFT → SUBMITTED → UNDER_REVIEW → RETURNED | VERIFIED (locked).

**Term result (per class + term):** PREVIEW → VERIFIED → APPROVED → PUBLISHED; blocked while any required input is not VERIFIED.

Locks are enforced three times: UI, service layer, and database trigger.

## 8. Application screens (frontend map)

```mermaid
flowchart LR
  L[Login] --> SH[App shell: sidebar by role]
  SH --> DB[Dashboard]
  SH --> ST[Students<br/>list · profile · import · history]
  SH --> TE[Teachers<br/>list · assignments]
  SH --> AC[Academic setup<br/>years · terms · periods · classes · combinations · subjects]
  SH --> TP[Assessment templates<br/>columns · max · overrides · validation]
  SH --> ME[Marks entry<br/>my assessments · grid]
  SH --> XT[Extra tests<br/>create · enter marks]
  SH --> SE[Final-report selection<br/>pool · choose · preview · submit]
  SH --> RV[Review queue<br/>Dean: verify / return]
  SH --> RS[Results<br/>runs · ranking · approve · publish]
  SH --> RC[Report cards<br/>preview · single · bulk]
  SH --> AN[Analytics]
  SH --> DI[Discipline & attendance]
  SH --> US[Users & roles]
  SH --> SE2[Settings]
  SH --> AU[Audit log]
  SH --> NO[Notifications]
```
Key screens: **Marks grid** (columns `CODE/MAX` as teachers know from Excel, keyboard + paste, per-cell validation, status chip, autosave); **Selection screen** (pool list with scores, method picker, live preview of per-student subject marks, justification, submit); **Review screen** (diff vs previous, completion %, return comment); **Result preview** (ranking with tie handling, grade distribution, incomplete-student flags); **Report card preview** (A4, same renderer as PDF).

## 9. Repository structure

```
ttc-save/
├─ README.md
├─ docker-compose.yml  docker-compose.prod.yml  .env.example  Makefile
├─ docs/
│  ├─ SYSTEM_REQUIREMENTS.md  UNCONFIRMED_REQUIREMENTS.md  DATABASE_DESIGN.md
│  ├─ IMPLEMENTATION_PLAN.md  CALCULATION_RULES.md  RBAC_MATRIX.md
│  ├─ FULL_SYSTEM_STRUCTURE.md  ASSESSMENT_TEMPLATES.md  BACKUP_RESTORE.md  RUNBOOK.md
├─ db/
│  ├─ schema.sql                 (reference)
│  └─ seed/  assessment_templates.seed.json  roles_permissions.json  grading_inferred.json
├─ backend/
│  ├─ pyproject.toml  alembic.ini  Dockerfile
│  ├─ migrations/ versions/
│  └─ app/
│     ├─ main.py
│     ├─ core/        config.py security.py db.py deps.py errors.py audit.py pagination.py
│     ├─ modules/
│     │  ├─ auth/ users_roles/ academic/ templates/ students/ teachers/ enrollment/
│     │  ├─ assignments/ assessments/ test_pool/ marks/ selections/ workflow/
│     │  ├─ grading/ results/ reports/ analytics/ discipline/ notifications/
│     │  ├─ imports/ audit/ settings/
│     │  │   (each: router.py service.py repository.py models.py schemas.py permissions.py tests/)
│     ├─ worker/         runner.py jobs/ (bulk_pdf.py recalc.py import.py export.py)
│     ├─ reports/        templates/ (report_card.html.j2, class_sheet.html.j2) static/ (logo, css, fonts)
│     └─ cli/            create_admin.py  seed_dev.py  import_legacy_sheet.py
├─ engine/                       (installable package: ttc_engine)
│  ├─ src/ttc_engine/  models.py periodic.py selection.py term.py grading.py ranking.py validate.py profile.py
│  └─ tests/  golden/ (periodic sheets as fixtures)  test_ranking.py  test_selection.py  test_term.py …
├─ frontend/
│  ├─ package.json  vite.config.ts  tailwind.config.ts  Dockerfile
│  └─ src/
│     ├─ app/ router.tsx providers.tsx guards.tsx
│     ├─ components/ ui/ (shadcn)  layout/  charts/  data-grid/
│     ├─ features/
│     │  auth  dashboard  students  teachers  academic  templates
│     │  marks-entry  extra-tests  selection  review  results  reports
│     │  analytics  discipline  admin  audit  notifications
│     ├─ lib/ api.ts  permissions.ts  zod-schemas/  format.ts
│     ├─ hooks/  styles/  tests/
├─ infra/
│  ├─ nginx/ nginx.conf  security-headers.conf
│  ├─ backup/ backup.sh  restore.sh  crontab
│  └─ ci/ github-actions.yml
└─ e2e/  playwright tests (login, enter→submit→verify→publish→download)
```

## 10. API structure (REST `/api/v1`)

```
auth            POST login · refresh · logout · change-password
academic        years · terms · periods · levels · combinations · classes · subjects
templates       CRUD · /{id}/columns · /{id}/validate · /{id}/clone · period overrides
students        CRUD · search · /import (preview, commit) · /{id}/history
teachers        CRUD · /assignments
enrollment      enrol · transfer · promote
assessments     POST /periods/{id}/generate?class= · GET completion
tests           POST/GET /classes/{id}/subjects/{sid}/tests · GET /pool?term=
marks           GET /classes/{c}/periods/{p}/grid · PUT /assessments/{id}/marks · POST /marks/import
workflow        POST /assessments/{id}/submit|return|verify|approve|reopen
selections      GET/PUT /selections · POST /{id}/preview|submit|return|verify|reopen
results         POST /results/run · GET /runs/{id} · POST /approve|publish · term-results endpoints
reports         POST /reports/report-cards (single|class|bulk→job) · GET /jobs/{id} · exports
analytics       /principal · /dean · /teacher · /student
discipline      records · attendance      notifications      audit-logs      settings
me              GET /me/results · /me/report-cards/{id}.pdf
```

## 11. Security architecture

- Auth: Argon2id; JWT access 15 min; rotating refresh token in httpOnly SameSite cookie; lockout and Nginx rate limits.
- Authorisation: permission codes (`marks.enter`, `marks.verify`, `selection.submit`, `results.publish` …) **plus** row scope: teacher ⇒ own assignments only; student ⇒ own enrollment, published only; backend-enforced on every route.
- Data integrity: DB constraints/triggers (max-mark guard, lock guard, one live run per class+period), optimistic locking (`row_version`).
- Audit: append-only `audit_logs` (+ optional hash chain), `mark_changes` with reason and authoriser.
- Web: TLS/HSTS, CSP, escaped output, validated uploads (type/size), signed short-lived URLs for PDFs and photos.
- Operations: secrets in environment/Docker secrets, nightly backup + monthly restore test, least-privilege DB roles (app role cannot UPDATE/DELETE audit).

## 12. Deployment architecture

```mermaid
flowchart TB
  U[Users: browsers on PC / tablet / phone] -->|HTTPS| N
  subgraph Server[School server or cloud VM — Docker Compose]
    N[nginx] --> F[frontend static]
    N --> A[api]
    A --> D[(postgres)]
    W[worker] --> D
    B[backup job] --> D
    A --- V[(files volume)]
    W --- V
  end
  B --> X[(off-site backup copy)]
```
Environments: dev (hot reload + anonymised fixtures), staging (copy of config, no real data), prod. Alembic migrations on release; healthchecks; log rotation. Sizing target: ~430 students, ~13+ classes, ~40 staff, peak ~40 concurrent users at deadline; a 2-vCPU / 4 GB server is sufficient.

## 13. Quality architecture (tests)

| Layer | Tests |
|---|---|
| Engine | golden periodic sheets, ties, dense vs competition, missing/absent policies, selection methods, term weights = 100, rounding, property tests |
| API | every role × permission, teacher/student isolation, illegal transitions, locks, reopen audit, imports atomic |
| DB | triggers, constraints, history preserved after promotion |
| Frontend | grid keyboard/paste/validation, role navigation, selection preview, report preview |
| E2E | enter → submit → verify → select → exam → term result → approve → publish → student downloads PDF |

Known sheet defects (score > max, comma decimals, header ≠ sum, blank = 0, mis-ranked tie) are included as **negative tests**.

## 14. Build plan

| Phase | Scope | Gate |
|---|---|---|
| 0 | Analysis, ERD, schema, templates, questions — **done** | School answers C1–C6, 1a, 1b, C9, C12 |
| 1 | Foundation: repo, Docker, auth, RBAC, settings, academic structure | Auth + RBAC tests green |
| 2 | Students, teachers, enrollment, assignments, import | 13 anonymised rosters imported |
| 3 | Periodic templates, marks grid, engine, grading, ranking, workflow | Engine matches golden sheets |
| 3a | Extra tests + teacher selection + Dean verification | Selection & isolation tests |
| 3b | Exam templates + term aggregation | Needs exam sheets + formula |
| 4 | Verification, approval, locking, publishing, audit | Lock/transition tests |
| 5 | Report cards, bulk PDF, exports | Visual sign-off vs school sample |
| 6 | Dashboards and analytics | Role dashboards on seed data |
| 7 | Discipline, attendance, promotion, transcripts, parent portal, SMS | As confirmed |

## 15. Decisions and assumptions

1. Modular monolith; Postgres-backed jobs (no Redis in MVP).
2. Marks stored per assessment cell (class, subject, term, period or extra test); not per student sheet row.
3. Denominators computed from enabled max marks; header labels are validated, never trusted.
4. Sheet behaviour is seeded as an **inferred, unconfirmed** profile; default for missing marks is "block result", not "zero".
5. Final-report marks come from a class-wide, Dean-verified teacher selection; per-student picking is off by default.
6. Students identified by UUID + admission number, never by name.

## 16. Still needed from the school

Term formula and weights; exam subjects and max marks (with sample sheets); selection policy (class-wide vs per student, methods, limits); grade bands and pass mark confirmation; missing/absent policy; ranking basis and scope; official student numbers; subject-code meanings; list of all classes/streams; sample report card; original `.xlsx` files. Details: `UNCONFIRMED_REQUIREMENTS.md`.
