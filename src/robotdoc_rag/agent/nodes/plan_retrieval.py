from __future__ import annotations

from ..state import AgentRuntimeState, append_trace
from ...schemas import RetrievalPlan


def plan_retrieval_node(state: AgentRuntimeState) -> AgentRuntimeState:
    analysis = state["analysis"]

    if analysis.query_type == "fact":
        plan = RetrievalPlan(
            primary_run="two_stage",
            candidate_runs=["two_stage", "bm25", "siglip_v1"],
            rationale="Fact questions benefit from OCR recall plus visual reranking.",
        )
    elif analysis.query_type == "layout":
        plan = RetrievalPlan(
            primary_run="siglip_v1",
            candidate_runs=["siglip_v1", "two_stage", "vision_smoke"],
            rationale="Layout questions should prefer visually informed retrieval.",
        )
    elif analysis.query_type == "navigation":
        plan = RetrievalPlan(
            primary_run="bm25",
            candidate_runs=["bm25", "two_stage", "siglip_v1"],
            rationale="Navigation questions usually align with OCR text and section language.",
        )
    else:
        plan = RetrievalPlan(
            primary_run="two_stage",
            candidate_runs=["two_stage", "siglip_v1", "bm25"],
            rationale="Semantic questions benefit from mixed retrieval with a strong rerank path.",
        )

    state["retrieval_plan"] = plan
    return append_trace(
        state,
        node="plan_retrieval",
        status="ok",
        summary=f"Primary retrieval run: {plan.primary_run}.",
    )
