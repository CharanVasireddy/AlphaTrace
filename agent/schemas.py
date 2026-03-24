"""Pydantic schemas shared by the FastAPI surface."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SearchOptions(BaseModel):
    max_depth: int = Field(default=6, ge=1, le=12)
    use_alpha_beta: bool = True
    auto_play_limit: int = Field(default=32, ge=1, le=128)
    include_tree: bool = True


class MoveRequest(BaseModel):
    index: int = Field(ge=0, le=15)
    search: SearchOptions = Field(default_factory=SearchOptions)


class AutoPlayRequest(BaseModel):
    search: SearchOptions = Field(default_factory=SearchOptions)


class StatePayload(BaseModel):
    board: list[int]
    max_score: int = 0
    min_score: int = 0
    is_max_turn: bool = True
    move_history: list[str] = Field(default_factory=list)


class ExplanationRequest(BaseModel):
    state: StatePayload | None = None
    search: SearchOptions = Field(default_factory=SearchOptions)


class TreeRequest(BaseModel):
    state: StatePayload | None = None
    search: SearchOptions = Field(default_factory=SearchOptions)


class JSONResponseModel(BaseModel):
    data: dict[str, Any]
