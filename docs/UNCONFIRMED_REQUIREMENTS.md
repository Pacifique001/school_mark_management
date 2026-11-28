# TTC SAVE — Unconfirmed Requirements, Sheet Anomalies & Open Questions

**School:** 221311 - TTC SAVE  
**Academic Year:** 2026/2027  
**Status:** Living Document — Updated during analysis of legacy sheets and architecture planning.

All items listed below are either not explicitly defined in official school statutes or represent defects/anomalies in the legacy Excel/Calc workbooks. In accordance with system policy, **none of these rules are hardcoded**; they are implemented as configurable parameters in `ops.school_settings`, `result.calculation_profiles`, `result.grading_scales`, and `result.term_aggregation_rules`, flagged with `is_confirmed = false` and marked with an unconfirmed badge in the user interface.

---

## Section A: Academic Workflow & Policy Questions

### A1. End-of-Term Examination Structure & Weighting
* **Issue:** Legacy sheets supplied only cover Periodic Reports 1, 2, and 3 (continuous assessment during Term 1). No end-of-term examination marks sheets or exam templates were provided.
* **Open Questions:**
  1. What is the weighting between continuous assessment (Periodic Reports / Teacher-Selected Marks) and the End-of-Term Examination? (e.g., 50% CA + 50% Exam, or 40% CA + 60% Exam, or 30% CA + 70% Exam)?
  2. Does the exam have the exact same subject list and max marks as the periodic reports, or does it follow a standardized 100-point scale per subject?
* **Configured Default:** `result.term_aggregation_rules` seeded with unconfirmed components: `SELECTED_MARKS` (50%) + `EXAM` (50%), `is_confirmed = false`. Term results remain in `PREVIEW` status while unconfirmed.

### A2. Teacher Final Mark Selection Policy
* **Issue:** Teachers may give extra tests (quizzes, CATs, assignments) and choose which marks (periodic and/or extra tests) submit for the final report.
* **Open Questions:**
  1. Is the selection strictly class-wide (same assessment selection applies to all students in the class/subject), or are per-student overrides ever permitted?
  2. Which aggregation methods are approved by the Academic Board: `AVERAGE`, `BEST_N`, `WEIGHTED`, `SUM`, or `SINGLE`?
  3. What is the maximum number of extra tests a teacher may create per subject per term?
* **Configured Default:** Default method is `AVERAGE`. Per-student override is disabled by default (`selection.allow_per_student_override = false`). Extra tests limit default is 5.

### A3. Missing Marks & Incomplete Records Policy
* **Issue:** In the legacy sheets, blank cells sometimes appear where students were absent or marks were missing. In Excel, a blank cell in a `SUM()` formula is treated as `0`, which artificially deflates the student's total and awards them an 'F'.
* **System Rule:** Missing $\neq$ Zero.
* **Open Questions:**
  1. What is the official College policy for absent vs missing marks?
  2. If a student is legitimately excused (medical/family emergency), should the denominator exclude that subject, or should their term result be deferred/incomplete?
