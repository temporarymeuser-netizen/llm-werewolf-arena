from collections import Counter

from ..roles.abilities import resolve
from ..roles.registry import GODS, WOLVES
from .state import leaders, neighbors

ORDER = [
    "thief",
    "cupid",
    "wild",
    "magic",
    "oracle",
    "guard",
    "wolves",
    "beauty",
    "stone",
    "witch",
    "seer",
    "grave",
    "elder",
    "dream",
    "slayer",
    "raven",
]


class Night:
    def mapped(self, n):
        for a, b in self.swaps:
            if n in (a, b):
                n = b if n == a else a
        return n

    def attack(self):
        pack = self.pack()
        targets = [n for n in self.live if self[n].role != "beauty" and n in self.limit]
        for runoff in (False, True):
            if len(pack) > 1:
                for i in pack:
                    msg = self.ask(i, "pack_chat", ["speak"], "speak")
                    self.emit("pack_chat", pack, seat=i, speech=msg.speech)
            votes = Counter()
            for i in pack:
                x = self.target(i, "attack_runoff" if runoff else "attack", targets)
                if x:
                    votes[x] += 1
            targets = leaders(votes)
            if len(targets) <= 1:
                self.victim = self.mapped(targets[0]) if targets else 0
                break

    def night(self):
        self.day += 1
        self.dark = True
        self.emit("night")
        self.muted, self.saved, self.guarded, self.dreamed = set(), set(), set(), set()
        self.poison, self.hunts, self.reflected, self.fate = [], [], [], []
        self.crows, self.swaps = [], []
        self.limit = set(self.live)
        self.victim = 0
        for role in ORDER:
            if (
                (self.day > 1 and role in ("thief", "cupid", "wild"))
                or (self.day == 1 and role in ("grave", "slayer"))
                or (self.locked and role in GODS)
            ):
                continue
            if role == "wolves":
                self.attack()
            else:
                for i in self.live:
                    if self[i].role == role:
                        resolve(self, i)
        self.settle()

    def settle(self):
        self.begin_deaths()
        self.ghost = 0
        n = self.victim
        blocked, saved = n in self.guarded, n in self.saved

        def vulnerable(x):
            return x and self[x].role != "knight" and x not in self.dreamed

        if vulnerable(n) and (
            not (blocked or saved) or (blocked and saved and not self.rules["both"])
        ):
            self.kill(n, "attack")
        early = self.rules["order"] and n in self.dead_now and self.winner() == "wolves"
        if not early:
            for cause, targets in [
                ("poison", self.poison),
                ("hunt", self.hunts),
                ("reflect", self.reflected),
            ]:
                for x in targets:
                    if vulnerable(x) and not (cause == "poison" and self[x].role == "slayer"):
                        self.kill(x, cause)
            for x in self.fate:
                self.kill(x, "nightmare")
        self.dark = self.locked = False
        growl = any(
            self[i].role == "bear"
            and any(
                self[x].role in WOLVES and self[x].role != "shadow" for x in neighbors(self.live, i)
            )
            for i in self.live
        )
        if self.day == 1 and self.rules["sheriff"]:
            self.conceal = True
            self.election()
            self.conceal = False
        self.emit("dawn", deaths=list(self.dead_now), growl=growl)
        self.after(night=True, early=early)
