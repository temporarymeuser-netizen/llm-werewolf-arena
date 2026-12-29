import json

from .base import Decision, TurnPlayer


class HumanPlayer(TurnPlayer):
    def decide(self, view):
        print(json.dumps({k: v for k, v in view.items() if k != "history"}, ensure_ascii=False))
        if view["actions"] == ["speak"]:
            return Decision("speak", speech=input("Message > ")[:600])
        while True:
            answer = input("Choose an action > ").strip()
            if answer in view["actions"]:
                return Decision(answer)


class DemoPlayer(TurnPlayer):
    """Offline plumbing check, no model or privileged engine access."""

    def decide(self, view):
        actions = view["actions"]
        phase = view["phase"]
        if phase in ("pack_chat", "speak", "free", "summary", "campaign", "defense", "last"):
            return Decision("speak", "Offline sample", "I will compare the votes.")
        if phase.startswith(("attack", "exile")):
            for a in actions:
                if a.isdigit() and int(a) not in view["pack"]:
                    return Decision(a, "First eligible seat outside known pack.")
        return Decision("pass" if "pass" in actions else actions[0], "Offline default")
