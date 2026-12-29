from collections import Counter

from ..roles.registry import WOLVES
from .state import leaders


class Day:
    def badge(self):
        self.sheriff = self.target(self.sheriff, "badge", self.live)
        self.emit("badge", sheriff=self.sheriff)

    def election(self):
        candidates = [
            i
            for i in self.available
            if self.ask(i, "signup", ["run", "pass"], "vote").action == "run"
        ]
        if len(candidates) > 1:
            self.sheriff, _ = self.ballot(candidates, True)
        else:
            self.sheriff = next(iter(candidates), 0)
        self.emit("elected", sheriff=self.sheriff)

    def ballot(self, candidates, election=False):
        for runoff in (False, True):
            excluded = candidates if runoff or election else []
            phase = ("elect" if election else "exile") + ("_runoff" if runoff else "")
            self.emit("candidates", phase=phase, candidates=candidates)
            for i in excluded:
                if i not in self.muted:
                    self.speech(i, "defense" if runoff else "campaign")
            scores, votes = Counter(), {}
            for i in self.available:
                if self[i].flipped or i in excluded:
                    continue
                x = self.target(i, phase, candidates, method="vote")
                votes[i] = x
                if x:
                    scores[x] += 1 + (
                        self.rules["weight"] / 2 if not election and i == self.sheriff else 0
                    )
                    if not election:
                        self.emit(
                            "vote_truth",
                            [],
                            seat=i,
                            side=self.side(i),
                            target=x,
                            wolf=self[x].role in WOLVES,
                        )
            marks = [] if election or runoff else [x for x in self.crows if x in candidates]
            scores.update(marks)
            self.emit("votes", phase=phase, votes=votes, marks=marks, scores=dict(scores))
            top = leaders(scores)
            if len(top) <= 1 or runoff or self.rules["tie"]:
                return (top[0] if len(top) == 1 else 0), votes
            candidates = top

    def banish(self):
        n, votes = self.ballot(self.live)
        self.exile = n
        if not n:
            self.emit("no_exile")
            return
        p = self[n]
        if (
            p.role == "fool"
            and not p.flipped
            and self.ask(n, "flip", ["flip", "pass"]).action == "flip"
        ):
            self.exile = 0
            p.flipped = True
            self.emit("flip", seat=n)
            if self.sheriff == n:
                self.badge()
            return
        self.begin_deaths()
        self.kill(n, "exile")
        if p.role == "bomb":
            self.blast = True
            voters = [i for i, x in votes.items() if x == n]
            self.bomb_win = (set(self.live + self.dead_now) - {n}) <= set(voters)
            for i in voters:
                self.kill(i, "blast")
        self.emit("exiled", seat=n, deaths=list(self.dead_now))
        self.after()

    def speech(self, i, phase):
        d = self.ask(i, phase, ["speak"], "speak")
        self.emit(phase, seat=i, speech=d.speech)

    def skill(self, i):
        p = self[i]
        if p.role not in ("duel", "wolf", "blood", "white") or p.used:
            return False
        duel = p.role == "duel"
        if duel or p.role == "white":
            x = self.target(i, "duel" if duel else "explode_with", [n for n in self.live if n != i])
            if not x:
                return False
        elif self.ask(i, "explode", ["pass", "explode"]).action == "pass":
            return False
        p.used = True
        hit = duel and self[x].role in WOLVES
        if p.role == "blood":
            self.locked = True
        self.begin_deaths()
        self.kill(x if hit else i, "duel" if duel else "explode")
        if p.role == "white":
            self.kill(x, "explode")
        self.emit("duel" if duel else "explode", seat=i, deaths=list(self.dead_now))
        self.after()
        return not duel or hit or bool(self.result)

    def discussion(self):
        order = [i for i in self.live if i != self.sheriff and i not in self.muted]
        turns = []
        if self.rules["speech"] != 1:
            turns.extend((i, "speak") for i in order)
        if self.rules["speech"]:
            turns.extend((i, "free") for i in self.live if i not in self.muted)
        if self.sheriff and self.sheriff not in self.muted:
            turns.append((self.sheriff, "summary"))
        for i, phase in turns:
            if i in self.live:
                self.speech(i, phase)
            else:
                continue
            # A CLI speech is atomic. Resolve voluntary interruptions between speeches.
            for actor in self.live:
                if actor in self.live and self.skill(actor):
                    return
        delayed = [i for i in self.live if self[i].delayed]
        if delayed:
            self.begin_deaths()
            for i in delayed:
                self.kill(i, "delayed")
            self.emit("delayed", deaths=list(self.dead_now))
            self.after()
        if not self.result:
            self.banish()
