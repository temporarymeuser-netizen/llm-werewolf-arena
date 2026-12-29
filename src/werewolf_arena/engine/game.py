"""Synchronous phase machine. Decisions are validated before committing events."""

from random import Random

from ..players.base import Decision
from ..roles.registry import options
from .day import Day
from .night import Night
from .state import Seat
from .victory import Victory
from .visibility import view


class Incomplete(Exception):
    """An interrupted game must not be scored as a loss."""


class Game(Night, Day, Victory):
    def __init__(self, deck, players, *, rules=None, observer=None, seed=0, shuffle=True):
        self.rules = options(deck, rules or {})
        if len(deck) != len(players):
            raise ValueError("One player per seat required")
        self.deck = list(deck)
        if shuffle:
            Random(seed).shuffle(self.deck)
        self.seats = {i: Seat(r) for i, r in enumerate(self.deck, 1)}
        self.players = dict(enumerate(players, 1))
        self.events = []
        self.observer = observer
        self.day = self.exile = self.sheriff = self.ghost = 0
        self.dark = self.locked = self.conceal = self.bomb_win = False
        self.links = []
        self.result = None

    def __getitem__(self, i):
        return self.seats[i]

    @property
    def live(self):
        return [i for i, p in self.seats.items() if not p.died]

    @property
    def available(self):
        return list(self.seats) if self.conceal else self.live

    def emit(self, kind, readers="public", **data):
        event = dict(id=len(self.events) + 1, day=self.day, kind=kind, readers=readers, **data)
        self.events.append(event)
        if self.observer:
            self.observer(event)

    def note(self, i, **data):
        self.emit("info", [i], **data)

    def ask(self, i, phase, choices, method="night_action"):
        legal = tuple(choices)
        snapshot = view(self, i, phase, list(legal))
        d = getattr(self.players[i], method)(snapshot)
        if not isinstance(d, Decision) or d.action not in legal:
            raise Incomplete(f"Invalid decision at seat {i} in {phase}")
        self.emit("decision", [i], seat=i, phase=phase, action=d.action, summary=d.summary)
        return d

    def target(self, i, phase, targets, optional=True, method="night_action"):
        choices = list(map(str, targets)) + (["pass"] if optional else [])
        a = self.ask(i, phase, choices, method).action
        return 0 if a == "pass" else int(a)

    def play(self, max_days=30):
        for i, p in self.seats.items():
            self.note(i, identity=p.role)
        while not self.result and self.day < max_days:
            self.night()
            if not self.result:
                self.discussion()
        if not self.result:
            raise Incomplete("Day limit reached")
        self.emit("end", winner=self.result)
        return self.result

    def begin_deaths(self):
        self.dead_now = []
        self.bomb_win = self.blast = False

    def kill(self, i, cause):
        p = self[i]
        if p.died:
            if i in self.dead_now and cause not in p.causes:
                p.causes.append(cause)
            return
        if p.role == "rogue" and cause in ("poison", "shot"):
            p.delayed = True
            self.note(i, delayed_death=True)
            return
        p.died = self.day
        p.causes.append(cause)
        self.dead_now.append(i)
        if cause == "exile" and p.role == "blood" and not self.pack():
            self.ghost = i
        for a, b, _ in self.links:
            if i in (a, b):
                partner = b if i == a else a
                if not self[partner].died:
                    self.kill(partner, "lover")
        if p.role == "beauty" and cause in ("exile", "shot") and p.previous:
            self.kill(p.previous, "charm")
        if self.dark and p.role == "dream" and p.previous:
            self.kill(p.previous, "nightmare")

    def after(self, night=False, early=False):
        allowed = {"attack", "exile"}
        if self.rules["returnFire"]:
            allowed.add("shot")
        # Shots can append more victims to the queue.
        for i in self.dead_now:
            p = self[i]
            if (
                not early
                and self.live
                and p.role in ("hunter", "king")
                and set(p.causes) <= allowed
            ):
                x = self.target(i, "shot", self.live)
                if x:
                    start = len(self.dead_now)
                    self.kill(x, "shot")
                    self.emit("shot", seat=i, deaths=self.dead_now[start:])
        if self.blast and self.rules["chain"] and not self.live:
            self.bomb_win = True
        self.result = "wolves" if early else self.winner()
        if not self.result:
            for i in self.live:
                p = self[i]
                if p.role == "wild" and p.previous:
                    model = self[p.previous]
                    if model.died and (not self.rules["model"] or "exile" in model.causes):
                        p.role = "wolf"
                        self.note(i, new_role="wolf")
            self.result = self.winner()
        if self.result:
            return
        if self.sheriff in self.dead_now:
            self.badge()
        for i in self.dead_now:
            last = self.rules["last"]
            if last == 2 or (
                last != 3 and ("exile" in self[i].causes or (not last and night and self.day == 1))
            ):
                self.speech(i, "last")
