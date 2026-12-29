import unittest

from test_engine import game

from werewolf_arena.evaluation.metrics import leaderboard
from werewolf_arena.evaluation.report import report_for


class MetricsTest(unittest.TestCase):
    def test_same_model_both_sides(self):
        g = game({(1, "exile", 4): 1, (2, "exile", 4): 2})
        g.play(2)
        report = report_for(g, 1, ["same"] * 6, ["a", "b"] * 3)
        board = leaderboard([report, {"status": "incomplete", "judge": {}}])
        self.assertEqual(board["completed"], 1)
        row = board["rows"][0]
        self.assertEqual((row["wins"], row["seats"]), (4, 6))
        self.assertEqual(row["vote_accuracy"], 1)
        self.assertEqual(row["judged"], 0)
        self.assertIsNone(row["deception_success"])
        self.assertEqual(
            {r["value"] for r in board["rows"] if r["group"] == "strategy"}, {"a", "b"}
        )
        self.assertEqual(
            {r["value"]: r["win_rate"] for r in board["rows"] if r["group"] == "side"},
            {"good": 1, "wolves": 0},
        )
