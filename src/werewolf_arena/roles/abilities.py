"""Night abilities. Handlers receive trusted engine state, players only see a filtered view."""

from itertools import permutations

from ..engine.state import neighbors
from .registry import WOLVES, cards, faction


def grave(game, i):
    game.note(i, yesterday=faction(game[game.exile].role) if game.exile else None)


def thief(game, i):
    p = game[i]
    p.role = game.ask(i, "thief", cards(game.rules)).action
    game.note(i, new_role=p.role)


HANDLERS = {"grave": grave, "thief": thief}


def resolve(game, i):
    p = game[i]
    role = p.role
    if role in HANDLERS:
        HANDLERS[role](game, i)
        return
    others = [n for n in game.live if n != i]
    if role in ("magic", "cupid"):
        pool = [n for n in game.live if n not in p.exchanged]
        choices = [f"{a},{b}" for a, b in permutations(pool, 2)]
        if role == "magic":
            choices.append("pass")
        choice = game.ask(i, role, choices).action
        if choice == "pass":
            return
        a, b = map(int, choice.split(","))
        if role == "magic":
            game.swaps.append((a, b))
            p.exchanged.update((a, b))
        else:
            game.links.append((a, b, i))
            game.note(a, lover=b)
            game.note(b, lover=a)
        return
    if role == "oracle" and p.used:
        return
    targets = game.live if role in ("oracle", "guard") else others
    if role == "elder" or (role == "guard" and not game.rules["repeat"]):
        targets = [n for n in targets if n != p.previous]
    if role == "witch":
        heal = (
            not p.healed
            and game.victim
            and (
                game.victim != i
                or game.rules["self"] == 2
                or (not game.rules["self"] and game.day == 1)
            )
        )
        game.note(i, victim=None if p.healed else game.victim, poison_available=not p.poisoned)
        choices = ([] if p.poisoned else list(map(str, others))) + ["pass"]
        action = game.ask(i, role, choices + (["heal"] if heal else [])).action
        if action == "heal":
            game.saved.add(game.victim)
            p.healed = True
            return
        raw = 0 if action == "pass" else int(action)
    else:
        raw = game.target(i, role, targets, optional=role != "wild")
    x = game.mapped(raw)
    if role == "dream" and x and p.previous == x:
        game.fate.append(x)
    if role in ("guard", "dream", "elder", "wild"):
        p.previous = x
    if not x:
        return
    t = game[x]
    if role == "oracle":
        game.limit = neighbors(game.live, x) | {x}
        p.used = True
    elif role == "beauty":
        p.previous = x if t.role != "rogue" else 0
    elif role == "witch":
        p.poisoned = True
        game.poison.append(x)
    elif role in ("seer", "stone"):
        result = "wolf" if t.role in WOLVES and t.role != "shadow" else "good"
        game.note(i, inspected=raw, result=t.role if role == "stone" else result)
    elif role == "guard":
        game.guarded.add(x)
    elif role == "elder":
        game.muted.add(x)
    elif role == "dream":
        game.dreamed.add(x)
    elif role == "slayer":
        game.hunts.append(x if t.role in WOLVES else i)
    elif role == "raven":
        game.crows.append(x)
    if role in ("witch", "seer") and t.role == "knight" and not t.used:
        t.used = True
        game.reflected.append(i)
