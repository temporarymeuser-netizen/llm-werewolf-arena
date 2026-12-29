import unicodedata

from ..prompts.default import PLAYER
from .base import Decision, TurnPlayer


def parse_decision(obj, actions):
    if not isinstance(obj, dict) or set(obj) != {"action", "speech", "summary"}:
        raise ValueError("Expected one decision")
    for key, limit in (("action", 50), ("summary", 300), ("speech", 600)):
        value = obj[key]
        if (
            not isinstance(value, str)
            or len(value) > limit
            or any(unicodedata.category(c) in ("Cc", "Cs", "Cf") and c not in "\n\t" for c in value)
        ):
            raise ValueError("Invalid decision text")
    if (
        obj["action"] not in actions
        or not obj["summary"].strip()
        or bool(obj["speech"].strip()) != (obj["action"] == "speak")
    ):
        raise ValueError("Illegal action or speech")
    return Decision(**obj)


class LLMAgentPlayer(TurnPlayer):
    def __init__(self, client, strategy=""):
        self.client = client
        self.strategy = strategy

    def decide(self, view):
        return self.client.request(
            PLAYER + "\nStrategy: " + self.strategy,
            view,
            lambda obj: parse_decision(obj, view["actions"]),
        )
