from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Decision:
    action: str
    summary: str = ""
    speech: str = ""


class BasePlayer(ABC):
    @abstractmethod
    def night_action(self, view: dict) -> Decision: ...

    @abstractmethod
    def speak(self, view: dict) -> Decision: ...

    @abstractmethod
    def vote(self, view: dict) -> Decision: ...


class TurnPlayer(BasePlayer):
    @abstractmethod
    def decide(self, view): ...

    def speak(self, view):
        return self.decide(view)

    def night_action(self, view):
        return self.decide(view)

    def vote(self, view):
        return self.decide(view)
