from __future__ import annotations

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    query: str = Field(..., description="User question in natural language.")
    query_id: str | None = Field(default=None, description="Optional benchmark/eval query id.")
    user_id: str | None = Field(default=None, description="Optional user identifier.")
    session_id: str | None = Field(default=None, description="Optional session identifier.")


class QueryAnalysis(BaseModel):
    query_type: str = Field(..., description="fact, layout, navigation, semantic, or unknown")
    needs_multi_page: bool = Field(default=False)
    needs_precise_grounding: bool = Field(default=True)
    routing_rationale: str = Field(..., description="Human-readable explanation for routing.")
