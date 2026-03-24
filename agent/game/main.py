"""
CLI entry point.

Usage:
  python -m agent.game.main [path/to/game_rules.md] [--debug]

Defaults:
  md path -> agent/knowledge/game_rules.md
  debug   -> off
"""
import logging
import sys
from pathlib import Path

# Allow running from the agent/ directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.adk_agent import AlphaBetaTutorAgent
from agent.game.numerical_board import NumericalBoard


DEFAULT_KNOWLEDGE_PATH = Path(__file__).resolve().parents[1] / "knowledge" / "game_rules.md"


def main() -> None:
    md_path = DEFAULT_KNOWLEDGE_PATH
    debug = False

    for arg in sys.argv[1:]:
        if arg == "--debug":
            debug = True
        elif arg.endswith(".md"):
            md_path = Path(arg)

    if not md_path.exists():
        raise FileNotFoundError(f"Knowledge file not found: {md_path}")

    logging.basicConfig(
        level=logging.DEBUG if debug else logging.WARNING,
        format="[%(levelname)s] %(message)s",
    )

    agent = AlphaBetaTutorAgent()
    agent.load_knowledge(str(md_path))

    initial_board = [
        7, 3, 5, 2,
        4, 9, 1, 6,
        8, 2, 4, 3,
        1, 5, 7, 6,
    ]
    state = NumericalBoard(initial_board)

    print("=== Alpha-Beta Agent Demo ===")
    print(f"Knowledge file: {md_path}\n")

    turn = 0
    while not state.is_terminal():
        turn += 1
        print(f"--- Turn {turn} ---")
        print(state.to_display_string())

        best = agent.get_best_move(state)
        if best is None:
            break

        print(f"Best move : {best}")
        print(f"Eval score: {agent.evaluate_state(state)['score']:+d}")
        if debug:
            from agent.schemas import SearchOptions
            print(agent.explain_decision(state, SearchOptions())['summary'])
        print()

        state = state.apply_move(best)

    print("=== GAME OVER ===")
    print(state.to_display_string())
    print(f"MAX score: {state.max_score}")
    print(f"MIN score: {state.min_score}")
    if state.max_score > state.min_score:
        print("MAX wins!")
    elif state.min_score > state.max_score:
        print("MIN wins!")
    else:
        print("Draw!")


if __name__ == "__main__":
    main()
