from __future__ import annotations

from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    doc_id: str
    page_idx: int
    score: float
    source_run: str
    image_path: str | None = None
    note: str | None = None


class EvidenceBundle(BaseModel):
    items: list[EvidenceItem] = Field(default_factory=list)
    selected_run: str | None = None
    summary: str = ""
    evidence_status: str = "empty"


class VerificationResult(BaseModel):
    grounded: bool
    confidence: float = Field(..., ge=0.0, le=1.0)
    verdict: str
    issues: list[str] = Field(default_factory=list)
    supported_claims: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    claim_support_map: dict[str, list[str]] = Field(default_factory=dict)
