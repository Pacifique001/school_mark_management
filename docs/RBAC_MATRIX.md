# TTC SAVE — Role-Based Access Control (RBAC) Matrix

**School:** 221311 - TTC SAVE  
**Seed Configuration:** `db/seed/roles_permissions.json`

---

## 1. System Roles Directory

| Role Code | Role Name | Primary Responsibility |
|---|---|---|
| `ADMIN` | System Administrator | User account lifecycle, system settings, database backups, audit logs. **Zero mark editing permissions.** |
| `PRINCIPAL` | College Principal | Executive oversight, final result approvals, publishing authorization, formal reopen decisions. |
| `DEAN_STUDIES` | Dean of Studies | Academic configuration, teacher-subject assignments, marks verification, selection approvals, report generation. |
| `DEAN_DISCIPLINE` | Dean of Discipline | Student conduct, disciplinary records, attendance monitoring, disciplinary remarks on reports. |
| `BURSAR` | Bursar / Finance | Student fee status and financial clearance. **Zero academic mark permissions.** |
| `SECRETARY` | School Secretary | Student registration, teacher profile management, document printing, roster import/export. |
| `TEACHER` | Subject / Class Teacher | Continuous assessment entry, extra tests creation, final mark selection, student remarks. **Row-scoped to own classes.** |
| `STUDENT` | Enrolled Student | View personal profile, view published results, download personal term report cards. |

---

## 2. Permission Code Matrix

| Permission Code | Permission Description | ADMIN | PRINCIPAL | DEAN_STUDIES | DEAN_DISCIPLINE | BURSAR | SECRETARY | TEACHER | STUDENT |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `users.manage` | Create/edit users, assign roles | **X** | - | - | - | - | - | - | - |
| `settings.edit` | Modify school parameters & profiles | **X** | **X** | - | - | - | - | - | - |
| `audit.view` | Inspect system audit logs | **X** | **X** | - | - | - | - | - | - |
| `acad.config` | Manage academic years, terms, classes | **X** | - | **X** | - | - | - | - | - |
| `templates.manage` | Create/edit assessment templates | **X** | - | **X** | - | - | - | - | - |
| `teachers.assign` | Assign teachers to classes & subjects | - | - | **X** | - | - | - | - | - |
| `students.manage` | Register/edit students and enrollments | - | - | **X** | - | - | **X** | - | - |
| `marks.enter` | Enter and edit draft marks | - | - | - | - | - | - | **X\*** | - |
| `marks.submit` | Submit marks for review | - | - | - | - | - | - | **X\*** | - |
| `marks.verify` | Verify submitted marks or return | - | - | **X** | - | - | - | - | - |
| `tests.create` | Create extra quizzes/CATs | - | - | - | - | - | - | **X\*** | - |
| `selection.submit` | Submit final mark selection | - | - | - | - | - | - | **X\*** | - |
| `selection.verify`| Verify/lock final mark selection | - | - | **X** | - | - | - | - | - |
| `results.run` | Execute calculation engine | - | - | **X** | - | - | - | - | - |
| `results.approve` | Approve results for publication | - | **X** | - | - | - | - | - | - |
| `results.publish` | Publish verified results | - | **X** | **X** | - | - | - | - | - |
| `results.reopen` | Reopen published/verified marks | - | **X** | - | - | - | - | - | - |
| `reports.generate`| Generate PDF report cards | - | **X** | **X** | - | - | **X** | **X\*** | - |
| `reports.view_own`| Download personal report cards | - | - | - | - | - | - | - | **X\*** |
| `discipline.manage`| Record disciplinary infractions | - | **X** | - | **X** | - | - | - | - |

*\*Notes on Scoping Constraints:*
- **`TEACHER` permissions (`marks.enter`, `tests.create`, `selection.submit`, etc.):** The backend service enforces that the current user's teacher record is actively assigned to the target class and subject in `acad.teacher_assignments`.
- **`STUDENT` permissions (`reports.view_own`):** Scoped strictly to records matching `people.students.user_id = current_user.id` and only where result state is `PUBLISHED`.
