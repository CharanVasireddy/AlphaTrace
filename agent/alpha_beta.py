"""Advanced minimax and alpha-beta search with visualization-friendly analysis."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Literal

from agent.evaluation import EvaluationFunction, INF
from agent.game_state import GameState, Move

EXACT = 0
LOWERBOUND = 1
UPPERBOUND = 2
KILLER_SLOTS = 2


@dataclass(slots=True)
class TTEntry:
    score: int
    depth: int
    flag: int
    best_move: Move | None


@dataclass(slots=True)
class SearchMetrics:
    nodes_explored: int = 0
    nodes_expanded: int = 0
    leaf_nodes: int = 0
    pruned_nodes: int = 0
    cutoffs: int = 0
    transposition_hits: int = 0
    transposition_stores: int = 0
    elapsed_ms: float = 0.0


@dataclass(slots=True)
class SearchStep:
    kind: str
    node_id: str
    parent_id: str | None
    depth: int
    alpha: int | None
    beta: int | None
    score: int | None
    move: str | None
    message: str
    pruned_moves: list[str] = field(default_factory=list)


@dataclass(slots=True)
class SearchNode:
    id: str
    label: str
    role: Literal["max", "min", "pruned", "root"]
    depth: int
    alpha: int | None
    beta: int | None
    score: int | None = None
    move: str | None = None
    best_path: bool = False
    pruned: bool = False
    terminal: bool = False
    expanded: bool = False
    cutoff: bool = False
    children: list["SearchNode"] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "label": self.label,
            "role": self.role,
            "depth": self.depth,
            "alpha": self.alpha,
            "beta": self.beta,
            "score": self.score,
            "move": self.move,
            "best_path": self.best_path,
            "pruned": self.pruned,
            "terminal": self.terminal,
            "expanded": self.expanded,
            "cutoff": self.cutoff,
            "children": [child.as_dict() for child in self.children],
        }


@dataclass(slots=True)
class SearchResult:
    best_move: Move | None
    best_score: int
    algorithm: str
    metrics: SearchMetrics
    steps: list[SearchStep]
    tree: SearchNode


class TranspositionTable:
    def __init__(self) -> None:
        self._table: dict[int, TTEntry] = {}

    def probe(self, hash_value: int) -> TTEntry | None:
        return self._table.get(hash_value)

    def store(self, hash_value: int, entry: TTEntry) -> None:
        self._table[hash_value] = entry

    def clear(self) -> None:
        self._table.clear()


class AlphaBetaEngine:
    """Negamax searcher with optional alpha-beta pruning and full trace output."""

    def __init__(
        self,
        evaluation: EvaluationFunction,
        *,
        max_depth: int = 6,
        min_depth: int = 1,
        time_limit_ms: int = 2500,
        use_alpha_beta: bool = True,
        use_iterative_deepening: bool = True,
        use_transposition_table: bool = True,
    ) -> None:
        self._evaluation = evaluation
        self.max_depth = max_depth
        self.min_depth = min_depth
        self.time_limit_ms = time_limit_ms
        self.use_alpha_beta = use_alpha_beta
        self.use_iterative_deepening = use_iterative_deepening
        self.use_transposition_table = use_transposition_table
        self._table = TranspositionTable()
        self._killer_moves: list[list[Move | None]] = []
        self._deadline = 0.0
        self._stop = False
        self._metrics = SearchMetrics()
        self._steps: list[SearchStep] = []
        self._next_node_id = 0

    def analyze(
        self,
        state: GameState,
        *,
        max_depth: int | None = None,
        use_alpha_beta: bool | None = None,
    ) -> SearchResult:
        search_depth = max_depth or self.max_depth
        prune_enabled = self.use_alpha_beta if use_alpha_beta is None else use_alpha_beta
        algorithm = "alpha_beta" if prune_enabled else "minimax"
        legal_moves = state.get_legal_moves()

        if not legal_moves:
            root = SearchNode(
                id="node-0",
                label="ROOT",
                role="root",
                depth=0,
                alpha=-INF,
                beta=INF,
            )
            return SearchResult(
                best_move=None,
                best_score=self._evaluation.evaluate(state),
                algorithm=algorithm,
                metrics=SearchMetrics(),
                steps=[],
                tree=root,
            )

        self._prepare_search(search_depth)
        start = time.perf_counter()

        best_move = legal_moves[0]
        best_score = -INF
        final_root = SearchNode(
            id="node-0",
            label="ROOT",
            role="root",
            depth=0,
            alpha=-INF,
            beta=INF,
        )
        final_steps: list[SearchStep] = []
        depth_range = range(self.min_depth, search_depth + 1) if self.use_iterative_deepening else range(search_depth, search_depth + 1)

        for current_depth in depth_range:
            if self._is_time_up():
                break
            self._steps = []
            self._next_node_id = 0
            iteration_root = self._make_node(
                label="ROOT",
                role="root",
                depth=0,
                move=None,
                alpha=-INF,
                beta=INF,
            )
            iteration_score, iteration_move = self._search_root(
                state=state,
                depth=current_depth,
                root=iteration_root,
                prune_enabled=prune_enabled,
            )
            if iteration_move is None:
                break
            best_move = iteration_move
            best_score = iteration_score
            final_root = iteration_root
            final_steps = list(self._steps)
            if abs(best_score) >= INF - 100:
                break

        self._metrics.elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)
        self._mark_best_path(final_root, str(best_move))
        return SearchResult(
            best_move=best_move,
            best_score=best_score,
            algorithm=algorithm,
            metrics=self._metrics,
            steps=final_steps,
            tree=final_root,
        )

    def _prepare_search(self, search_depth: int) -> None:
        self._table.clear()
        self._killer_moves = [[None for _ in range(KILLER_SLOTS)] for _ in range(search_depth + 3)]
        self._deadline = time.perf_counter() + (self.time_limit_ms / 1000.0)
        self._stop = False
        self._metrics = SearchMetrics()
        self._steps = []
        self._next_node_id = 0

    def _search_root(
        self,
        *,
        state: GameState,
        depth: int,
        root: SearchNode,
        prune_enabled: bool,
    ) -> tuple[int, Move | None]:
        root.children = []
        root.score = None
        root.expanded = True

        alpha = -INF
        beta = INF
        best_move: Move | None = None
        best_score = -INF
        ordered_moves = self._order_moves(state.get_legal_moves(), state, 0)

        for move in ordered_moves:
            if self._is_time_up():
                break
            child_state = state.apply_move(move)
            child_node = self._make_node(
                label=str(move),
                role="max" if child_state.is_maximizing_player() else "min",
                depth=1,
                move=str(move),
                alpha=-beta,
                beta=-alpha,
            )
            root.children.append(child_node)
            self._record_step(
                kind="expand",
                node=child_node,
                parent_id=root.id,
                message=f"Exploring {move} at depth {depth}.",
            )
            score = -self._search(
                state=child_state,
                depth=depth - 1,
                alpha=-beta,
                beta=-alpha,
                ply=1,
                prune_enabled=prune_enabled,
                node=child_node,
            )
            child_node.score = score
            if score > best_score:
                best_score = score
                best_move = move
            alpha = max(alpha, score)
            root.alpha = alpha

        root.score = best_score
        return best_score, best_move

    def _search(
        self,
        *,
        state: GameState,
        depth: int,
        alpha: int,
        beta: int,
        ply: int,
        prune_enabled: bool,
        node: SearchNode,
    ) -> int:
        self._metrics.nodes_explored += 1
        node.alpha = alpha
        node.beta = beta
        node.expanded = True

        if self._is_time_up():
            score = self._evaluation.evaluate(state)
            node.score = score
            self._record_step(
                kind="time_cut",
                node=node,
                parent_id=None,
                message="Time limit reached; using static evaluation.",
            )
            return score

        entry = self._table.probe(state.zobrist_hash()) if self.use_transposition_table else None
        if entry and entry.depth >= depth:
            self._metrics.transposition_hits += 1
            node.score = entry.score
            self._record_step(
                kind="tt_hit",
                node=node,
                parent_id=None,
                message=f"Transposition hit reused score {entry.score:+d}.",
            )
            if prune_enabled:
                if entry.flag == EXACT:
                    return entry.score
                if entry.flag == LOWERBOUND:
                    alpha = max(alpha, entry.score)
                elif entry.flag == UPPERBOUND:
                    beta = min(beta, entry.score)
                if alpha >= beta:
                    return entry.score

        if depth <= 0 or state.is_terminal():
            self._metrics.leaf_nodes += 1
            score = self._evaluation.evaluate(state)
            node.score = score
            node.terminal = True
            self._record_step(
                kind="evaluate",
                node=node,
                parent_id=None,
                message=f"Leaf evaluation = {score:+d}.",
            )
            return score

        moves = self._order_moves(state.get_legal_moves(), state, ply)
        if not moves:
            self._metrics.leaf_nodes += 1
            score = self._evaluation.evaluate(state)
            node.score = score
            node.terminal = True
            return score

        self._metrics.nodes_expanded += 1
        original_alpha = alpha
        best_move: Move | None = None
        best_score = -INF

        for index, move in enumerate(moves):
            if self._is_time_up():
                break
            child_state = state.apply_move(move)
            child_node = self._make_node(
                label=str(move),
                role="max" if child_state.is_maximizing_player() else "min",
                depth=node.depth + 1,
                move=str(move),
                alpha=-beta,
                beta=-alpha,
            )
            node.children.append(child_node)
            self._record_step(
                kind="expand",
                node=child_node,
                parent_id=node.id,
                message=f"Expanding {move}.",
            )
            score = -self._search(
                state=child_state,
                depth=depth - 1,
                alpha=-beta,
                beta=-alpha,
                ply=ply + 1,
                prune_enabled=prune_enabled,
                node=child_node,
            )
            child_node.score = score
            node.score = score if node.score is None else max(node.score, score)

            self._record_step(
                kind="propagate",
                node=node,
                parent_id=child_node.id,
                message=f"{move} propagated score {score:+d} upward.",
                score=score,
            )

            if score > best_score:
                best_score = score
                best_move = move
            alpha = max(alpha, score)
            node.alpha = alpha

            if prune_enabled and alpha >= beta:
                skipped = [str(item) for item in moves[index + 1 :]]
                self._metrics.cutoffs += 1
                self._metrics.pruned_nodes += len(skipped)
                node.cutoff = True
                self._store_killer(move, ply)
                for skipped_move in skipped:
                    node.children.append(
                        SearchNode(
                            id=self._allocate_node_id(),
                            label=skipped_move,
                            role="pruned",
                            depth=node.depth + 1,
                            alpha=None,
                            beta=None,
                            move=skipped_move,
                            pruned=True,
                        )
                    )
                self._record_step(
                    kind="cutoff",
                    node=node,
                    parent_id=None,
                    message=f"Pruned {len(skipped)} branch(es) because beta <= alpha.",
                    pruned_moves=skipped,
                )
                break

        if self.use_transposition_table:
            flag = EXACT
            if best_score <= original_alpha:
                flag = UPPERBOUND
            elif best_score >= beta:
                flag = LOWERBOUND
            self._table.store(
                state.zobrist_hash(),
                TTEntry(score=best_score, depth=depth, flag=flag, best_move=best_move),
            )
            self._metrics.transposition_stores += 1
        node.score = best_score
        return best_score

    def _order_moves(self, moves: list[Move], state: GameState, ply: int) -> list[Move]:
        transposition = self._table.probe(state.zobrist_hash()) if self.use_transposition_table else None
        best_move = transposition.best_move if transposition else None
        for move in moves:
            score = self._evaluation.move_order_score(move, state)
            if best_move and move == best_move:
                score += 10_000
            if self._is_killer(move, ply):
                score += 5_000
            score += move.value * 100
            move.order_score = score
        return sorted(moves, key=lambda candidate: candidate.order_score, reverse=True)

    def _record_step(
        self,
        *,
        kind: str,
        node: SearchNode,
        parent_id: str | None,
        message: str,
        score: int | None = None,
        pruned_moves: list[str] | None = None,
    ) -> None:
        self._steps.append(
            SearchStep(
                kind=kind,
                node_id=node.id,
                parent_id=parent_id,
                depth=node.depth,
                alpha=node.alpha,
                beta=node.beta,
                score=node.score if score is None else score,
                move=node.move,
                message=message,
                pruned_moves=pruned_moves or [],
            )
        )

    def _make_node(
        self,
        *,
        label: str,
        role: Literal["max", "min", "pruned", "root"],
        depth: int,
        move: str | None,
        alpha: int | None,
        beta: int | None,
    ) -> SearchNode:
        return SearchNode(
            id=self._allocate_node_id(),
            label=label,
            role=role,
            depth=depth,
            alpha=alpha,
            beta=beta,
            move=move,
        )

    def _allocate_node_id(self) -> str:
        self._next_node_id += 1
        return f"node-{self._next_node_id}"

    def _store_killer(self, move: Move, ply: int) -> None:
        if ply >= len(self._killer_moves):
            return
        if move != self._killer_moves[ply][0]:
            self._killer_moves[ply][1] = self._killer_moves[ply][0]
            self._killer_moves[ply][0] = move

    def _is_killer(self, move: Move, ply: int) -> bool:
        if ply >= len(self._killer_moves):
            return False
        return move in self._killer_moves[ply]

    def _is_time_up(self) -> bool:
        if self._stop:
            return True
        if time.perf_counter() >= self._deadline:
            self._stop = True
        return self._stop

    def _mark_best_path(self, node: SearchNode, best_move: str) -> None:
        node.best_path = True
        for child in node.children:
            if child.move == best_move:
                child.best_path = True
                self._mark_best_path(child, best_move)
