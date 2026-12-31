"""Matched differences across two independent repeats of the four-pass audit."""

import json
from collections import defaultdict
from math import sqrt
from statistics import mean, stdev

from ..providers.openai_compatible import MAX_ATTEMPTS
from .audit import audit, validate_game
from .judge import DIMENSIONS
from .metrics import usage


def matched(repeats, judge, seats):
    # Columns: original, reversed, original again, reversed again.
    columns = []
    for result in repeats:
        for order in ("1", "2"):
            run = result["runs"][judge + order]
            rows = run["seats"] if run["status"] == "complete" else []
            columns.append({row["seat"]: row["scores"] for row in rows})
    metrics = {}
    for dim in DIMENSIONS:
        same, cross = [], []
        for seat in seats:
            values = [col.get(seat, {}).get(dim) for col in columns]
            if None in values:
                continue
            a, b, c, d = values
            same.append((abs(a - c) + abs(b - d)) / 2)
            cross.append(mean(abs(x - y) for x in (a, c) for y in (b, d)))
        metrics[dim] = {
            "matched": len(same),
            "missing": len(seats) - len(same),
            "same": mean(same) if same else None,
            "cross": mean(cross) if cross else None,
        }
    return metrics


def summarize(games, judge, dim):
    groups = defaultdict(list)
    matched_seats = missing = 0
    for game in games:
        row = game["metrics"][judge][dim]
        matched_seats += row["matched"]
        missing += row["missing"]
        if row["matched"]:
            groups[game["seed"]].append(row)
    same = [mean(row["same"] for row in rows) for rows in groups.values()]
    cross = [mean(row["cross"] for row in rows) for rows in groups.values()]
    gaps = [b - a for a, b in zip(same, cross, strict=True)]
    return {
        "matched_seats": matched_seats,
        "missing_seats": missing,
        "games": sum(map(len, groups.values())),
        "deals": len(groups),
        "same": round(mean(same), 4) if same else None,
        "cross": round(mean(cross), 4) if cross else None,
        "gap": round(mean(gaps), 4) if gaps else None,
        "gap_se": round(stdev(gaps) / sqrt(len(gaps)), 4) if len(gaps) > 1 else None,
    }


def study(folder, judges, config, limit):
    sources = []
    skipped = 0
    for path in sorted(folder.glob("game-*.json")):
        report = json.loads(path.read_text(encoding="utf-8"))
        if report.get("schema") == 1 and report.get("status") == "incomplete":
            skipped += 1
            continue
        validate_game(report)
        if type(report.get("seed")) is not int:
            raise ValueError("Study requires an integer deal seed")
        sources.append((path.name, report))
    if not sources:
        raise ValueError("No completed game reports found")
    maximum = len(sources) * 2 * 4 * MAX_ATTEMPTS if judges else 0
    if judges and (limit is None or limit < maximum):
        raise ValueError(f"Live study requires --max-judge-attempts of at least {maximum}")
    games = []
    calls = []
    pending = 0
    for name, report in sources:
        repeats = [audit(report, judges, config) for _ in range(2)]
        for result in repeats:
            for run in result["runs"].values():
                calls.extend(run["calls"])
                pending += run["status"] != "complete"
        seats = [row["seat"] for row in report["seats"]]
        games.append(
            {
                "source": name,
                "seed": report["seed"],
                "repeats": repeats,
                "metrics": {j: matched(repeats, j, seats) for j in "AB"},
            }
        )
    return {
        "schema": "judge-study-v1",
        "complete": pending == 0,
        "synthetic": not judges,
        "skipped_games": skipped,
        "pending_passes": pending,
        "max_attempts": maximum,
        "usage": usage(calls),
        "games": games,
        "summary": {j: {d: summarize(games, j, d) for d in DIMENSIONS} for j in "AB"},
    }


def study_chart(result):
    def number(x):
        return "n/a" if x is None else f"{x:.3f}"

    mode = "SYNTHETIC" if result["synthetic"] else "LIVE"
    lines = [
        f"{mode} | {len(result['games'])} games | {result['skipped_games']} skipped | {result['pending_passes']} pending passes",
        "Judge / score       same    cross      gap   gap SE   deals  rated  missing",
    ]
    for judge, items in result["summary"].items():
        for dim, row in items.items():
            stats = " ".join(f"{number(row[k]):>8}" for k in ("same", "cross", "gap", "gap_se"))
            lines.append(
                f"{judge} {dim:<13} {stats} {row['deals']:6} {row['matched_seats']:6} {row['missing_seats']:7}"
            )
    return "\n".join(lines)
