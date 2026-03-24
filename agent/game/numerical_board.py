"""Numerical board game used to teach minimax and alpha-beta pruning."""
from __future__ import annotations

import random

from agent.game_state import GameState, Move

BOARD_SIZE = 4
CELL_COUNT = BOARD_SIZE * BOARD_SIZE

_rng = random.Random(0xDEADBEEF)
_ZOBRIST = [[_rng.getrandbits(64) for _ in range(16)] for _ in range(CELL_COUNT)]
_TURN_HASH = _rng.getrandbits(64)


class NumericalBoard(GameState):
    """Two-player zero-sum game where players claim numbered cells for points."""

    def __init__(
        self,
        board: list[int],
        max_score: int = 0,
        min_score: int = 0,
        is_max_turn: bool = True,
        move_history: list[str] | None = None,
    ) -> None:
        if len(board) != CELL_COUNT:
            raise ValueError(f"Expected {CELL_COUNT} cells, received {len(board)}.")
        self._board = list(board)
        self._max_score = max_score
        self._min_score = min_score
        self._is_max_turn = is_max_turn
        self._move_history = list(move_history or [])
        self._hash = self._compute_hash()

    @classmethod
    def from_payload(cls, payload: dict[str, object]) -> "NumericalBoard":
        return cls(
            board=[int(value) for value in payload.get("board", [])],
            max_score=int(payload.get("max_score", 0)),
            min_score=int(payload.get("min_score", 0)),
            is_max_turn=bool(payload.get("is_max_turn", True)),
            move_history=[str(item) for item in payload.get("move_history", [])],
        )

    def get_legal_moves(self) -> list[Move]:
        moves: list[Move] = []
        for index, value in enumerate(self._board):
            if value <= 0:
                continue
            row, column = divmod(index, BOARD_SIZE)
            moves.append(
                Move(
                    from_sq=index,
                    to_sq=index,
                    notation=f"claim[{row},{column}]={value}",
                    value=value,
                )
            )
        return moves

    def apply_move(self, move: Move) -> "NumericalBoard":
        if self._board[move.from_sq] <= 0:
            raise ValueError(f"Cell {move.from_sq} is no longer available.")
        next_board = list(self._board)
        claimed_value = next_board[move.from_sq]
        next_board[move.from_sq] = 0
        next_max_score = self._max_score + claimed_value if self._is_max_turn else self._max_score
        next_min_score = self._min_score if self._is_max_turn else self._min_score + claimed_value
        next_history = self._move_history + [str(move)]
        return NumericalBoard(
            board=next_board,
            max_score=next_max_score,
            min_score=next_min_score,
            is_max_turn=not self._is_max_turn,
            move_history=next_history,
        )

    def is_terminal(self) -> bool:
        return not any(value > 0 for value in self._board)

    def is_maximizing_player(self) -> bool:
        return self._is_max_turn

    def zobrist_hash(self) -> int:
        return self._hash

    def get_features(self) -> dict[str, int]:
        open_cells = [index for index, value in enumerate(self._board) if value > 0]
        center_indexes = {5, 6, 9, 10}
        edge_indexes = {0, 1, 2, 3, 4, 7, 8, 11, 12, 13, 14, 15}
        highest_available = max((self._board[index] for index in open_cells), default=0)

        features: dict[str, int] = {
            "piece_advantage": self._max_score - self._min_score,
            "mobility": len(open_cells),
            "center_control": sum(1 for index in center_indexes if self._board[index] > 0),
            "edge_penalty": sum(1 for index in edge_indexes if self._board[index] > 0),
            "tempo_bonus": 1 if self._is_max_turn else -1,
            "highest_available": highest_available,
        }

        for index in open_cells:
            features[f"capture_value_{index}"] = self._board[index]

        if self.is_terminal():
            features["terminal_value"] = self._max_score - self._min_score

        return features

    def to_display_string(self) -> str:
        turn = "MAX" if self._is_max_turn else "MIN"
        rows = [f"Turn: {turn} | MAX={self._max_score} | MIN={self._min_score}"]
        for row in range(BOARD_SIZE):
            cells = [f"{self._board[row * BOARD_SIZE + column]:2d}" for column in range(BOARD_SIZE)]
            rows.append(" ".join(cells))
        return "\n".join(rows)

    def serialize(self) -> dict[str, object]:
        legal_moves = self.get_legal_moves()
        return {
            "board": list(self._board),
            "max_score": self._max_score,
            "min_score": self._min_score,
            "is_max_turn": self._is_max_turn,
            "turn": "MAX" if self._is_max_turn else "MIN",
            "is_terminal": self.is_terminal(),
            "legal_moves": [
                {
                    "index": move.from_sq,
                    "notation": str(move),
                    "value": move.value,
                }
                for move in legal_moves
            ],
            "move_history": list(self._move_history),
            "winner": self._winner(),
        }

    def _winner(self) -> str | None:
        if not self.is_terminal():
            return None
        if self._max_score > self._min_score:
            return "MAX"
        if self._min_score > self._max_score:
            return "MIN"
        return "DRAW"

    def _compute_hash(self) -> int:
        hash_value = _TURN_HASH if self._is_max_turn else 0
        for index, value in enumerate(self._board):
            hash_value ^= _ZOBRIST[index][min(max(value, 0), 15)]
        # Include scores in hash so transposition table entries are not reused
        # across positions that differ only in accumulated score.
        hash_value ^= hash((self._max_score, self._min_score))
        return hash_value

    @property
    def board(self) -> list[int]:
        return list(self._board)

    @property
    def max_score(self) -> int:
        return self._max_score

    @property
    def min_score(self) -> int:
        return self._min_score

    @property
    def is_max_turn(self) -> bool:
        return self._is_max_turn
