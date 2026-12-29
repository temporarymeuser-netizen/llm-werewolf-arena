from dataclasses import dataclass, field


@dataclass
class Seat:
    role: str
    died: int = 0
    causes: list[str] = field(default_factory=list)
    used: bool = False
    healed: bool = False
    poisoned: bool = False
    flipped: bool = False
    delayed: bool = False
    previous: int = 0
    exchanged: set[int] = field(default_factory=set)


def neighbors(live, n):
    i = live.index(n)
    return {live[i - 1], live[(i + 1) % len(live)]} - {n}


def leaders(scores):
    return sorted(x for x in scores if scores[x] == max(scores.values()))
