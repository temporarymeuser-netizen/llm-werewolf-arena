"""Matched deals with a fixed model in each seat and exchanged strategies."""

from .metrics import rate


def pair_summary(reports):
    totals = {}
    count = 0
    for i in range(0, len(reports), 2):
        pair = reports[i : i + 2]
        if len(pair) < 2 or any(r["status"] != "complete" for r in pair):
            continue
        count += 1
        for game in pair:
            for seat in game["seats"]:
                row = totals.setdefault(seat["strategy"], {"wins": 0, "seats": 0})
                row["wins"] += seat["won"]
                row["seats"] += 1
    for row in totals.values():
        row["win_rate"] = rate(row["wins"], row["seats"])
    return {
        "complete_pairs": count,
        "excluded_pairs": (len(reports) + 1) // 2 - count,
        "strategies": totals,
    }
