"""Knowledge-driven evaluation and explanation helpers."""
from __future__ import annotations

from dataclasses import dataclass

from agent.game_state import GameState, Move
from agent.knowledge_loader import KnowledgeLoader, RuleApplication

INF = 10_000_000


@dataclass(slots=True)
class EvaluationBreakdown:
    """Detailed evaluation output used by the API and the explanation panel."""

    score: int
    heuristic_contributions: list[dict[str, int]]
    rule_applications: list[RuleApplication]
    features: dict[str, int]
    perspective: str


class EvaluationFunction:
    """Scores a GameState using heuristics and rules from the knowledge file."""

    def __init__(self, knowledge: KnowledgeLoader) -> None:
        self._knowledge = knowledge

    def evaluate(self, state: GameState) -> int:
        return self.evaluate_with_breakdown(state).score

    def evaluate_with_breakdown(self, state: GameState) -> EvaluationBreakdown:
        if state.is_terminal():
            terminal_score = self._terminal_score(state)
            return EvaluationBreakdown(
                score=terminal_score,
                heuristic_contributions=[],
                rule_applications=[],
                features=state.get_features(),
                perspective="MAX" if state.is_maximizing_player() else "MIN",
            )

        features = state.get_features()
        heuristic_contributions: list[dict[str, int]] = []
        raw_score = 0
        for key, weight in self._knowledge.heuristics.items():
            feature_value = features.get(key, 0)
            contribution = weight * feature_value
            heuristic_contributions.append(
                {
                    "feature": key,
                    "weight": weight,
                    "feature_value": feature_value,
                    "contribution": contribution,
                }
            )
            raw_score += contribution

        rule_applications = self._knowledge.explain_active_rules(features)
        for application in rule_applications:
            raw_score += application.delta

        perspective = "MAX" if state.is_maximizing_player() else "MIN"
        signed_score = raw_score if state.is_maximizing_player() else -raw_score

        return EvaluationBreakdown(
            score=signed_score,
            heuristic_contributions=heuristic_contributions,
            rule_applications=rule_applications,
            features=features,
            perspective=perspective,
        )

    def move_order_score(self, move: Move, state: GameState) -> int:
        landing_bonus = state.get_features().get(f"capture_value_{move.to_sq}", 0)
        piece_weight = self._knowledge.get_heuristic("piece_advantage", 100)
        center_weight = self._knowledge.get_heuristic("center_control", 30)
        center_bonus = 1 if move.to_sq in {5, 6, 9, 10} else 0
        return (piece_weight * landing_bonus) + (center_weight * center_bonus)

    def _terminal_score(self, state: GameState) -> int:
        features = state.get_features()
        terminal_value = features.get("terminal_value")
        if terminal_value is None:
            return self._knowledge.get_heuristic("default_score", 0)
        return terminal_value if state.is_maximizing_player() else -terminal_value
