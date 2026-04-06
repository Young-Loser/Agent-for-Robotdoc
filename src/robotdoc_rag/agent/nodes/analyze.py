from __future__ import annotations

from ..state import AgentRuntimeState, append_trace
from ...schemas import QueryAnalysis


def analyze_query_node(state: AgentRuntimeState) -> AgentRuntimeState:
    request = state["request"]
    query = request.query.lower()

    if any(token in query for token in ["diagram", "figure", "workspace", "dimensions", "layout"]):
        query_type = "layout"
    elif any(token in query for token in ["where", "section", "declaration", "emergency stop", "navigate"]):
        query_type = "navigation"
    elif any(token in query for token in ["maximum", "rated", "payload", "reach", "force", "torque", "degrees of freedom", "weight", "sensor"]):
        query_type = "fact"
    else:
        query_type = "semantic"

    analysis = QueryAnalysis(
        query_type=query_type,
        needs_multi_page=query_type in {"layout", "semantic"},
        needs_precise_grounding=query_type in {"fact", "navigation"},
        routing_rationale=f"Rule-based query analysis classified this request as {query_type}.",
    )
    state["analysis"] = analysis
    return append_trace(
        state,
        node="analyze_query",
        status="ok",
        summary=f"Classified query as {analysis.query_type}; multi_page={analysis.needs_multi_page}.",
    )
