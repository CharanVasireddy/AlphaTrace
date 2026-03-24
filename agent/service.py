"""Application services for session state, search orchestration, and explanations."""
from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agent.adk_agent import AlphaBetaTutorAgent
from agent.game.numerical_board import CELL_COUNT, NumericalBoard
from agent.schemas import SearchOptions

DEFAULT_BOARD = [
    7, 3, 5, 2,
    4, 9, 1, 6,
    8, 2, 4, 3,
    1, 5, 7, 6,
]


@dataclass(slots=True)
class SessionSnapshot:
    state: NumericalBoard
    analysis: dict[str, Any]
    explanation: dict[str, Any]


class GameSessionService:
    """Stateful service used by the API to manage the teaching session."""

    def __init__(self, knowledge_path: Path) -> None:
        self._knowledge_path = knowledge_path
        self._agent = AlphaBetaTutorAgent(knowledge_path=str(knowledge_path))
        self._lock = threading.Lock()
        self._state = NumericalBoard(DEFAULT_BOARD)

    def reset(self, search: SearchOptions | None = None) -> dict[str, Any]:
        with self._lock:
            self._state = NumericalBoard(DEFAULT_BOARD)
            return self._serialize(search or SearchOptions(), last_action="Board reset.")

    def get_state(self, search: SearchOptions | None = None) -> dict[str, Any]:
        with self._lock:
            return self._serialize(search or SearchOptions())

    def apply_human_move(self, index: int, search: SearchOptions) -> dict[str, Any]:
        with self._lock:
            move = next((item for item in self._state.get_legal_moves() if item.from_sq == index), None)
            if move is None:
                raise ValueError(f"Cell {index} is not a legal move.")
            self._state = self._state.apply_move(move)
            return self._serialize(search, last_action=f"You played {move}.")

    def agent_move(self, search: SearchOptions) -> dict[str, Any]:
        with self._lock:
            move = self._agent.get_best_move(self._state, search)
            if move is None:
                return self._serialize(search, last_action="No legal moves available.")
            self._state = self._state.apply_move(move)
            return self._serialize(search, last_action=f"Agent played {move}.")

    def autoplay(self, search: SearchOptions) -> dict[str, Any]:
        with self._lock:
            played_moves: list[str] = []
            for _ in range(search.auto_play_limit):
                if self._state.is_terminal():
                    break
                move = self._agent.get_best_move(self._state, search)
                if move is None:
                    break
                played_moves.append(str(move))
                self._state = self._state.apply_move(move)
            message = "Autoplay complete." if played_moves else "Autoplay found no moves."
            return self._serialize(search, last_action=message, auto_play_moves=played_moves)

    def pruning_tree(self, search: SearchOptions, payload: dict[str, object] | None = None) -> dict[str, Any]:
        with self._lock:
            state = NumericalBoard.from_payload(payload) if payload else self._state
            analysis = self._agent.analyze_state(state, search)
            return analysis["search"]

    def explanation(self, search: SearchOptions, payload: dict[str, object] | None = None) -> dict[str, Any]:
        with self._lock:
            state = NumericalBoard.from_payload(payload) if payload else self._state
            return self._agent.explain_decision(state, search)

    def knowledge(self) -> dict[str, Any]:
        with self._lock:
            return self._agent.load_knowledge(str(self._knowledge_path))

    def _serialize(
        self,
        search: SearchOptions,
        *,
        last_action: str | None = None,
        auto_play_moves: list[str] | None = None,
    ) -> dict[str, Any]:
        snapshot = self._snapshot(search)
        state_payload = snapshot.state.serialize()
        state_payload["last_action"] = last_action
        state_payload["auto_play_moves"] = auto_play_moves or []
        state_payload["knowledge_path"] = str(self._knowledge_path)
        state_payload["analysis"] = snapshot.analysis
        state_payload["explanation"] = snapshot.explanation
        return state_payload

    def _snapshot(self, search: SearchOptions) -> SessionSnapshot:
        analysis = self._agent.analyze_state(self._state, search)
        explanation = self._agent.explain_decision(self._state, search, analysis=analysis)
        return SessionSnapshot(state=self._state, analysis=analysis, explanation=explanation)

    @staticmethod
    def validate_board(values: list[int]) -> None:
        if len(values) != CELL_COUNT:
            raise ValueError(f"Expected {CELL_COUNT} board values.")
