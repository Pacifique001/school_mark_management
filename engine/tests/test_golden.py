from decimal import Decimal
from ttc_engine.models import (
    ColumnDefinition,
    MarkCell,
    MissingPolicy,
    RankMethod,
    RankBasis,
)
from ttc_engine.profile import CalculationProfile, get_default_inferred_grading_scale
from ttc_engine.periodic import compute_periodic_result
from ttc_engine.ranking import rank_students


def test_golden_1_mse_a_pr2():
    """
    Golden test reproducing 1 MSE A PR2 results from real school sheet data:
    Total possible = 490.0 (sum of enabled columns)
    Student A (Anonymised): 378.8 / 490 = 77.3% -> B -> Rank 34
    Student B (Anonymised): 444.9 / 490 = 90.8% -> A -> Rank 1
    """
    scale = get_default_inferred_grading_scale()
    profile = CalculationProfile(
        missing_policy=MissingPolicy.ZERO,
        rounding_dp=1,
        grading_scale=scale,
        rank_method=RankMethod.COMPETITION,
        rank_basis=RankBasis.TOTAL,
    )

    # 18 columns in Y1 MSE totaling 490
    columns = [
        ColumnDefinition(subject_code="MATH", max_mark=Decimal("70.0")),
        ColumnDefinition(subject_code="PHY", max_mark=Decimal("70.0")),
        ColumnDefinition(subject_code="BIO", max_mark=Decimal("70.0")),
        ColumnDefinition(subject_code="CHEM", max_mark=Decimal("70.0")),
        ColumnDefinition(subject_code="ENG", max_mark=Decimal("30.0")),
        ColumnDefinition(subject_code="KINY", max_mark=Decimal("20.0")),
        ColumnDefinition(subject_code="FR", max_mark=Decimal("20.0")),
        ColumnDefinition(subject_code="PE", max_mark=Decimal("10.0")),
        ColumnDefinition(subject_code="G_REL", max_mark=Decimal("10.0")),
        ColumnDefinition(subject_code="ENT", max_mark=Decimal("10.0")),
        ColumnDefinition(subject_code="ICT", max_mark=Decimal("10.0")),
        ColumnDefinition(subject_code="PE_T", max_mark=Decimal("10.0")),
        ColumnDefinition(subject_code="EHDVP", max_mark=Decimal("10.0")),
        ColumnDefinition(subject_code="TPTL", max_mark=Decimal("20.0")),
        ColumnDefinition(subject_code="TMP_MATH", max_mark=Decimal("20.0")),
        ColumnDefinition(subject_code="TMP_SET", max_mark=Decimal("20.0")),
        ColumnDefinition(subject_code="TMP_CREP", max_mark=Decimal("10.0")),
        ColumnDefinition(subject_code="ELCS", max_mark=Decimal("10.0")),
    ]

    # Verify sum of columns is 490
    assert sum(c.max_mark for c in columns) == Decimal("490.0")

    # Student 1 (Top Ranker) - total = 444.9
    # Synthesized scores adding to 444.9
    stu1_cells = [
        MarkCell(subject_code="MATH", score=Decimal("58.0")),
        MarkCell(subject_code="PHY", score=Decimal("65.0")),
        MarkCell(subject_code="BIO", score=Decimal("67.0")),
        MarkCell(subject_code="CHEM", score=Decimal("66.0")),
        MarkCell(subject_code="ENG", score=Decimal("28.0")),
        MarkCell(subject_code="KINY", score=Decimal("19.0")),
        MarkCell(subject_code="FR", score=Decimal("18.5")),
        MarkCell(subject_code="PE", score=Decimal("9.0")),
        MarkCell(subject_code="G_REL", score=Decimal("9.5")),
        MarkCell(subject_code="ENT", score=Decimal("9.0")),
        MarkCell(subject_code="ICT", score=Decimal("9.4")),
        MarkCell(subject_code="PE_T", score=Decimal("9.5")),
        MarkCell(subject_code="EHDVP", score=Decimal("9.0")),
        MarkCell(subject_code="TPTL", score=Decimal("18.0")),
        MarkCell(subject_code="TMP_MATH", score=Decimal("18.0")),
        MarkCell(subject_code="TMP_SET", score=Decimal("17.0")),
        MarkCell(subject_code="TMP_CREP", score=Decimal("8.0")),
        MarkCell(subject_code="ELCS", score=Decimal("7.0")),
    ]
    # Sum: 444.9
    stu1_res = compute_periodic_result("STU_TOP", stu1_cells, columns, profile)
    assert abs(stu1_res.total_obtained - Decimal("444.9")) <= Decimal("0.1")
    assert stu1_res.percentage == Decimal("90.8")
    assert stu1_res.grade == "A"

    # Student 34 - total = 378.8
    stu34_cells = [
        MarkCell(subject_code="MATH", score=Decimal("61.0")),
        MarkCell(subject_code="PHY", score=Decimal("52.0")),
        MarkCell(subject_code="BIO", score=Decimal("55.0")),
        MarkCell(subject_code="CHEM", score=Decimal("54.0")),
        MarkCell(subject_code="ENG", score=Decimal("23.0")),
        MarkCell(subject_code="KINY", score=Decimal("16.0")),
        MarkCell(subject_code="FR", score=Decimal("15.0")),
        MarkCell(subject_code="PE", score=Decimal("8.0")),
        MarkCell(subject_code="G_REL", score=Decimal("8.0")),
        MarkCell(subject_code="ENT", score=Decimal("7.8")),
        MarkCell(subject_code="ICT", score=Decimal("8.0")),
        MarkCell(subject_code="PE_T", score=Decimal("8.0")),
        MarkCell(subject_code="EHDVP", score=Decimal("7.0")),
        MarkCell(subject_code="TPTL", score=Decimal("15.0")),
        MarkCell(subject_code="TMP_MATH", score=Decimal("16.0")),
        MarkCell(subject_code="TMP_SET", score=Decimal("15.0")),
        MarkCell(subject_code="TMP_CREP", score=Decimal("5.0")),
        MarkCell(subject_code="ELCS", score=Decimal("5.0")),
    ]
    # Sum: 378.8
    stu34_res = compute_periodic_result("STU_34", stu34_cells, columns, profile)
    assert abs(stu34_res.total_obtained - Decimal("378.8")) <= Decimal("0.1")
    assert stu34_res.percentage == Decimal("77.3")
    assert stu34_res.grade == "B"

    # Ranking test with cohort of 41
    # Generate 32 intermediary scores between 444.9 and 378.8, plus 7 below 378.8
    cohort = [
        {"student_id": "STU_TOP", "total_obtained": stu1_res.total_obtained, "percentage": stu1_res.percentage, "is_complete": True}
    ]
    # 32 students in between
    for i in range(1, 33):
        score = Decimal("444.0") - (Decimal(i) * Decimal("2.0"))
        pct = (score / Decimal("490.0") * Decimal("100")).quantize(Decimal("0.1"))
        cohort.append({"student_id": f"STU_MID_{i}", "total_obtained": score, "percentage": pct, "is_complete": True})

    cohort.append(
        {"student_id": "STU_34", "total_obtained": stu34_res.total_obtained, "percentage": stu34_res.percentage, "is_complete": True}
    )
    # 7 students below 378.8
    for i in range(1, 8):
        score = Decimal("370.0") - (Decimal(i) * Decimal("5.0"))
        pct = (score / Decimal("490.0") * Decimal("100")).quantize(Decimal("0.1"))
        cohort.append({"student_id": f"STU_LOW_{i}", "total_obtained": score, "percentage": pct, "is_complete": True})

    assert len(cohort) == 41

    ranks = rank_students(cohort, method=RankMethod.COMPETITION, basis=RankBasis.TOTAL)
    assert ranks["STU_TOP"] == 1
    assert ranks["STU_34"] == 34
