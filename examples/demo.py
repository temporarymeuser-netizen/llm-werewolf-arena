"""Reproduce the published control from a source checkout, without installation."""

import json
import sys
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from werewolf_arena.cli import main
from werewolf_arena.evaluation.audit import audit
from werewolf_arena.evaluation.charts import agreement_chart, bar, faction_chart
from werewolf_arena.evaluation.public import public_summary


def demo():
    with TemporaryDirectory() as tmp:
        with redirect_stdout(StringIO()):
            code = main(["--offline", "--pairs", "3", "--seed", "42", "--quiet", "--out", tmp])
        if code:
            return code
        (run,) = Path(tmp).iterdir()
        paired = json.loads((run / "leaderboard.json").read_text())["paired"]
        expected = json.loads((ROOT / "benchmarks/paired-control.json").read_text())
        if paired != expected:
            raise ValueError("Paired counts differ from the reference fixture")
        print("LLM Werewolf Arena | OFFLINE | seeds 42, 43, 44")
        print(f"{paired['complete_pairs']} pairs reproduced | scripted seat wins")
        for name in ("first", "last"):
            row = paired["strategies"][name]
            print(f"{name:<12} {bar(row['win_rate'])}  {row['wins']}/{row['seats']} seats")
        print()
        print(faction_chart(public_summary(run)))
        print("\nGame 1 | Injected effects for testing only")
        game = json.loads((run / "game-0001.json").read_text())
        print(agreement_chart(audit(game, None, {})))
    return 0


if __name__ == "__main__":
    raise SystemExit(demo())
