from __future__ import annotations

from ..state import AgentRuntimeState, append_trace
from ...schemas import FinalAnswer


def assemble_final_response_node(state: AgentRuntimeState) -> AgentRuntimeState:
    candidate = state["candidate_answer"]
    verification = state["verification"]
    evidence = state["evidence_bundle"]

    final_answer = FinalAnswer(
        answer_text=candidate.answer_text,
        strategy=candidate.strategy,
        confidence=verification.confidence,
        grounded=verification.grounded,
        evidence_pages=[f"{item.doc_id}:{item.page_idx:04d}" for item in evidence.items],
        explanation=verification.verdict,
        supported_claims=verification.supported_claims,
        unsupported_claims=verification.unsupported_claims,
    )
    state["final_answer"] = final_answer
    return append_trace(
        state,
        node="assemble_final_response",
        status="ok",
        summary=f"Final response assembled with {len(final_answer.evidence_pages)} evidence pages.",
    )
