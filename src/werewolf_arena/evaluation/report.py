import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def save(path, data):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as f:
        json.dump(data, f, ensure_ascii=True, indent=2, allow_nan=False)
    os.replace(f.name, path)


def report_for(game, seed, models, strategies):
    rows = []
    for i, p in game.seats.items():
        votes = [
            e
            for e in game.events
            if e["kind"] == "vote_truth" and e["seat"] == i and e["side"] == "good"
        ]
        client = getattr(game.players[i], "client", None)
        rows.append(
            {
                "seat": i,
                "model": models[i - 1],
                "strategy": strategies[i - 1],
                "initial": game.deck[i - 1],
                "role": p.role,
                "side": game.side(i),
                "won": game.side(i) == game.result,
                "draw": game.result == "draw",
                "survival": p.died or game.day,
                "causes": p.causes,
                "votes": len(votes),
                "hits": sum(e["wolf"] for e in votes),
                "calls": client.calls if client else [],
            }
        )
    return {
        "schema": 1,
        "seed": seed,
        "status": "complete" if game.result else "incomplete",
        "rules": game.rules,
        "winner": game.result,
        "events": game.events,
        "seats": rows,
        "judge": {"status": "pending" if game.result else "skipped", "seats": []},
    }
