"""Local post-run estimates, including failed attempts with reported usage."""

import json
import tomllib
from decimal import Decimal


def rates(path):
    with path.open("rb") as stream:
        table = tomllib.load(stream, parse_float=Decimal)
    for key, row in table.items():
        if ":" not in key or not isinstance(row, dict) or set(row) - {"input", "output"}:
            raise ValueError("Use provider:model tables with input and output rates")
        for value in row.values():
            if (
                type(value) not in (int, Decimal)
                or not Decimal(value).is_finite()
                or not 0 <= value <= 10**12
            ):
                raise ValueError("Expected finite nonnegative USD rates up to 1e12")
    return table


def subtotal(attempts, table):
    result = {"requests": len(attempts)}
    total = Decimal(0)
    missing = False
    for direction, field in (("input", "prompt_tokens"), ("output", "completion_tokens")):
        cost = Decimal(0)
        unknown = 0
        for model, call in attempts:
            key = model if ":" in model else f"openai:{model}"
            price = table.get(key, {}).get(direction)
            tokens = call.get(field)
            if price is None or type(tokens) is not int or tokens < 0:
                unknown += 1
                continue
            cost += Decimal(price) * tokens / 1_000_000
        missing |= bool(unknown)
        result[direction + "_unknown_requests"] = unknown
        result[direction + "_usd"] = None if unknown else str(cost)
        total += cost
    result["total_usd"] = None if missing else str(total)
    return result


def estimate(folder, price_path):
    table = rates(price_path)
    players, judges = [], []
    files = sorted(folder.glob("game-*.json"))
    if not files:
        raise ValueError("Select a single run directory with game reports")
    for path in files:
        report = json.loads(path.read_text(encoding="utf-8"))
        if report["schema"] != 1:
            raise ValueError("Unsupported game schema")
        if not report.get("rejudged"):
            if report["mode"] == "mixed" and report["status"] == "incomplete":
                raise ValueError("Player usage unavailable for interrupted mixed games")
            for seat in report["seats"]:
                players.extend((seat["model"], call) for call in seat["calls"])
        judge = report["judge"]
        judges.extend((judge.get("provider_model") or "", call) for call in judge.get("calls", []))
    return {"players": subtotal(players, table), "judge": subtotal(judges, table)}
