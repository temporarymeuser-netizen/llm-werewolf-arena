from copy import deepcopy

from ..roles.registry import RULES, faction


def visible(event, seat):
    readers = event["readers"]
    return readers == "public" or seat in readers


def view(game, seat, phase, actions):
    p = game[seat]
    pack = game.pack() if not game.conceal else []
    history = [
        {k: v for k, v in e.items() if k not in ("id", "readers")}
        for e in game.events
        if visible(e, seat)
    ]
    return deepcopy(
        {
            "seat": seat,
            "role": p.role,
            "ability": RULES[p.role],
            "side": faction(p.role) if game.conceal else game.side(seat),
            "pack": pack if seat in pack or p.role == "shadow" else [],
            "day": game.day,
            "phase": phase,
            "actions": actions,
            "sheriff": game.sheriff,
            "alive": game.available,
            "history": history,
            "deck": sorted(game.deck),
            "rules": {k: v for k, v in game.rules.items() if k != "extra"},
        }
    )
