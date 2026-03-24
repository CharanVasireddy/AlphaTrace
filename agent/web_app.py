"""FastAPI application entrypoint for the Alpha-Beta tutor platform."""
from __future__ import annotations

import argparse
import os
import uuid
from pathlib import Path

import uvicorn
from fastapi import Cookie, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware

from agent.schemas import AutoPlayRequest, ExplanationRequest, MoveRequest, SearchOptions, TreeRequest
from agent.service import GameSessionService

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_KNOWLEDGE_PATH = BASE_DIR / "knowledge" / "game_rules.md"

ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]


def create_app(knowledge_path: Path | None = None) -> FastAPI:
    # Session registry — each browser session gets its own GameSessionService.
    _sessions: dict[str, GameSessionService] = {}

    def _get_session(session_id: str | None, response: Response) -> GameSessionService:
        if session_id and session_id in _sessions:
            return _sessions[session_id]
        new_id = str(uuid.uuid4())
        _sessions[new_id] = GameSessionService(knowledge_path or DEFAULT_KNOWLEDGE_PATH)
        response.set_cookie("session_id", new_id, httponly=True, samesite="lax")
        return _sessions[new_id]

    app = FastAPI(
        title="AlphaTrace",
        version="2.0.0",
        description="Production-style FastAPI backend for an educational alpha-beta visualization system.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/state")
    def get_state(response: Response, max_depth: int = 6, use_alpha_beta: bool = True, session_id: str | None = Cookie(default=None)) -> dict[str, object]:
        session = _get_session(session_id, response)
        return session.get_state(SearchOptions(max_depth=max_depth, use_alpha_beta=use_alpha_beta))

    @app.post("/api/reset")
    def reset(response: Response, search: SearchOptions | None = None, session_id: str | None = Cookie(default=None)) -> dict[str, object]:
        session = _get_session(session_id, response)
        return session.reset(search or SearchOptions())

    @app.post("/api/move")
    def move(request: MoveRequest, response: Response, session_id: str | None = Cookie(default=None)) -> dict[str, object]:
        session = _get_session(session_id, response)
        try:
            return session.apply_human_move(request.index, request.search)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/agent-move")
    def agent_move(response: Response, search: SearchOptions | None = None, session_id: str | None = Cookie(default=None)) -> dict[str, object]:
        session = _get_session(session_id, response)
        return session.agent_move(search or SearchOptions())

    @app.post("/api/auto")
    def auto(request: AutoPlayRequest, response: Response, session_id: str | None = Cookie(default=None)) -> dict[str, object]:
        session = _get_session(session_id, response)
        return session.autoplay(request.search)

    @app.post("/api/pruning-tree")
    def pruning_tree(request: TreeRequest, response: Response, session_id: str | None = Cookie(default=None)) -> dict[str, object]:
        session = _get_session(session_id, response)
        payload = request.state.model_dump() if request.state else None
        return session.pruning_tree(request.search, payload)

    @app.post("/api/explanation")
    def explanation(request: ExplanationRequest, response: Response, session_id: str | None = Cookie(default=None)) -> dict[str, object]:
        session = _get_session(session_id, response)
        payload = request.state.model_dump() if request.state else None
        return session.explanation(request.search, payload)

    @app.get("/api/knowledge")
    def knowledge(response: Response, session_id: str | None = Cookie(default=None)) -> dict[str, object]:
        session = _get_session(session_id, response)
        return session.knowledge()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Alpha-Beta Tutor FastAPI server.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")
    parser.add_argument("knowledge_path", nargs="?", default=str(DEFAULT_KNOWLEDGE_PATH))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    knowledge_path = Path(args.knowledge_path)
    if not knowledge_path.exists():
        raise FileNotFoundError(f"Knowledge file not found: {knowledge_path}")
    if args.reload:
        os.environ["ALPHA_BETA_KNOWLEDGE_PATH"] = str(knowledge_path)
        uvicorn.run("agent.web_app:create_configured_app", host=args.host, port=args.port, reload=True)
        return

    app = create_app(knowledge_path)
    uvicorn.run(app, host=args.host, port=args.port, reload=False)


def create_configured_app() -> FastAPI:
    knowledge_path = Path(os.environ.get("ALPHA_BETA_KNOWLEDGE_PATH", str(DEFAULT_KNOWLEDGE_PATH)))
    return create_app(knowledge_path)


if __name__ == "__main__":
    main()
