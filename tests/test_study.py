import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from werewolf_arena.cli import main
from werewolf_arena.engine.game import Incomplete
from werewolf_arena.evaluation.audit import SyntheticJudge
from werewolf_arena.evaluation.study import matched, summarize


class StudyTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        with redirect_stdout(StringIO()):
            self.assertEqual(
                main(["--offline", "--quiet", "--seed", "42", "--pairs", "1", "--out", tmp.name]), 0
            )
        (self.run,) = self.root.iterdir()
        self.args = ["--repeatability", str(self.run), "--out", tmp.name]

    def result(self):
        return json.loads(next(self.root.glob("*/study.json")).read_bytes())

    def test_no_calls_or_mutations(self):
        (self.run / "game-0003.json").write_text('{"schema":1,"status":"incomplete"}')
        original = {p: p.read_bytes() for p in self.run.iterdir()}
        out = StringIO()
        with redirect_stdout(out), patch("werewolf_arena.evaluation.audit.client_for") as provider:
            self.assertEqual(main(self.args + ["--offline"]), 0)
            provider.assert_not_called()
        self.assertEqual(original, {p: p.read_bytes() for p in self.run.iterdir()})
        self.assertIn("SYNTHETIC", out.getvalue())
        data = self.result()
        self.assertEqual(data["skipped_games"], 1)
        self.assertEqual(data["usage"]["requests"], 0)
        row = data["summary"]["A"]["persuasion"]
        self.assertEqual((row["games"], row["deals"], row["matched_seats"]), (2, 1, 12))
        self.assertEqual(row["same"], 0)
        self.assertEqual(row["gap"], 1.6667)
        self.assertIsNone(row["gap_se"])
        self.assertIsNone(data["summary"]["A"]["deception"]["gap"])
        self.assertEqual(data["summary"]["B"]["cooperation"]["missing_seats"], 2)

    def test_live_limit_precedes_calls(self):
        with (
            redirect_stderr(StringIO()),
            patch("werewolf_arena.evaluation.audit.client_for") as provider,
        ):
            args = self.args + ["--judges", "mock:a", "mock:b"]
            self.assertEqual(main(args), 2)
            self.assertEqual(main(args + ["--max-judge-attempts", "47"]), 2)
            provider.assert_not_called()
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main(self.args)
        self.assertFalse(list(self.root.glob("*/study.json")))

    def test_invalid_later_game_fails_before_any_request(self):
        source = self.run / "game-0002.json"
        report = json.loads(source.read_bytes())
        del report["seats"][0]["initial"]
        source.write_text(json.dumps(report))
        with (
            redirect_stderr(StringIO()),
            patch("werewolf_arena.evaluation.audit.client_for") as client,
        ):
            self.assertEqual(
                main(self.args + ["--judges", "mock:a", "mock:b", "--max-judge-attempts", "48"]), 2
            )
            client.assert_not_called()

    def test_pending_omits_only_affected_judge(self):
        class Pending(SyntheticJudge):
            def request(self, *args):
                self.calls.append({"status": "invalid", "ms": 3})
                raise Incomplete("private failure")

        clients = [Pending(False)] + [SyntheticJudge(False) for _ in range(15)]
        out = StringIO()
        with (
            redirect_stdout(out),
            patch("werewolf_arena.evaluation.audit.client_for", side_effect=clients) as provider,
        ):
            self.assertEqual(
                main(self.args + ["--judges", "mock:a", "mock:b", "--max-judge-attempts", "48"]), 3
            )
            self.assertEqual(provider.call_count, 16)
        data = self.result()
        self.assertNotIn("private failure", out.getvalue())
        self.assertEqual(data["pending_passes"], 1)
        self.assertEqual(data["usage"]["failed"], 1)
        self.assertEqual(data["summary"]["A"]["logic"]["games"], 1)
        self.assertEqual(data["summary"]["B"]["logic"]["games"], 2)

    def test_noisy_repeats(self):
        def run(x):
            return {"status": "complete", "seats": [{"seat": 1, "scores": {"logic": x}}]}

        repeats = [
            {"runs": {"A1": run(10), "A2": run(20)}},
            {"runs": {"A1": run(30), "A2": run(40)}},
        ]
        row = matched(repeats, "A", [1])["logic"]
        self.assertEqual(row["same"], 20)
        self.assertEqual(row["cross"], 15)

    def test_seed_weights_and_standard_error(self):
        def game(seed, gap):
            row = {"matched": 1, "missing": 0, "same": 0, "cross": gap}
            return {"seed": seed, "metrics": {"A": {"logic": row}}}

        row = summarize([game(42, 2), game(42, 4), game(43, 7)], "A", "logic")
        self.assertEqual(row["deals"], 2)
        self.assertEqual(row["gap"], 5)
        self.assertEqual(row["gap_se"], 2)
