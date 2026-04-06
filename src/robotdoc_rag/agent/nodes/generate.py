from __future__ import annotations

from ..state import AgentRuntimeState, append_trace
from ...schemas import CandidateAnswer
from ...services import GenerationService


def generate_answer_node(state: AgentRuntimeState) -> AgentRuntimeState:
    request = state["request"]
    plan = state["generation_plan"]
    evidence = state["evidence_bundle"]
    service = GenerationService()

    try:
        case = service.find_case(query_id=request.query_id, question=request.query)
        answer_text = case.final_answer or "No final answer was stored in the generation artifact."
        source_query_id = case.query_id
        source_artifact = str(service.default_multistrategy_file)
    except KeyError:
        if evidence.items:
            live_result = service.generate_live_answer(
                question=request.query,
                image_paths=[item.image_path for item in evidence.items if item.image_path],
                strategy=plan.strategy,
            )
            answer_text = live_result["answer"]
            source_query_id = request.query_id
            source_artifact = "live_generation"
        else:
            answer_text = "No cached generation case matched this query and no evidence pages were available."
            source_query_id = request.query_id
            source_artifact = None

    state["candidate_answer"] = CandidateAnswer(
        strategy=plan.strategy,
        answer_text=answer_text,
        source_query_id=source_query_id,
        source_artifact=source_artifact,
    )
    return append_trace(
        state,
        node="generate_answer",
        status="ok",
        summary=f"Prepared candidate answer with strategy {plan.strategy}.",
    )
