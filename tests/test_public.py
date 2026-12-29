import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from werewolf_arena.cli import main
from werewolf_arena.evaluation.report import save


class PublicSummaryTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.path = self.folder / "game-0001.json"
        self.game = {
            "schema": 1,
            "status": "complete",
            "winner": "wolves",
            "events": [{"speech": "SECRET speech", "summary": "SECRET notes"}],
            "strategies": {"SECRET strategy": "SECRET prompt"},
            "judge": {"authorization": "SECRET token"},
            "seats": [
                {"side": side, "won": side == "wolves", "model": "SECRET model", "id": "SECRET id"}
                for side in ["wolves"] * 2 + ["good"] * 4
            ],
        }

    def export(self, expected=0):
        output, errors = StringIO(), StringIO()
        with (
            redirect_stdout(output),
            redirect_stderr(errors),
            patch("werewolf_arena.cli.load") as load,
        ):
            code = main(["--public-summary", str(self.folder)])
        load.assert_not_called()
        self.assertEqual(code, expected, errors.getvalue())
        self.assertNotIn("SECRET", output.getvalue() + errors.getvalue())
        if expected:
            self.assertEqual(output.getvalue(), "")
            return
        return json.loads(output.getvalue())

    def test_offline_run_round_trip(self):
        with redirect_stdout(StringIO()):
            code = main(
                ["--offline", "--seed", "42", "--games", "2", "--quiet", "--out", str(self.folder)]
            )
        self.assertEqual(code, 0)
        (self.folder,) = self.folder.iterdir()
        before = {path: path.read_bytes() for path in self.folder.iterdir()}
        result = self.export()
        self.assertEqual(result["completed_games"], 2)
        self.assertEqual(result["by_final_side"]["wolves"]["wins"], 4)
        self.assertEqual(result["by_final_side"]["good"]["seats"], 8)
        self.assertEqual(result["by_final_side"]["good"]["wins"], 0)
        self.assertEqual(before, {path: path.read_bytes() for path in self.folder.iterdir()})

    def test_allowlist_and_denominators(self):
        self.game["seats"][0]["model"] = "human"
        save(self.path, self.game)
        save(self.folder / "game-0002.json", dict(self.game, status="incomplete"))
        self.assertEqual(
            self.export(),
            {
                "schema": "public-summary-v1",
                "completed_games": 1,
                "incomplete_games": 1,
                "draws": 0,
                "by_final_side": {
                    "wolves": {"games_won": 1, "seats": 1, "wins": 1, "win_rate": 1.0},
                    "good": {"games_won": 0, "seats": 4, "wins": 0, "win_rate": 0.0},
                },
            },
        )

    def test_draw_and_incomplete_only(self):
        save(self.path, dict(self.game, status="incomplete"))
        self.assertEqual(self.export()["by_final_side"], {})
        for seat in self.game["seats"]:
            seat["won"] = False
        save(self.path, dict(self.game, winner="draw"))
        result = self.export()
        self.assertEqual(result["draws"], 1)
        self.assertEqual(result["by_final_side"]["wolves"]["seats"], 2)
        self.assertEqual(result["by_final_side"]["wolves"]["wins"], 0)

    def test_reject_unknown_labels_without_partial_output(self):
        self.export(2)
        save(self.path, self.game)
        self.game["seats"][0]["side"] = "SECRET injected label"
        save(self.folder / "game-0002.json", self.game)
        self.export(2)
