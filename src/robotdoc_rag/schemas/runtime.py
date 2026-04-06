from __future__ import annotations

from pydantic import BaseModel, Field


class TraceEvent(BaseModel):
    node: str
    status: str
    summary: str


class RuntimeTrace(BaseModel):
    events: list[TraceEvent] = Field(default_factory=list)
