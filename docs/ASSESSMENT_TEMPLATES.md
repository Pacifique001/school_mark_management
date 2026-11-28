# TTC SAVE — Assessment Templates Specification

**School:** 221311 - TTC SAVE · **Academic Year:** 2026/2027  
**Seed File:** `db/seed/assessment_templates.seed.json`

This document specifies the exact periodic assessment templates extracted from TTC SAVE's official marks sheets. These templates define the continuous assessment columns and default maximum marks for each level and combination across Periodic Reports 1, 2, and 3.

---

## 1. Summary of Combinations & Levels

| Level | Combination Code | Combination Name | Streams / Classes | Template Columns | Period Max Sum |
|---|---|---|---|---|---|
| Year 1 | `MSE` | Mathematics and Sciences Education | 1 MSE A, 1 MSE B, 1 MSE C, 1 MSE D | 18 | 490 (PR1/PR2), 485 (PR3)* |
| Year 1 | `ECDLPE` | ECD and Lower Primary Education | 1 ECDLPE A, 1 ECDLPE B | 21 | 510 |
| Year 1 | `SSLE` | Social Sciences and Languages Education | 1 SSLE A, 1 SSLE B, 1 SSLE C, 1 SSLE D | 14 | 410 |
| Year 2 | `SME` | Science and Mathematics Education | 2 SME A, 2 SME B | 14 | 450 |
| Year 2 | `SSE` | Social Sciences Education | 2 SSE A, 2 SSE B | 14 | 410 |
| Year 2 | `LE` | Languages Education | 2 LE A, 2 LE B | 14 | 450 |
| Year 2 | `ECLPE` | Early Childhood & Lower Primary Education | 2 ECLPE A, 2 ECLPE B | 14 | 430 (PR1: 420)* |
| Year 3 | `SME` | Science and Mathematics Education | 3 SME A, 3 SME B, 3 SME C | 20 | 530 |
| Year 3 | `ECLPE` | Early Childhood & Lower Primary Education | 3 ECLPE | 19 | 500 |
| Year 3 | `LE` | Languages Education | 3 LE A, 3 LE B | 18 | 520 |
| Year 3 | `SSE` | Social Sciences Education | 3 SSE A, 3 SSE B | 20 | 520 |

*\*Notes on Period Overrides:*
- In Year 1 MSE, `TMP_SET` has default max 20, but is 15 in PR3.
- In Year 2 ECLPE, `FOE` has default max 60, but is 50 in PR1.

---

## 2. Detailed Template Specifications

### 2.1 Year 1 MSE (18 Columns)
1. `MATH` - 70.0
2. `PHY` - 70.0
3. `BIO` - 70.0
4. `CHEM` - 70.0
5. `ENG` - 30.0
6. `KINY` - 20.0
7. `FR` - 20.0
8. `PE` - 10.0
9. `G_REL` - 10.0
10. `ENT` - 10.0
11. `ICT` - 10.0
12. `PE_T` - 10.0
13. `EHDVP` - 10.0
14. `TPTL` - 20.0
15. `TMP_MATH` - 20.0
16. `TMP_SET` - 20.0 (Override: 15.0 in PR3)
17. `TMP_CREP` - 10.0
18. `ELCS` - 10.0

### 2.2 Year 1 ECDLPE (21 Columns)
1. `KINY` - 70.0
2. `ENG` - 70.0
3. `FR` - 70.0
4. `KISW` - 30.0
5. `B_MATH` - 30.0
6. `PE` - 10.0
7. `REL` - 10.0
8. `ENT` - 10.0
9. `ICT` - 10.0
10. `PE_T` - 10.0
11. `EHDVP` - 10.0
12. `TPTL` - 20.0
13. `CREP_FA` - 10.0
14. `CREP_MUS` - 10.0
15. `PRE_TMP` - 20.0
16. `ELCS` - 10.0
17. `MATH_TMP` - 20.0
18. `CR_ARTS_TMP` - 10.0
19. `SET_TMP` - 10.0
20. `TMP_KINY` - 10.0
21. `LANG_DEV_ECD` - 20.0

### 2.3 Year 1 SSLE (14 Columns)
1. `LIT_ENG` - 70.0
2. `GEO` - 70.0
3. `HIST` - 70.0
4. `FR` - 30.0
5. `KISW` - 30.0
6. `KINY` - 30.0
7. `B_MATH` - 30.0
8. `PE` - 10.0
9. `G_REL` - 10.0
10. `ENT` - 10.0
11. `ICT` - 10.0
12. `PE_T` - 10.0
13. `EHDVP` - 10.0
14. `TPTL` - 20.0

