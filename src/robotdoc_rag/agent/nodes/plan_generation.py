from __future__ import annotations

from ..state import AgentRuntimeState, append_trace
from ...schemas import GenerationPlan


def plan_generation_node(state: AgentRuntimeState) -> AgentRuntimeState:
    analysis = state["analysis"]
    evidence = state["evidence_bundle"]

    if analysis.query_type == "fact":
        strategy = "single_page"
        rationale = "Fact questions should prefer the cleanest top evidence page first."
    elif analysis.query_type == "layout":
        strategy = "multi_image_joint"
        rationale = "Layout questions benefit from joint reasoning over multiple visual pages."
    elif len(evidence.items) >= 2:
        strategy = "multi_image_joint"
        rationale = "Multiple evidence pages are available, so joint reasoning is preferred."
    else:
        strategy = "single_page"
        rationale = "Fallback to the top evidence page."

    state["generation_plan"] = GenerationPlan(strategy=strategy, rationale=rationale)
    return append_trace(
        state,
        node="plan_generation",
        status="ok",
        summary=f"Selected generation strategy: {strategy}.",
    )
