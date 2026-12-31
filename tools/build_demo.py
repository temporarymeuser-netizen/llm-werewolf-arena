"""Regenerate the public sample from the offline control, never from user reports."""

import json
from pathlib import Path

from werewolf_arena.cli import args_for, play


def sample():
    args = args_for(["--offline", "--pairs", "3", "--quiet", "--seed", "42"])
    games = []
    for index in range(args.games):
        seed = args.seed + index // 2
        report, judge, _ = play(args, {}, seed, index)
        if judge is not None or report["status"] != "complete":
            raise ValueError("Expected completed offline game")
        steps = []
        for event in report["events"]:
            if event["readers"] != "public":
                continue
            kind = event["kind"]
            if kind not in ("night", "dawn", "votes", "exiled", "no_exile", "end"):
                continue
            step = {"day": event["day"], "kind": kind}
            if kind == "votes":
                step["votes"] = {str(voter): target for voter, target in event["votes"].items()}
                step["runoff"] = event["phase"].endswith("runoff")
            if kind in ("dawn", "exiled"):
                step["deaths"] = event["deaths"]
            steps.append(step)
        games.append(
            {
                "seed": seed,
                "leg": report["pair"]["leg"],
                "winner": report["winner"],
                "seats": [
                    {k: row[k] for k in ("role", "strategy", "won", "survival", "votes", "hits")}
                    for row in report["seats"]
                ],
                "steps": steps,
            }
        )
    return games


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "site" / "games.json"
    path.write_text(json.dumps(sample(), separators=(",", ":")) + "\n", encoding="utf-8")
