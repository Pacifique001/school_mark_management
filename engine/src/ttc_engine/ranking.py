from decimal import Decimal
from typing import Dict, List, Optional, Tuple, Any
from .models import RankMethod, RankBasis


def rank_students(
    items: List[Dict[str, Any]],
    method: RankMethod = RankMethod.COMPETITION,
    basis: RankBasis = RankBasis.TOTAL,
    include_zero_students: bool = True,
) -> Dict[str, Optional[int]]:
    """
    Ranks students based on the specified ranking method and basis.
    items: list of dicts with keys: 'student_id', 'total_obtained', 'percentage', 'is_complete'
    Returns a dict mapping student_id -> rank (or None if incomplete/unranked).
    """
    rank_map: Dict[str, Optional[int]] = {}

    # Separate rankable students from unrankable
    eligible: List[Tuple[str, Decimal, Decimal]] = []
    for item in items:
        sid = item["student_id"]
        is_complete = item.get("is_complete", True)
        tot = item.get("total_obtained")
        pct = item.get("percentage")

        if not is_complete or tot is None or pct is None:
            rank_map[sid] = None
            continue

        if not include_zero_students and tot == Decimal("0"):
            rank_map[sid] = None
            continue

        # (student_id, primary_sort_val, secondary_sort_val)
        if basis == RankBasis.TOTAL:
            eligible.append((sid, tot, pct))
        else:
            eligible.append((sid, pct, tot))

    if not eligible:
        return rank_map

    # Sort descending by primary value, then secondary value
    eligible.sort(key=lambda x: (x[1], x[2]), reverse=True)

    current_rank = 1
    current_dense_rank = 1

    for idx, (sid, score, secondary) in enumerate(eligible):
        if idx == 0:
            assigned_rank = 1
        else:
            prev_sid, prev_score, prev_secondary = eligible[idx - 1]
            if score == prev_score:
                # Tie
                if method == RankMethod.COMPETITION:
                    assigned_rank = rank_map[prev_sid]
                else:  # DENSE
                    assigned_rank = rank_map[prev_sid]
            else:
                # Difference
                if method == RankMethod.COMPETITION:
                    assigned_rank = idx + 1
                else:  # DENSE
                    current_dense_rank += 1
                    assigned_rank = current_dense_rank

        rank_map[sid] = assigned_rank

    return rank_map
