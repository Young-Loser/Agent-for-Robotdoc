from __future__ import annotations

from typing import TypedDict

from ..schemas import (
    CandidateAnswer,
    EvidenceBundle,
    FinalAnswer,
    GenerationPlan,
    QueryAnalysis,
    QueryRequest,
    RetrievalPlan,
    RetrievalRunResult,
    RuntimeTrace,
    TraceEvent,
    VerificationResult,
)


class AgentRuntimeState(TypedDict, total=False):
    request: QueryRequest
    analysis: QueryAnalysis
    retrieval_plan: RetrievalPlan
    retrieval_candidates: list[RetrievalRunResult]
    selected_retrieval: RetrievalRunResult
    evidence_bundle: EvidenceBundle
    generation_plan: GenerationPlan
    candidate_answer: CandidateAnswer
    verification: VerificationResult
    final_answer: FinalAnswer
    trace: RuntimeTrace
    errors: list[str]


def append_trace(state: AgentRuntimeState, *, node: str, status: str, summary: str) -> AgentRuntimeState:
    trace = state.get("trace") or RuntimeTrace()
    trace.events.append(TraceEvent(node=node, status=status, summary=summary))
    state["trace"] = trace
    return state


def append_error(state: AgentRuntimeState, message: str) -> AgentRuntimeState:
    errors = list(state.get("errors") or [])
    errors.append(message)
    state["errors"] = errors
    return state
