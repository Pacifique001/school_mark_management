from decimal import Decimal
from ttc_engine.models import RankMethod, RankBasis
from ttc_engine.ranking import rank_students


def test_competition_ranking_with_ties():
    # 4 students: S1 (400), S2 (350), S3 (350), S4 (300)
    # Competition rank should be 1, 2, 2, 4
    items = [
        {"student_id": "S1", "total_obtained": Decimal("400.0"), "percentage": Decimal("80.0"), "is_complete": True},
        {"student_id": "S2", "total_obtained": Decimal("350.0"), "percentage": Decimal("70.0"), "is_complete": True},
        {"student_id": "S3", "total_obtained": Decimal("350.0"), "percentage": Decimal("70.0"), "is_complete": True},
        {"student_id": "S4", "total_obtained": Decimal("300.0"), "percentage": Decimal("60.0"), "is_complete": True},
    ]

    ranks = rank_students(items, method=RankMethod.COMPETITION, basis=RankBasis.TOTAL)
    assert ranks["S1"] == 1
    assert ranks["S2"] == 2
    assert ranks["S3"] == 2
    assert ranks["S4"] == 4


def test_dense_ranking_with_ties():
    # 4 students: S1 (400), S2 (350), S3 (350), S4 (300)
    # Dense rank should be 1, 2, 2, 3
    items = [
        {"student_id": "S1", "total_obtained": Decimal("400.0"), "percentage": Decimal("80.0"), "is_complete": True},
        {"student_id": "S2", "total_obtained": Decimal("350.0"), "percentage": Decimal("70.0"), "is_complete": True},
        {"student_id": "S3", "total_obtained": Decimal("350.0"), "percentage": Decimal("70.0"), "is_complete": True},
        {"student_id": "S4", "total_obtained": Decimal("300.0"), "percentage": Decimal("60.0"), "is_complete": True},
    ]

    ranks = rank_students(items, method=RankMethod.DENSE, basis=RankBasis.TOTAL)
    assert ranks["S1"] == 1
    assert ranks["S2"] == 2
    assert ranks["S3"] == 2
    assert ranks["S4"] == 3


def test_ranking_unranked_incomplete_student():
    items = [
        {"student_id": "S1", "total_obtained": Decimal("400.0"), "percentage": Decimal("80.0"), "is_complete": True},
        {"student_id": "S2", "total_obtained": None, "percentage": None, "is_complete": False},
    ]
    ranks = rank_students(items)
    assert ranks["S1"] == 1
    assert ranks["S2"] is None
