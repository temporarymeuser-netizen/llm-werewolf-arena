import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from werewolf_arena.cli import main
from werewolf_arena.evaluation.paired import pair_summary
from werewolf_arena.evaluation.report import save

ROOT = Path(__file__).resolve().parents[1]


class Experiments(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def invoke(self, *args, status=0):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            result = main(list(args))
        self.assertEqual(result, status, err.getvalue())
        return out.getvalue()

    def test_published_control(self):
        self.invoke("--offline", "--pairs", "3", "--seed", "42", "--quiet", "--out", str(self.root))
        (folder,) = self.root.iterdir()
        games = [json.loads(p.read_text()) for p in sorted(folder.glob("game-*.json"))]
        self.assertEqual([g["seed"] for g in games], [42, 42, 43, 43, 44, 44])
        for i, game in enumerate(games):
            self.assertEqual(game["pair"]["id"], i // 2 + 1)
            self.assertEqual(game["pair"]["leg"], i % 2 + 1)
            self.assertEqual(game["pair"]["assignment"], [s["strategy"] for s in game["seats"]])
            if i % 2:
                for a, b in zip(games[i - 1]["seats"], game["seats"], strict=True):
                    self.assertEqual(a["initial"], b["initial"])
                    self.assertNotEqual(a["strategy"], b["strategy"])
        expected = json.loads((ROOT / "benchmarks/paired-control.json").read_text())
        self.assertEqual(json.loads((folder / "leaderboard.json").read_text())["paired"], expected)
        games[3]["status"] = "incomplete"
        summary = pair_summary(games[:-1])
        self.assertEqual(summary["complete_pairs"], 1)
        self.assertEqual(summary["excluded_pairs"], 2)
        self.assertEqual(summary["strategies"]["first"]["seats"], 6)

    def test_interrupted_pair(self):
        self.invoke(
            "--offline",
            "--pairs",
            "1",
            "--max-days",
            "1",
            "--seed",
            "42",
            "--quiet",
            "--out",
            str(self.root),
            status=2,
        )
        board = json.loads(next(self.root.glob("*/leaderboard.json")).read_text())
        self.assertEqual(board["paired"]["excluded_pairs"], 1)
        self.assertEqual(board["paired"]["strategies"], {})

    def test_model_assignment(self):
        # Exercise the actual prompt selection and deal construction without making requests.
        from werewolf_arena.cli import args_for, play
        from werewolf_arena.config import load

        args = args_for(["--pairs", "1", "--quiet", "--model", "test:a", "--model", "test:b"])
        cfg = load(ROOT / "examples/arena.toml")
        with (
            patch("werewolf_arena.cli.client_for", return_value=None),
            patch("werewolf_arena.cli.Game.play"),
            patch("werewolf_arena.cli.LLMAgentPlayer") as player,
        ):
            player.return_value.client = None
            games = [play(args, cfg, 42, k)[0] for k in range(2)]
        self.assertEqual([r["model"] for r in games[0]["seats"]], ["test:a", "test:b"] * 3)
        self.assertEqual(games[0]["seed"], games[1]["seed"])
        prompts = [c.args[1] for c in player.call_args_list]
        self.assertEqual(
            prompts, ["", cfg["prompts"]["evidence"]] * 3 + [cfg["prompts"]["evidence"], ""] * 3
        )
        for a, b in zip(*(g["seats"] for g in games), strict=True):
            self.assertEqual(a["model"], b["model"])
            self.assertNotEqual(a["strategy"], b["strategy"])

    def test_costs(self):
        call = {"prompt_tokens": 10, "completion_tokens": 2, "status": "ok"}
        report = {
            "schema": 1,
            "mode": "arena",
            "status": "complete",
            "seats": [{"model": "example:player", "calls": [dict(call, status="invalid"), call]}],
            "judge": {"provider_model": "example:judge", "calls": [call]},
        }
        path = self.root / "game-0001.json"

        def calculate():
            save(path, report)
            return json.loads(
                self.invoke(
                    "--estimate-cost",
                    str(self.root),
                    "--prices",
                    str(ROOT / "examples/prices.toml"),
                )
            )

        costs = calculate()
        self.assertEqual(costs["players"]["requests"], 2)
        self.assertEqual(float(costs["players"]["total_usd"]), 0.000054)
        self.assertEqual(float(costs["judge"]["total_usd"]), 0.000036)
        report["judge"]["provider_model"] = "unknown:model"
        del call["completion_tokens"]
        costs = calculate()
        self.assertIsNone(costs["judge"]["total_usd"])
        self.assertIsNone(costs["players"]["output_usd"])
        self.assertIsNone(costs["players"]["total_usd"])
        self.assertEqual(float(costs["players"]["input_usd"]), 0.00003)
        self.assertEqual(costs["players"]["output_unknown_requests"], 1)
        report["rejudged"] = True
        self.assertEqual(calculate()["players"]["requests"], 0)

    def test_invalid_rate(self):
        prices = self.root / "bad.toml"
        prices.write_text('["example:test"]\ninput = nan')
        self.assertEqual(
            self.invoke("--estimate-cost", str(self.root), "--prices", str(prices), status=2), ""
        )
