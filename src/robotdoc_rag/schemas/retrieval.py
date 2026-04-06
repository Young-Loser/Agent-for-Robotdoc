from __future__ import annotations

from pydantic import BaseModel, Field


class RetrievedPageRecord(BaseModel):
    doc_id: str
    page_idx: int
    score: float


class RetrievalPlan(BaseModel):
    primary_run: str
    candidate_runs: list[str] = Field(default_factory=list)
    rationale: str


class RetrievalRunResult(BaseModel):
    run_name: str
    query_id: str | None = None
    query_type: str
    query_en: str
    gold_doc_id: str | None = None
    gold_page_idx: int | None = None
    top1_doc_id: str
    top1_page_idx: int
    top1_doc_hit: bool
    top1_exact_hit: bool
    top5_doc_hit: bool
    top5_exact_hit: bool
    retrieved_pages: list[RetrievedPageRecord] = Field(default_factory=list)
