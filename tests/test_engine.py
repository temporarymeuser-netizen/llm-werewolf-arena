import unittest

from werewolf_arena.engine.game import Game
from werewolf_arena.engine.visibility import view
from werewolf_arena.players.base import Decision, TurnPlayer
from werewolf_arena.roles.registry import ROLES, preset


class Script(TurnPlayer):
    def __init__(self, seat, script):
        self.seat, self.script = seat, script
        self.views = []

    def decide(self, v):
        self.views.append(v)
        action = self.script.get((v["day"], v["phase"], self.seat))
        if action is None:
            action = "pass" if "pass" in v["actions"] else v["actions"][0]
        return Decision(
            str(action),
            f"secret{self.seat}",
            "private plan" if v["phase"] == "pack_chat" else "hello",
        )


def game(script, deck=None, **rules):
    deck = deck or ["wolf", "wolf", "witch", "seer", "villager", "villager"]
    return Game(
        deck, [Script(i, script) for i in range(1, len(deck) + 1)], rules=rules, shuffle=False
    )


class EngineTest(unittest.TestCase):
    def test_nested_history_and_legal_actions_are_isolated(self):
        g = game({})
        g.events.append({"kind": "ballot", "readers": "public", "votes": {"1": [3, 4]}})
        actions = ["3", "4", "pass"]
        first = view(g, 5, "exile", actions)
        other = view(g, 6, "exile", actions)
        first["history"][0]["votes"]["1"].clear()
        first["actions"].append("illegal")
        self.assertEqual(g.events[0]["votes"], {"1": [3, 4]})
        self.assertEqual(actions, ["3", "4", "pass"])
        for snapshot in (other, view(g, 5, "exile", actions)):
            self.assertEqual(snapshot["history"][0]["votes"], {"1": [3, 4]})
            self.assertEqual(snapshot["actions"], actions)

    def test_two_nights(self):
        g = game(
            {
                (1, "attack", 1): 6,
                (1, "attack", 2): 6,
                (1, "witch", 3): "heal",
                (1, "seer", 4): 1,
                (1, "exile", 1): 1,
                (2, "attack", 2): 4,
                (2, "witch", 3): 2,
            }
        )
        self.assertEqual(g.play(2), "good")
        self.assertEqual(g.live, [3, 5, 6])
        self.assertEqual([e["seat"] for e in g.events if e["kind"] == "last"], [1])
        self.assertEqual([e["victim"] for e in g.events if "victim" in e], [6, None])
        self.assertIn("private plan", str(g.players[2].views))
        for i in [3, 4, 5, 6]:
            views = str(g.players[i].views)
            for secret in ["private plan", "secret1", "secret2", "vote_truth"]:
                self.assertNotIn(secret, views)
            self.assertEqual("inspected" in views, i == 4)
            self.assertEqual("victim" in views, i == 3)

    def test_runoff(self):
        g = game({(1, "exile", 1): 3, (1, "exile", 2): 4, (1, "exile_runoff", 5): 3})
        g.night()
        g.discussion()
        self.assertEqual(g.exile, 3)
        self.assertEqual(
            set([e for e in g.events if e["kind"] == "votes"][-1]["votes"]), {1, 2, 5, 6}
        )

    def test_sheriff(self):
        g = game({(1, "attack", 1): 6, (1, "signup", 6): "run", (1, "badge", 6): 3}, sheriff=1)
        g.night()
        self.assertEqual(g.sheriff, 3)
        self.assertEqual(len(g.players[1].views[-1]["alive"]), 6)
        kinds = [e["kind"] for e in g.events]
        self.assertLess(kinds.index("elected"), kinds.index("dawn"))

    def test_catalog(self):
        self.assertEqual(len(ROLES), 28)
        for n in range(6, 19):
            g = game({}, preset(n))
            self.assertEqual(len(g.live), n)
            g.night()
            g.discussion()
