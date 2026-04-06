from __future__ import annotations

from pydantic import BaseModel, Field


class GenerationPlan(BaseModel):
    strategy: str
    rationale: str


class CandidateAnswer(BaseModel):
    strategy: str
    answer_text: str
    source_query_id: str | None = None
    source_artifact: str | None = None


class FinalAnswer(BaseModel):
    answer_text: str
    strategy: str | None = None
    confidence: float = Field(..., ge=0.0, le=1.0)
    grounded: bool
    evidence_pages: list[str] = Field(default_factory=list)
    explanation: str
    supported_claims: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
