"""Aggregate seats, not games. Never pool different judges or offline games."""

from collections import defaultdict
from math import ceil
from statistics import mean

from .judge import DIMENSIONS


def rate(a, b):
    return round(a / b, 5) if b else None


def usage(calls):
    times = sorted(c["ms"] for c in calls)
    return dict(
        requests=len(times),
        failed=sum(c["status"] != "ok" for c in calls),
        mean_ms=round(mean(times), 1) if times else None,
        p95_ms=times[ceil(0.95 * len(times)) - 1] if times else None,
        measured=sum(c.get("tokens") is not None for c in calls),
        **{
            key: sum(c.get(key) or 0 for c in calls)
            if any(c.get(key) is not None for c in calls)
            else None
            for key in ("tokens", "prompt_tokens", "completion_tokens")
        },
    )


def summarize(entries):
    seats = [s for s, _ in entries]
    judged = [j for _, j in entries if j]
    attempts = [a["success"] for j in judged for a in j["attempts"]]
    counted = [a for a in attempts if a is not None]
    dimensions = {}
    for d in DIMENSIONS:
        values = [j["scores"][d] for j in judged if j["scores"][d] is not None]
        dimensions[d] = {"mean": round(mean(values), 2) if values else None, "n": len(values)}
    wins = sum(s["won"] for s in seats)
    votes = sum(s["votes"] for s in seats)
    return {
        "seats": len(seats),
        "wins": wins,
        "draws": sum(s["draw"] for s in seats),
        "win_rate": rate(wins, len(seats)),
        "mean_survival": round(mean(s["survival"] for s in seats), 2),
        "votes": votes,
        "vote_accuracy": rate(sum(s["hits"] for s in seats), votes),
        "judged": len(judged),
        "scores": dimensions,
        "deception_attempts": len(attempts),
        "assessable": len(counted),
        "deception_success": rate(sum(counted), len(counted)),
        "usage": usage([c for s in seats for c in s["calls"]]),
    }


def leaderboard(reports):
    groups = defaultdict(list)
    for r in reports:
        if r["status"] != "complete":
            continue
        judge = r["judge"]
        by_seat = (
            {row["seat"]: row for row in judge["seats"]} if judge["status"] == "complete" else {}
        )
        for s in r["seats"]:
            if s["model"] == "human":
                continue
            for kind, value in [
                ("model", "all"),
                ("role", s["role"]),
                ("side", s["side"]),
                ("strategy", s["strategy"]),
            ]:
                groups[(s["model"], kind, value)].append((s, by_seat.get(s["seat"])))
    rows = [
        dict(model=m, group=k, value=v, **summarize(entries))
        for (m, k, v), entries in groups.items()
    ]
    return {
        "games": len(reports),
        "completed": sum(r["status"] == "complete" for r in reports),
        "judge_usage": usage([c for r in reports for c in r["judge"].get("calls", [])]),
        "rows": sorted(
            rows, key=lambda x: (x["group"] != "model", x["group"], -x["win_rate"], x["model"])
        ),
    }
