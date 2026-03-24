"""Abstract contracts for GameState and Move."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(slots=True)
class Move:
    """Lightweight move representation used by the numerical board game."""

    from_sq: int
    to_sq: int
    notation: str
    value: int = 0
    order_score: int = field(default=0, compare=False, repr=False)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Move) and self.from_sq == other.from_sq and self.to_sq == other.to_sq

    def __hash__(self) -> int:
        return hash((self.from_sq, self.to_sq))

    def __str__(self) -> str:
        return self.notation


class GameState(ABC):
    """Contract every game must fulfill to plug into the search agent."""

    @abstractmethod
    def get_legal_moves(self) -> list[Move]:
        raise NotImplementedError

    @abstractmethod
    def apply_move(self, move: Move) -> "GameState":
        raise NotImplementedError

    @abstractmethod
    def is_terminal(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def is_maximizing_player(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def zobrist_hash(self) -> int:
        raise NotImplementedError

    @abstractmethod
    def get_features(self) -> dict[str, int]:
        raise NotImplementedError

    @abstractmethod
    def to_display_string(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def serialize(self) -> dict[str, object]:
        raise NotImplementedError
