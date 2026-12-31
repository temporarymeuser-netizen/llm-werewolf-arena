"""Check that the public, synthetic sample is reproducible and narrowly scoped."""

import json
import unittest
from pathlib import Path

from build_demo import sample


class SampleTest(unittest.TestCase):
    def test_demo(self):
        source = Path(__file__).resolve().parents[1] / "site" / "games.json"
        games = json.loads(source.read_bytes())
        self.assertEqual(sample(), games)
        self.assertEqual([g["seed"] for g in games], [42, 42, 43, 43, 44, 44])
        for game in games:
            self.assertEqual(set(game), {"seed", "leg", "winner", "seats", "steps"})
            self.assertEqual(game["winner"], "wolves")
            self.assertEqual(len(game["seats"]), 6)
            for seat in game["seats"]:
                self.assertEqual(
                    set(seat), {"role", "strategy", "won", "survival", "votes", "hits"}
                )
                self.assertIn(seat["role"], ("wolf", "villager", "seer", "witch"))
                self.assertIn(seat["strategy"], ("first", "last"))
            self.assertEqual(game["steps"][-1]["kind"], "end")
            for step in game["steps"]:
                self.assertIn(step["kind"], ("night", "dawn", "votes", "exiled", "no_exile", "end"))
                self.assertLessEqual(set(step), {"day", "kind", "votes", "deaths", "runoff"})
                for voter, target in step.get("votes", {}).items():
                    self.assertIn(voter, "123456")
                    self.assertIn(target, range(1, 7))
