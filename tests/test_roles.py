import unittest
from random import Random

from test_engine import game

from werewolf_arena.engine.game import Game
from werewolf_arena.players.human import DemoPlayer
from werewolf_arena.roles.registry import ROLES


class RolesTest(unittest.TestCase):
    def test_reflection(self):
        g = game(
            {(1, "witch", 3): 1, (1, "seer", 4): 1},
            ["knight", "wolf", "witch", "seer", "hunter", "villager"],
        )
        g.night()
        self.assertEqual(g.dead_now, [3])
        self.assertTrue(g[1].used)

    def test_magic_guard(self):
        g = game(
            {(1, "magic", 2): "5,6", (1, "attack", 1): 5, (1, "guard", 3): 5, (1, "seer", 4): 5},
            ["wolf", "magic", "guard", "seer", "hunter", "shadow"],
        )
        g.night()
        self.assertEqual(g.guarded, {6})
        self.assertEqual(g.victim, 6)
        self.assertFalse(g.dead_now)
        self.assertTrue(any(e.get("inspected") == 5 and e["result"] == "good" for e in g.events))

    def test_ghost(self):
        g = game(
            {(1, "exile", 3): 1, (2, "attack", 1): 2},
            ["blood", "villager", "witch", "seer", "hunter", "villager"],
        )
        g.night()
        g.discussion()
        self.assertIsNone(g.result)
        g.night()
        self.assertTrue(g[2].died)
        self.assertEqual(g.result, "good")

    def test_poison_and_charm(self):
        g = game(
            {(1, "witch", 3): 5, (1, "beauty", 1): 6, (1, "exile", 2): 1},
            ["beauty", "wolf", "witch", "seer", "hunter", "hunter"],
        )
        g.night()
        g.discussion()
        self.assertTrue(g[5].died and g[6].died)
        self.assertFalse(any(e.get("phase") == "shot" for e in g.events))

    def test_bomb(self):
        g = game(
            {(1, "exile", i): 2 for i in range(1, 7)},
            ["wolf", "bomb", "hunter", "seer", "villager", "villager"],
        )
        self.assertEqual(g.play(1), "bomb")

    def test_shadow_stone(self):
        g = game(
            {(1, "exile", 5): 1, (2, "exile", 5): 2, (1, "stone", 3): 1},
            ["wolf", "shadow", "stone", "villager", "seer", "villager"],
        )
        for seat in (1, 2):
            self.assertEqual(g.pack(), [seat])
            g.night()
            g.discussion()
        self.assertEqual(g.pack(), [3])
        self.assertTrue(any(e.get("result") == "wolf" and e["readers"] == [3] for e in g.events))

    def test_white_lovers(self):
        g = game(
            {(1, "cupid", 3): "4,5", (1, "explode_with", 1): 4},
            ["white", "wolf", "cupid", "villager", "villager", "seer"],
        )
        g.night()
        g.discussion()
        self.assertEqual(g.dead_now, [1, 4, 5])

    def test_fool_and_duel(self):
        g = game(
            {(1, "exile", 5): 2, (1, "flip", 2): "flip", (2, "duel", 3): 1},
            ["wolf", "fool", "duel", "villager", "villager", "seer"],
        )
        self.assertEqual(g.play(2), "good")
        self.assertTrue(g[2].flipped)

    def test_wild_thief(self):
        g = game(
            {(1, "wild", 3): 4, (1, "exile", 2): 4},
            ["wolf", "thief", "wild", "villager", "villager", "seer"],
        )
        g.night()
        self.assertEqual(g.pack(), [1, 2])
        g.discussion()
        self.assertEqual(g.pack(), [1, 2, 3])

    def test_oracle_dream_slayer(self):
        g = game(
            {
                (1, "oracle", 2): 4,
                (1, "dream", 3): 5,
                (1, "attack", 1): 5,
                (2, "dream", 3): 5,
                (2, "slayer", 4): 1,
            },
            ["wolf", "oracle", "dream", "slayer", "villager", "villager"],
        )
        g.night()
        self.assertEqual(g.limit, {3, 4, 5})
        self.assertFalse(g.dead_now)
        g.discussion()
        g.night()
        self.assertEqual(g.dead_now, [1, 5])

    def test_bear_elder_raven_grave(self):
        g = game(
            {(1, "elder", 3): 6, (1, "raven", 4): 2},
            ["wolf", "bear", "elder", "raven", "grave", "villager"],
        )
        g.night()
        g.discussion()
        self.assertEqual(g.exile, 2)
        self.assertTrue(any(e.get("growl") for e in g.events))
        self.assertFalse(any(e["kind"] == "speak" and e["seat"] == 6 for e in g.events))
        g.night()
        self.assertTrue(any(e.get("yesterday") == "good" for e in g.events))

    def test_rogue_and_king(self):
        g = game(
            {(1, "witch", 3): 2, (1, "exile", 4): 1, (1, "shot", 1): 5},
            ["king", "rogue", "witch", "villager", "hunter", "wolf"],
        )
        g.night()
        self.assertFalse(g[2].died)
        g.discussion()
        self.assertEqual(g[2].causes, ["delayed"])
        self.assertEqual(g[5].causes, ["shot"])

    def test_all_roles(self):
        rng = Random(12)
        for n in range(6, 19):
            for i in range(3):
                deck = ["wolf", "seer", "villager", *rng.sample(ROLES, n - 3)]
                g = Game(deck, [DemoPlayer() for _ in deck], seed=n + i)
                self.assertIn(g.play(), ["draw", "wolves", "good", "lovers", "bomb"])
