from __future__ import annotations

from typing import Any

from .graph import run_agent_workflow
from .state import AgentRuntimeState
from ..schemas import QueryRequest


def run_runtime_query(
    *,
    query: str,
    query_id: str | None = None,
    user_id: str | None = None,
    session_id: str | None = None,
    use_langgraph: bool = False,
) -> AgentRuntimeState:
    request = QueryRequest(
        query=query,
        query_id=query_id,
        user_id=user_id,
        session_id=session_id,
    )
    return run_agent_workflow(request, use_langgraph=use_langgraph)


def state_to_payload(state: AgentRuntimeState) -> dict[str, Any]:
    return {
        "analysis": state["analysis"].model_dump(),
        "retrieval_plan": state["retrieval_plan"].model_dump(),
        "selected_retrieval": state.get("selected_retrieval").model_dump() if state.get("selected_retrieval") else None,
        "evidence_bundle": state["evidence_bundle"].model_dump(),
        "generation_plan": state["generation_plan"].model_dump(),
        "candidate_answer": state["candidate_answer"].model_dump(),
        "verification": state["verification"].model_dump(),
        "final_answer": state["final_answer"].model_dump(),
        "trace": state["trace"].model_dump(),
        "errors": state.get("errors", []),
    }


def payload_to_user_response(payload: dict[str, Any]) -> dict[str, Any]:
    final_answer = payload["final_answer"]
    verification = payload["verification"]
    selected_retrieval = payload.get("selected_retrieval") or {}
    candidate_answer = payload.get("candidate_answer") or {}
    evidence_bundle = payload.get("evidence_bundle") or {}
    evidence_items = []
    for item in evidence_bundle.get("items", []):
        doc_id = item.get("doc_id")
        page_idx = item.get("page_idx")
        if doc_id is None or page_idx is None:
            continue
        evidence_items.append(
            {
                "doc_id": doc_id,
                "page_idx": page_idx,
                "label": f"{doc_id}:{int(page_idx):04d}",
                "source_run": item.get("source_run"),
                "preview_url": f"/page-image/{doc_id}/{int(page_idx)}",
            }
        )

    is_live = candidate_answer.get("source_artifact") == "live_generation" or selected_retrieval.get("run_name") == "bm25_live"
    return {
        "answer": final_answer["answer_text"],
        "grounded": final_answer["grounded"],
        "confidence": final_answer["confidence"],
        "strategy": final_answer.get("strategy"),
        "response_mode": "live" if is_live else "benchmark",
        "retrieval_run": selected_retrieval.get("run_name"),
        "evidence_pages": final_answer.get("evidence_pages", []),
        "evidence_items": evidence_items,
        "supported_claims": final_answer.get("supported_claims", []),
        "unsupported_claims": final_answer.get("unsupported_claims", []),
        "issues": verification.get("issues", []),
        "explanation": final_answer.get("explanation", ""),
    }