### 2.4 Year 2 SME (14 Columns)
1. `FOE` - 50.0
2. `MATH` - 60.0
3. `CHEM` - 50.0
4. `BIO` - 50.0
5. `PHY` - 50.0
6. `ENG` - 40.0
7. `KINY` - 20.0
8. `ENT` - 20.0
9. `TP` - 30.0
10. `TMP_SET` - 10.0
11. `CREP_MUS` - 10.0
12. `CREP_FA` - 10.0
13. `PE` - 10.0
14. `FR` - 20.0

### 2.5 Year 2 SSE (14 Columns)
1. `FOE` - 50.0
2. `GEO` - 60.0
3. `HIST` - 50.0
4. `ECO` - 50.0
5. `REL` - 30.0
6. `CREP_MUS` - 20.0
7. `CREP_FA` - 20.0
8. `KINY` - 20.0
9. `ENG` - 40.0
10. `ENT` - 20.0
11. `INTEGR` - 10.0
12. `TP` - 30.0
13. `PE` - 10.0
14. `ICT` - 20.0

### 2.6 Year 2 LE (14 Columns)
1. `FOE` - 50.0
2. `FR` - 70.0
3. `ENG` - 70.0
4. `KINY` - 60.0
5. `CREP_MUS` - 20.0
6. `CREP_FA` - 20.0
7. `KISW` - 50.0
8. `MATH` - 20.0
9. `ENT` - 20.0
10. `TP` - 30.0
11. `TMP_FR` - 10.0
12. `PE` - 10.0
13. `INTEGR` - 10.0
14. `ICT` - 20.0

### 2.7 Year 2 ECLPE (14 Columns)
1. `FOE` - 60.0 (Override: 50.0 in PR1)
2. `ENG` - 50.0
3. `KINY` - 50.0
4. `MATH` - 30.0
5. `CREP_FA` - 20.0
6. `INT_SCI` - 40.0
7. `SOC_STUD` - 40.0
8. `CREP_MUS` - 20.0
9. `ENT` - 20.0
10. `TP` - 40.0
11. `TMP_SET_SS_CREP` - 30.0
12. `TMP_REL` - 10.0
13. `PE` - 10.0
14. `ICT` - 20.0

### 2.8 Year 3 SME (20 Columns)
1. `FOE` - 50.0
2. `MATH` - 60.0
3. `CHEM` - 50.0
4. `BIO` - 50.0
5. `PHY` - 50.0
6. `ENG` - 40.0
7. `KINY` - 20.0
8. `ENT` - 20.0
9. `TP` - 30.0
10. `TMP_SET` - 10.0
11. `CREP_MUS` - 10.0
12. `CREP_FA` - 10.0
13. `PE` - 10.0
14. `FR` - 20.0
15. `ICT` - 20.0
16. `SNIE` - 20.0
17. `REL` - 10.0
18. `KISW` - 10.0
19. `SOC_STUD` - 20.0
20. `ELCS` - 10.0

### 2.9 Year 3 ECLPE (19 Columns)
1. `FOE` - 60.0
2. `ENG` - 50.0
3. `KINY` - 50.0
4. `MATH` - 30.0
5. `CREP_FA` - 20.0
6. `INT_SCI` - 40.0
7. `SOC_STUD` - 40.0
8. `CREP_MUS` - 20.0
9. `ENT` - 20.0
10. `TP` - 40.0
11. `TMP_SET_SS_CREP` - 30.0
12. `TMP_REL` - 10.0
13. `PE` - 10.0
14. `ICT` - 20.0
15. `SNIE` - 20.0
16. `REL` - 10.0
17. `FR` - 40.0
18. `KISW` - 10.0
19. `ELCS` - 10.0

### 2.10 Year 3 LE (18 Columns)
1. `FOE` - 50.0
2. `FR` - 70.0
3. `ENG` - 70.0
4. `KINY` - 60.0
5. `CREP_MUS` - 20.0
6. `CREP_FA` - 20.0
7. `KISW` - 50.0
8. `MATH` - 20.0
9. `ENT` - 20.0
10. `TP` - 30.0
11. `TMP_FR` - 10.0
12. `PE` - 10.0
13. `INTEGR` - 10.0
14. `ICT` - 20.0
15. `SNIE` - 20.0
16. `REL` - 10.0
17. `SOC_STUD` - 20.0
18. `ELCS` - 10.0

### 2.11 Year 3 SSE (20 Columns)
1. `FOE` - 50.0
2. `GEO` - 50.0
3. `HIST` - 50.0
4. `ECO` - 50.0
5. `REL` - 30.0
6. `CREP_MUS` - 20.0
7. `CREP_FA` - 20.0
8. `KINY` - 20.0
9. `ENG` - 40.0
10. `ENT` - 20.0
11. `INTEGR` - 10.0
12. `TP` - 30.0
13. `TMP_SOS` - 10.0
14. `TMP_CREP` - 10.0
15. `PE` - 10.0
16. `ICT` - 20.0
17. `SNIE` - 20.0
18. `MATH` - 30.0
19. `FR` - 10.0
20. `KISW` - 10.0
