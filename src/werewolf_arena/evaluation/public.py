"""Construct aggregate output from counts only. Never copy report metadata."""

import json
from collections import Counter

from .metrics import rate

SIDES = ("good", "wolves", "bomb", "lovers")


def public_summary(folder):
    games = Counter()
    seats = Counter()
    wins = Counter()
    skipped = 0
    for path in sorted(folder.glob("game-*.json")):
        report = json.loads(path.read_text(encoding="utf-8"))
        if type(report.get("schema")) is not int or report["schema"] != 1:
            raise ValueError("Unsupported report schema")
        if report.get("status") not in ("complete", "incomplete"):
            raise ValueError("Unsupported game report")
        if report["status"] == "incomplete":
            skipped += 1
            continue
        winner = report["winner"]
        rows = report["seats"]
        if winner not in (*SIDES, "draw") or not isinstance(rows, list) or not 6 <= len(rows) <= 18:
            raise ValueError("Invalid game outcome or seat count")
        games[winner] += 1
        for row in rows:
            side = row["side"]
            if side not in SIDES or type(row["won"]) is not bool or row["won"] != (side == winner):
                raise ValueError("Invalid seat outcome")
            if row["model"] != "human":
                seats[side] += 1
                wins[side] += side == winner
    if not games and not skipped:
        raise ValueError("No game reports found. Select one run directory.")
    return {
        "schema": "public-summary-v1",
        "completed_games": games.total(),
        "incomplete_games": skipped,
        "draws": games["draw"],
        "by_final_side": {
            side: {
                "games_won": games[side],
                "seats": seats[side],
                "wins": wins[side],
                "win_rate": rate(wins[side], seats[side]),
            }
            for side in SIDES
            if games[side] or seats[side]
        },
    }
