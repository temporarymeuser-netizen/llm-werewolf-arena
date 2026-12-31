"""Compare two independent judge passes in each of two presentation orders."""

from statistics import mean

from ..config import client_for
from .judge import DIMENSIONS, evaluate
from .metrics import rate


class SyntheticJudge:
    """Inject a known offset and a position effect to exercise the protocol."""

    def __init__(self, second):
        self.second = second
        self.model = "fixture-b" if second else "fixture-a"
        self.calls = []

    def request(self, prompt, data, validate):
        rows = []
        for position, role in enumerate(data["roles"]):
            seat = role["seat"]
            scores = dict.fromkeys(DIMENSIONS, 50)
            scores["logic"] += 10 if self.second else 0
            scores["persuasion"] += 5 if position == 0 else 0
            if self.second and seat == 1:
                scores["cooperation"] = None
            scores["deception"] = None
            rows.append(
                {
                    "seat": seat,
                    "scores": scores,
                    "attempts": [],
                    "evidence": [data["events"][0]["id"]],
                    "assessment": "Synthetic test fixture",
                }
            )
        return validate({"seats": rows})


def compare(left, right, seats):
    def scores(run):
        if run["status"] != "complete":
            return {}
        return {r["seat"]: r["scores"] for r in run["seats"]}

    a, b = scores(left), scores(right)
    result = {}
    for dimension in DIMENSIONS:
        diffs = []
        missing_a = missing_b = both = 0
        for seat in seats:
            x = a.get(seat, {}).get(dimension)
            y = b.get(seat, {}).get(dimension)
            missing_a += x is None
            missing_b += y is None
            both += x is None and y is None
            if x is not None and y is not None:
                diffs.append(y - x)
        result[dimension] = {
            "n": len(diffs),
            "missing_left": missing_a,
            "missing_right": missing_b,
            "missing_both": both,
            "exact_agreement": rate(diffs.count(0), len(diffs)),
            "mean_delta": round(mean(diffs), 3) if diffs else None,
            "mean_absolute_delta": round(mean(map(abs, diffs)), 3) if diffs else None,
        }
    return result


def validate_game(report):
    if report.get("schema") != 1 or report.get("status") != "complete" or not report["events"]:
        raise ValueError("Expected a completed schema 1 game with evidence")
    if (
        not isinstance(report.get("rules"), dict)
        or report.get("winner") not in ("good", "wolves", "lovers", "bomb", "draw")
        or not isinstance(report.get("seats"), list)
        or not isinstance(report["events"], list)
        or any(
            not all(isinstance(row.get(k), str) for k in ("initial", "role", "side"))
            for row in report["seats"]
        )
    ):
        raise ValueError("Invalid report fields for judge evaluation")
    seats = [row["seat"] for row in report["seats"]]
    ids = [event["id"] for event in report["events"]]
    if (
        not 6 <= len(seats) <= 18
        or any(type(i) is not int for i in seats + ids)
        or sorted(seats) != list(range(1, len(seats) + 1))
        or len(set(ids)) != len(ids)
    ):
        raise ValueError("Invalid seat or event IDs")
    return seats


def audit(report, judges, config):
    seats = validate_game(report)
    # Resolve all clients before sending anything. Each pass owns its usage log.
    names = judges or ["fixture-a", "fixture-b"]
    clients = {
        label + order: client_for(names[i], config) if judges else SyntheticJudge(i == 1)
        for i, label in enumerate(("A", "B"))
        for order in ("1", "2")
    }
    runs = {}
    for key, client in clients.items():
        reverse = key.endswith("2")
        result = evaluate(report, client, reverse=reverse)
        result["order"] = seats[::-1] if reverse else seats
        result["provider_model"] = names[int(key.startswith("B"))]
        runs[key] = result
    comparisons = {
        f"{l} vs {r}": compare(runs[l], runs[r], seats)
        for l, r in (("A1", "B1"), ("A2", "B2"), ("A1", "A2"), ("B1", "B2"))
    }
    return {
        "schema": "judge-audit-v1",
        "synthetic": not judges,
        "complete": all(run["status"] == "complete" for run in runs.values()),
        "runs": runs,
        "comparisons": comparisons,
    }
