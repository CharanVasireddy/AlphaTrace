"""Google ADK-oriented tutor agent for the Alpha-Beta learning platform."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from agent.alpha_beta import AlphaBetaEngine, SearchResult
from agent.evaluation import EvaluationFunction
from agent.game.numerical_board import NumericalBoard
from agent.game_state import GameState, Move
from agent.knowledge_loader import KnowledgeLoader
from agent.schemas import SearchOptions

try:
    from google.adk.agents import Agent
    from google.adk.tools import FunctionTool
except ImportError:  # pragma: no cover
    Agent = None
    FunctionTool = None


@dataclass(slots=True)
class AgentMemory:
    """Tiny session memory used by the explanation layer and ADK wrapper."""

    loaded_files: list[str] = field(default_factory=list)
    last_best_move: str | None = None
    recent_explanations: list[str] = field(default_factory=list)

    def remember_knowledge(self, path: str) -> None:
        if path not in self.loaded_files:
            self.loaded_files.append(path)

    def remember_move(self, move: Move | None) -> None:
        self.last_best_move = str(move) if move else None

    def remember_explanation(self, text: str) -> None:
        self.recent_explanations = (self.recent_explanations + [text])[-10:]


class AlphaBetaTutorAgent:
    """Production-facing agent service with tools, planning, memory, and explanations."""

    def __init__(self, knowledge_path: str | None = None) -> None:
        self._knowledge = KnowledgeLoader()
        self._evaluation = EvaluationFunction(self._knowledge)
        self._engine = AlphaBetaEngine(self._evaluation)
        self.memory = AgentMemory()
        self._knowledge_path = knowledge_path
        if knowledge_path:
            self.load_knowledge(knowledge_path)

    def load_knowledge(self, md_file: str) -> dict[str, Any]:
        document = self._knowledge.load(md_file)
        self._evaluation = EvaluationFunction(self._knowledge)
        self._engine = AlphaBetaEngine(
            self._evaluation,
            max_depth=self._knowledge.get_constraint_int("max_depth", 6),
            min_depth=self._knowledge.get_constraint_int("min_depth", 1),
            time_limit_ms=self._knowledge.get_constraint_int("time_limit_ms", 2500),
        )
        self._knowledge_path = md_file
        self.memory.remember_knowledge(md_file)
        return {
            "knowledge_path": md_file,
            "heuristics": document.heuristics,
            "constraints": document.constraints,
            "rules": [rule.as_text() for rule in document.evaluation_rules],
            "sections": document.sections,
            "raw_markdown": document.raw_markdown,
            "tooltips": self._knowledge.list_tooltips(),
        }

    def get_best_move(self, state: GameState, search: SearchOptions | None = None) -> Move | None:
        result = self._run_search(state, search or SearchOptions())
        self.memory.remember_move(result.best_move)
        return result.best_move

    def evaluate_state(self, state: GameState) -> dict[str, Any]:
        breakdown = self._evaluation.evaluate_with_breakdown(state)
        return {
            "score": breakdown.score,
            "features": breakdown.features,
            "perspective": breakdown.perspective,
            "heuristic_contributions": breakdown.heuristic_contributions,
            "rule_applications": [
                {
                    "rule": application.rule.as_text(),
                    "feature": application.rule.feature,
                    "feature_value": application.feature_value,
                    "active": application.active,
                    "delta": application.delta,
                }
                for application in breakdown.rule_applications
            ],
        }

    def analyze_state(self, state: GameState, search: SearchOptions) -> dict[str, Any]:
        result = self._run_search(state, search)
        evaluation = self.evaluate_state(state)
        return {
            "best_move": str(result.best_move) if result.best_move else None,
            "score": result.best_score,
            "evaluation": evaluation,
            "search": self._format_search_result(result),
            "plan": self._plan_for_state(state, search, result),
        }

    def explain_decision(
        self,
        state: GameState,
        search: SearchOptions,
        *,
        analysis: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        analysis = analysis or self.analyze_state(state, search)
        search_data = analysis["search"]
        evaluation = analysis["evaluation"]
        best_move = analysis["best_move"]

        active_rules = [item for item in evaluation["rule_applications"] if item["active"]]
        cutoff_steps = [step for step in search_data["steps"] if step["kind"] == "cutoff"]
        explanation_lines = [
            f"The agent prefers `{best_move}` because it maximizes the projected score to {search_data['best_score']:+d}."
            if best_move
            else "No legal move is available from this position.",
            f"The search visited {search_data['metrics']['nodes_explored']} nodes and pruned {search_data['metrics']['pruned_nodes']} branches.",
        ]
        if active_rules:
            rule = active_rules[0]
            explanation_lines.append(
                f"The knowledge base emphasized `{rule['feature']}` with delta {rule['delta']:+d} at feature value {rule['feature_value']}."
            )
        if cutoff_steps:
            explanation_lines.append(
                "A cutoff occurred because beta became less than or equal to alpha, so later sibling branches could not improve the result."
            )

        explanation_text = " ".join(explanation_lines)
        self.memory.remember_explanation(explanation_text)

        return {
            "summary": explanation_text,
            "best_move": best_move,
            "why_pruned": [
                {
                    "node_id": step["node_id"],
                    "message": step["message"],
                    "pruned_moves": step["pruned_moves"],
                }
                for step in cutoff_steps
            ],
            "evaluation": evaluation,
            "memory": {
                "loaded_files": list(self.memory.loaded_files),
                "last_best_move": self.memory.last_best_move,
                "recent_explanations": list(self.memory.recent_explanations),
            },
            "plan": analysis["plan"],
        }

    def build_google_adk_agent(self) -> Any:
        if Agent is None or FunctionTool is None:
            return None

        def _load_knowledge(md_file: str) -> dict[str, Any]:
            return self.load_knowledge(md_file)

        def _evaluate_state(state: dict[str, object]) -> dict[str, Any]:
            return self.evaluate_state(NumericalBoard.from_payload(state))

        def _get_best_move(state: dict[str, object]) -> dict[str, Any]:
            board = NumericalBoard.from_payload(state)
            move = self.get_best_move(board, SearchOptions())
            return {"best_move": str(move) if move else None}

        def _explain_decision(state: dict[str, object]) -> dict[str, Any]:
            board = NumericalBoard.from_payload(state)
            return self.explain_decision(board, SearchOptions())

        return Agent(
            name="alpha-beta-tutor",
            model="gemini-2.0-flash",
            description="Interactive alpha-beta tutoring agent with markdown knowledge and explainable search.",
            instruction=(
                "Plan before acting. Use load_knowledge to ground yourself in the markdown knowledge base, "
                "then use get_best_move, evaluate_state, and explain_decision to teach the user why the search behaves as it does."
            ),
            tools=[
                FunctionTool(_load_knowledge),
                FunctionTool(_get_best_move),
                FunctionTool(_evaluate_state),
                FunctionTool(_explain_decision),
            ],
        )

    def _run_search(self, state: GameState, search: SearchOptions) -> SearchResult:
        return self._engine.analyze(
            state,
            max_depth=search.max_depth,
            use_alpha_beta=search.use_alpha_beta,
        )

    def _format_search_result(self, result: SearchResult) -> dict[str, Any]:
        return {
            "algorithm": result.algorithm,
            "best_move": str(result.best_move) if result.best_move else None,
            "best_score": result.best_score,
            "metrics": {
                "nodes_explored": result.metrics.nodes_explored,
                "nodes_expanded": result.metrics.nodes_expanded,
                "leaf_nodes": result.metrics.leaf_nodes,
                "pruned_nodes": result.metrics.pruned_nodes,
                "cutoffs": result.metrics.cutoffs,
                "transposition_hits": result.metrics.transposition_hits,
                "transposition_stores": result.metrics.transposition_stores,
                "elapsed_ms": result.metrics.elapsed_ms,
            },
            "steps": [
                {
                    "kind": step.kind,
                    "node_id": step.node_id,
                    "parent_id": step.parent_id,
                    "depth": step.depth,
                    "alpha": step.alpha,
                    "beta": step.beta,
                    "score": step.score,
                    "move": step.move,
                    "message": step.message,
                    "pruned_moves": step.pruned_moves,
                }
                for step in result.steps
            ],
            "tree": result.tree.as_dict(),
        }

    def _plan_for_state(
        self,
        state: GameState,
        search: SearchOptions,
        result: SearchResult,
    ) -> dict[str, Any]:
        return {
            "goal": "Choose the highest-value move while exposing pruning decisions for teaching.",
            "strategy": [
                "Load weighted heuristics and constraints from markdown knowledge.",
                f"Search to depth {search.max_depth} using {'alpha-beta pruning' if search.use_alpha_beta else 'plain minimax'}.",
                "Rank moves with transposition-table hints and killer move ordering.",
                "Translate evaluation and pruning events into natural-language explanations.",
            ],
            "memory_state": {
                "knowledge_files": list(self.memory.loaded_files),
                "last_best_move": self.memory.last_best_move,
                "history_length": len(getattr(state, "serialize", lambda: {"move_history": []})().get("move_history", [])),
            },
            "outcome": {
                "best_move": str(result.best_move) if result.best_move else None,
                "score": result.best_score,
            },
        }
