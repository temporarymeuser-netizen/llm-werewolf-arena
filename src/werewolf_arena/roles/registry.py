"""Role groups and public rules. No seat assignments belong here."""

WOLVES = ["wolf", "king", "white", "beauty", "knight", "shadow", "stone", "blood"]
GODS = [
    "seer",
    "witch",
    "hunter",
    "guard",
    "fool",
    "duel",
    "dream",
    "magic",
    "bear",
    "elder",
    "slayer",
    "raven",
    "grave",
    "oracle",
]
CIVILIANS = ["villager", "rogue"]
RULES = {
    "wolf": "Choose a pack attack. You can reveal and die to end discussion.",
    "king": "Pack wolf. Shoot after exile or attack, not poison.",
    "white": "Pack wolf. Reveal and die to take another seat with you.",
    "beauty": "Pack wolf. Charm a seat to die with you upon exile or shooting.",
    "knight": "Pack wolf. Immune to direct night harm. Reflect poison or inspection once.",
    "shadow": "See the pack but appear good. Inherit attacks after regular wolves.",
    "stone": "Know exact roles via inspection. Inherit attacks after shadow.",
    "blood": "Pack wolf. Exploding blocks good powers tonight. Final exile grants one attack.",
    "seer": "Inspect one other seat per night. Shadow appears good.",
    "witch": "One heal and one poison per game, at most one per night. Numeric target poisons.",
    "hunter": "May shoot after attack or exile, not poison.",
    "guard": "Protect against attacks. Rules may forbid repeating a target.",
    "fool": "Reveal to survive your first exile and lose your vote.",
    "duel": "Duel once. Kill a wolf and end discussion, otherwise die.",
    "dream": "Protect another. They die if chosen twice in succession or if you die at night.",
    "magic": "Swap two seats for night actions. Each seat may be swapped once.",
    "bear": "Growl at dawn near a detectable wolf.",
    "elder": "Silence another for the day. No consecutive repeats.",
    "slayer": "Hunt from night two. Hit a wolf or die. Immune to poison.",
    "raven": "Give a seat one extra initial exile vote against them.",
    "grave": "Learn the last exiled faction from night two.",
    "oracle": "Once, limit the pack to a seat and its living neighbors.",
    "villager": "Find and exile wolves.",
    "rogue": "Ignore charm. Poison and shooting kill after discussion.",
    "cupid": "Link two lovers on night one. Mixed lovers have their own victory condition.",
    "wild": "Pick a model. May become a wolf when the model dies.",
    "thief": "Select a replacement role on night one.",
    "bomb": "On exile kill your voters. Aim for a solo win by eliminating everyone.",
}
ROLES = list(RULES)


def faction(role):
    return "wolves" if role in WOLVES else "bomb" if role == "bomb" else "good"


def preset(n):
    if not 6 <= n <= 18:
        raise ValueError("Use 6 to 18 seats")
    w = (n + 1) // 3
    g = min(6, w)
    return ["wolf"] * w + GODS[:g] + ["villager"] * (n - w - g)


def options(deck, overrides):
    n = len(deck)
    preset(n)
    rules = {
        "win": int(n >= 9),
        "order": 0,
        "sheriff": int(n >= 12),
        "weight": 1,
        "speech": 0,
        "tie": 0,
        "last": 0,
        "self": int(n >= 12),
        "both": 0,
        "repeat": 0,
        "returnFire": 0,
        "lovers": 0,
        "model": 0,
        "steal": 0,
        "chain": 0,
        "extra": ["wolf", "villager"],
    }
    for k, v in overrides.items():
        if k not in rules or (
            k != "extra"
            and (
                type(v) is not int
                or not 0 <= v <= {"weight": 2, "speech": 2, "last": 3, "self": 2}.get(k, 1)
            )
        ):
            raise ValueError(f"Invalid rule: {k}")
        rules[k] = v
    extra = rules["extra"]
    if (
        not isinstance(extra, list)
        or len(extra) != 2
        or "thief" in extra
        or any(r not in ROLES for r in deck + extra)
    ):
        raise ValueError("Invalid deck or thief cards")
    for card in cards(rules):
        roles = {card if r == "thief" else r for r in deck}
        if not roles.intersection(WOLVES) or not any(faction(r) == "good" for r in roles):
            raise ValueError("Deck needs both factions")
        if rules["win"] and not (roles.intersection(GODS) and roles.intersection(CIVILIANS)):
            raise ValueError("Edge victory needs a power role and a civilian")
    return rules


def cards(rules):
    extra = rules["extra"]
    wolves = [r for r in extra if r in WOLVES]
    return extra if rules["steal"] or not wolves else wolves