* **Configured Default:** Default policy is `BLOCK_RESULT` (the student's total and rank are held as INCOMPLETE; no grade/rank is published until all required marks are verified). Alternate policies `ZERO` and `EXCLUDE_FROM_DENOMINATOR` can be configured per class/level.

### A4. Grade Boundaries & Pass Marks
* **Issue:** No official grading policy or pass mark threshold was supplied with the sheets. The sheets indicate letter grades A, B, C, D, F.
* **Inferred Scale:**
  - **A:** $\ge 80.0\%$
  - **B:** $70.0\% - 79.99\%$
  - **C:** $60.0\% - 69.99\%$
  - **D:** $50.0\% - 59.99\%$
  - **F:** $< 50.0\%$ (Lower-inclusive boundaries)
* **Open Questions:**
  1. What is the passing mark for promotion or certificate validation? (e.g. 50.0% overall, or passing core subjects)?
  2. Are there sub-grades (e.g., B+, C+)?
* **Configured Default:** Inferred 5-band scale seeded with `is_confirmed = false`. Pass mark is unset by default.

### A5. Ranking Rules & Scope
* **Issue:** Legacy sheets rank students inside each class section.
* **Open Questions:**
  1. What is the tie-breaking policy? Standard competition ranking (1, 2, 2, 4) or dense ranking (1, 2, 2, 3)?
  2. What is the ranking basis? Total score or overall percentage?
  3. Should cross-stream ranking (e.g., across 1 MSE A and 1 MSE B, or across all Year 1) be published alongside class ranking?
* **Configured Default:** Class-level competition ranking (1, 2, 2, 4) based on `TOTAL`.

---

## Section B: Subject Catalogue & Alias Ambiguities

During analysis of `PERIODIC REPORT MARKS TERM 1_OCT-NOV.ods`, several subject codes and labels vary across sheets and terms:

| Sheet / Class | Header Label in Sheet | Canonical Code | Identified Subject Meaning | Discrepancy Note |
|---|---|---|---|---|
| 1 MSE A | `G&RELIGIOUS STUDY/10` | `G_REL` | Gender & Religious Studies | Labeled `G&RELSTUDY/10` in 1 MSE B |
| 1 MSE D | `French/20` | `FR` | French | Labeled `FR/20` in other Year 1 sheets |
| 1 ECDLPE A/B | `CREP Fine arts/10`, `CREP Music/10` | `CREP_FA`, `CREP_MUS` | Creative Arts (Fine Art / Music) | Appears as `CREP MUSIC/20`, `CREP FINE ARTS/20` in Year 2/3 |
| 1 SSLE A/B/D | `PROFP.ET.tr10` | `PE_T` | Physical Education for Teachers | Labeled `PE for T/10` in Year 1 MSE |
| 1 SSLE A/B/D | `ED&HU.DEV.PSY/10` | `EHDVP` | Education & Human Dev. Psychology | Labeled `EHDVP/10` in Year 1 MSE |
| 2 ECLPE A/B | `INT/40(BIO/10,CHEM/20/PHY/10)` | `INT_SCI` | Integrated Science (Composite) | Header indicates internal split: Bio 10, Chem 20, Phy 10. Sheet records 1 single total mark /40. |
| 2 ECLPE A/B | `TMP(SET,SS,CREP/30)` | `TMP_SET_SS_CREP` | Teaching Methods & Practice (Composite) | Composite column with single entered mark /30 |
| 2 ECLPE A/B | `/ELCS/10` | `ELCS` | English Language Communication Skills | Leading slash in column header `/ELCS/10` |
| 2 LE A vs 2 LE B | `KISW/50` vs `SNIE/20` | `KISW`, `SNIE` | Kiswahili / Spec. Needs Inclusive Ed. | 2 LE A has `KISW/50` (14 subjects); 2 LE B lacks `KISW/50` but has `SNIE/20` |
| 2 SSE A vs 2 SSE B | `ICT/20` vs `TMP CREP/10` | `ICT`, `TMP_CREP` | ICT vs Teaching Methods Crep | 2 SSE A has ICT/20; 2 SSE B has TMP CREP/10 |

---

## Section C: Specific Excel Sheet Defects & Contradictions

These defects were discovered in the actual Excel/Calc sheets provided and are verified by negative tests in `engine/tests/`:

### C1. Total Header $\neq$ Sum of Enabled Column Max Marks
* **Example 1 MSE A:**
  - **PR1:** Column max marks: $70 + 70 + 70 + 70 + 30 + 20 + 20 + 10 + 10 + 10 + 10 + 10 + 10 + 20 + 20 + 20 + 10 + 10 = \mathbf{490}$. Header label states: `TOTAL/480`.
  - **PR2 & PR3:** Sum of column max marks is $\mathbf{490}$. Header label states: `TOTAL/450`.
  - **System Defense:** The calculation engine calculates denominators dynamically by summing the `max_mark` of active columns. Header labels are never trusted as math divisors.

### C2. Score Exceeding Column Max (Over-Max Marks)
* **Example in 1 MSE A (PR1/PR3):**
  - Student `INGABIREYIMANA Rosine`: Column `PHY/70` has recorded value **`93`** (score $93 > 70$).
  - Another sheet has `ENT/10` with recorded value **`109.5`**.
  - **System Defense:** Database triggers and API validation reject any mark $> \text{max\_mark}$ or $< 0$. Data import flags these rows in preview and outputs them to a rejected rows log.

### C3. Comma as Decimal Separator
* **Example:** Marks such as `"28,43"` or `"17,5"` appear frequently in the Excel sheets.
* **System Defense:** Normalised to standard decimal (`"28.43"`) with an import warning.

### C4. Incomplete Periods Graded as Failures
* **Example:** In the legacy sheets, students who joined late or missed exams have empty cells that evaluate to zero, calculating low percentages (e.g. 15.0%) and assigning an 'F' grade.
* **System Defense:** The `BLOCK_RESULT` policy prevents generating a misleading grade or ranking until missing assessment marks are resolved or formally excused.
