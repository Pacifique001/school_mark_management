# TTC SAVE — Academic Calculation Engine Rules

**Package:** `engine/src/ttc_engine`  
**Precision Standard:** Python `decimal.Decimal` exclusively (no IEEE 754 floating point arithmetic).

---

## 1. Dynamic Denominator & Total Calculation

### 1.1 Column Maximums and Totals
For any periodic assessment run for a student $s$ across active columns $C$:

$$\text{Total Possible} = \sum_{c \in C} \text{max\_mark}_c$$

$$\text{Total Scored}_s = \sum_{c \in C} \text{score}_{s, c}$$

> **Critical Rule:** The denominator $\text{Total Possible}$ is computed dynamically from enabled columns. Header labels from legacy spreadsheets (such as `TOTAL/450` when the sum is 490) are explicitly ignored during calculation.

---

## 2. Percentage Calculation & Rounding

$$\text{Raw Percentage} = \left( \frac{\text{Total Scored}_s}{\text{Total Possible}} \right) \times 100$$

- **Rounding Standard:** Half-Up (`ROUND_HALF_UP`) to 1 decimal place (e.g., $77.25\% \to 77.3\%$, $90.78\% \to 90.8\%$).
- Implemented via:
  ```python
  from decimal import Decimal, ROUND_HALF_UP

  percentage = ((total_scored / total_possible) * Decimal('100')).quantize(
      Decimal('0.1'), rounding=ROUND_HALF_UP
  )
  ```

---

## 3. Missing Marks & Attendance Policies

A blank entry in a marks grid indicates "not entered" or "missing", **never zero**. The behavior is governed by the active `CalculationProfile`:

1. **`BLOCK_RESULT` (Default System Policy):**
   - If any required assessment column has no mark and flag is not `EXCUSED`/`EXEMPT`:
   - `completeness_status = INCOMPLETE`
   - `percentage = None`, `grade = None`, `rank = None`
   - Result is flagged as blocked until the teacher enters the missing mark or the Dean excuses it.
2. **`ZERO` (Configurable Policy):**
   - Missing marks are evaluated as `score = Decimal('0.0')`.
   - Result is computed, typically resulting in a deflated percentage and 'F' grade.
3. **`EXCLUDE_FROM_DENOMINATOR` (Configurable Policy):**
   - For legitimate excuses: the subject's maximum mark is deducted from the student's $\text{Total Possible}$.
   - Percentage is computed on the remaining subjects:
     $$\text{Adjusted Possible}_s = \sum_{c \in C, \text{status} \neq \text{EXCUSED}} \text{max\_mark}_c$$

---

## 4. Letter Grading Logic

The engine determines letter grades by matching the rounded percentage against lower-inclusive grade boundaries:

$$\text{Grade} = 
\begin{cases} 
\text{A} & \text{if } \text{Percentage} \ge 80.0 \\ 
\text{B} & \text{if } 70.0 \le \text{Percentage} < 80.0 \\ 
\text{C} & \text{if } 60.0 \le \text{Percentage} < 70.0 \\ 
\text{D} & \text{if } 50.0 \le \text{Percentage} < 60.0 \\ 
\text{F} & \text{if } \text{Percentage} < 50.0 
\end{cases}$$

- All boundary thresholds are parameters stored in `result.grade_boundaries` and can be customized per school level.

---

## 5. Ranking Algorithms

Student ranking is computed over a designated cohort (default: Class Section) ordered by the configured ranking basis (default: `TOTAL` descending, tie-break on `PERCENTAGE` descending).

### 5.1 Competition Ranking (`COMPETITION` - Default)
- Standard 1224 competition ranking:
  - If two students tie for rank 2, both receive rank 2.
  - The next student receives rank 4.
- Formula:
  $$\text{Rank}_i = 1 + \sum_{j \neq i} \mathbb{I}(\text{Score}_j > \text{Score}_i)$$

### 5.2 Dense Ranking (`DENSE` - Configurable)
- Dense 1223 ranking:
  - If two students tie for rank 2, both receive rank 2.
  - The next student receives rank 3.

---

## 6. Selection Methods (Continuous Assessment Final Mark)

When a teacher submits selected assessments for a subject's final term CA:

1. **`SINGLE`:**
   $$\text{Final CA} = \text{score}_{\text{chosen}} \times \left( \frac{\text{contributes\_max}}{\text{max\_mark}_{\text{chosen}}} \right)$$
2. **`AVERAGE`:**
   $$\text{Final CA} = \left( \frac{1}{N} \sum_{i=1}^N \frac{\text{score}_i}{\text{max}_i} \right) \times \text{contributes\_max}$$
3. **`SUM`:**
   $$\text{Final CA} = \sum_{i=1}^N \text{score}_i$$
4. **`BEST_N`:**
   - Selects the top $N$ percentage scores from the chosen set and averages them scaled to `contributes_max`.
5. **`WEIGHTED`:**
   $$\text{Final CA} = \sum_{i=1}^N \left( \frac{\text{score}_i}{\text{max}_i} \times \frac{\text{weight}_i}{100} \right) \times \text{contributes\_max}$$

---

## 7. Term Aggregation (Final Report)

Continuous assessment (CA) and End-of-Term Examination (Exam) are combined via active `term_rule_components`:

$$\text{Final Subject Mark} = \left( \frac{\text{CA Score}}{\text{CA Max}} \times W_{\text{CA}} \right) + \left( \frac{\text{Exam Score}}{\text{Exam Max}} \times W_{\text{Exam}} \right)$$

Where $W_{\text{CA}} + W_{\text{Exam}} = 100.0\%$.
