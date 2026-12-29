import json
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from werewolf_arena.cli import main
from werewolf_arena.engine.game import Incomplete
from werewolf_arena.evaluation.audit import SyntheticJudge, audit
from werewolf_arena.evaluation.charts import agreement_chart, faction_chart
from werewolf_arena.evaluation.public import public_summary


class DemoTest(unittest.TestCase):
    def test_no_install(self):
        script = Path(__file__).resolve().parents[1] / "examples" / "demo.py"
        result = subprocess.run(
            [sys.executable, "-I", str(script)],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("3 pairs reproduced", result.stdout)
        self.assertIn("12/12 seats", result.stdout)
        self.assertIn("SYNTHETIC CONTROL", result.stdout)
        self.assertIn("66.7%", result.stdout)


class AuditTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        with redirect_stdout(StringIO()):
            self.assertEqual(main(["--offline", "--seed", "42", "--quiet", "--out", tmp.name]), 0)
        self.source = next(self.root.glob("*/game-0001.json"))
        self.raw = self.source.read_bytes()
        self.game = json.loads(self.raw)
        self.args = ["--audit-judges", str(self.source), "--out", str(self.root)]

    def test_offline_and_missing(self):
        out = StringIO()
        with patch("werewolf_arena.evaluation.audit.client_for") as client, redirect_stdout(out):
            self.assertEqual(main(self.args + ["--offline"]), 0)
            client.assert_not_called()
        self.assertEqual(self.source.read_bytes(), self.raw)
        data = json.loads(next(self.root.glob("*/audit.json")).read_bytes())
        self.assertTrue(data["synthetic"])
        self.assertTrue(data["complete"])
        self.assertIn("SYNTHETIC CONTROL", out.getvalue())
        scores = data["comparisons"]
        for pair in ("A1 vs B1", "A2 vs B2"):
            rows = scores[pair]
            self.assertEqual(rows["logic"]["mean_delta"], 10)
            self.assertEqual(rows["logic"]["exact_agreement"], 0)
            self.assertEqual(rows["cooperation"]["n"], 5)
            self.assertEqual(rows["cooperation"]["missing_right"], 1)
            self.assertIsNone(rows["deception"]["exact_agreement"])
            self.assertEqual(rows["deception"]["missing_both"], 6)
        for pair in ("A1 vs A2", "B1 vs B2"):
            rows = scores[pair]
            self.assertEqual(rows["persuasion"]["mean_delta"], 0)
            self.assertEqual(rows["persuasion"]["mean_absolute_delta"], 1.667)
            self.assertEqual(rows["persuasion"]["exact_agreement"], 0.66667)
            self.assertEqual(rows["logic"]["exact_agreement"], 1)

    def test_four_projection_payloads(self):
        payloads = []

        class Capture(SyntheticJudge):
            def request(self, prompt, data, validate):
                payloads.append(deepcopy(data))
                return super().request(prompt, data, validate)

        with patch(
            "werewolf_arena.evaluation.audit.client_for",
            side_effect=lambda name, cfg: Capture(name == "mock:b"),
        ):
            result = audit(self.game, ["mock:a", "mock:b"], {})
        self.assertEqual(len(payloads), 4)
        for idx, payload in enumerate(payloads):
            self.assertEqual(set(payload), {"events", "roles", "winner", "rules"})
            self.assertEqual(payload["events"], self.game["events"])
            self.assertEqual(payload["winner"], self.game["winner"])
            self.assertEqual(payload["roles"], payloads[0]["roles"][:: -1 if idx % 2 else 1])
        self.assertEqual(self.game, json.loads(self.raw))
        for run in result["runs"].values():
            for row in run["seats"]:
                self.assertEqual(row["evidence"], [self.game["events"][0]["id"]])

    def test_pending_and_bad_options(self):
        class Failed(SyntheticJudge):
            def request(self, *args):
                raise Incomplete("SECRET provider failure")

        clients = [Failed(False)] + [SyntheticJudge(False) for _ in range(3)]
        with (
            patch("werewolf_arena.evaluation.audit.client_for", side_effect=clients),
            redirect_stdout(StringIO()),
        ):
            self.assertEqual(main(self.args + ["--judges", "mock:a", "mock:b"]), 3)
        result = json.loads(next(self.root.glob("*/audit.json")).read_bytes())
        self.assertFalse(result["complete"])
        self.assertNotIn("SECRET", agreement_chart(result))
        self.assertEqual(result["comparisons"]["A1 vs B1"]["logic"]["n"], 0)
        self.assertEqual(result["comparisons"]["A2 vs B2"]["logic"]["n"], 6)
        for opts in ([], ["--judges", "x", "openai:x"], ["--offline", "--judges", "a", "b"]):
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                main(self.args + opts)
        with self.assertRaises(ValueError):
            audit(dict(self.game, status="incomplete"), None, {})

    def test_chart(self):
        self.game["seats"][0]["model"] = "SECRET"
        self.source.write_text(json.dumps(self.game))
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["--chart", str(self.source.parent)]), 0)
        self.assertNotIn("SECRET", output.getvalue())
        self.assertIn("2/2 seats", output.getvalue())
        self.assertIn("0/4 seats", output.getvalue())
        self.assertEqual(
            output.getvalue().strip(), faction_chart(public_summary(self.source.parent))
        )
