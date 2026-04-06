from __future__ import annotations

from ..state import AgentRuntimeState, append_error, append_trace
from ...schemas import RetrievalRunResult, RetrievedPageRecord
from ...services import RetrievalService


def retrieve_candidates_node(state: AgentRuntimeState) -> AgentRuntimeState:
    request = state["request"]
    plan = state["retrieval_plan"]
    service = RetrievalService()
    candidates: list[RetrievalRunResult] = []

    for run_name in plan.candidate_runs:
        try:
            result = service.find_query_result(run_name, query_id=request.query_id, query_en=request.query)
        except KeyError:
            continue

        candidates.append(
            RetrievalRunResult(
                run_name=result.run_name,
                query_id=result.query_id,
                query_type=result.query_type,
                query_en=result.query_en,
                gold_doc_id=result.gold_doc_id,
                gold_page_idx=result.gold_page_idx,
                top1_doc_id=result.top1_doc_id,
                top1_page_idx=result.top1_page_idx,
                top1_doc_hit=result.top1_doc_hit,
                top1_exact_hit=result.top1_exact_hit,
                top5_doc_hit=result.top5_doc_hit,
                top5_exact_hit=result.top5_exact_hit,
                retrieved_pages=[
                    RetrievedPageRecord(doc_id=page.doc_id, page_idx=page.page_idx, score=page.score)
                    for page in result.retrieved_pages
                ],
            )
        )

    if not candidates:
        live_result = service.search_live_bm25(request.query, topk=5)
        candidates = [
            RetrievalRunResult(
                run_name=live_result.run_name,
                query_id=request.query_id,
                query_type=state["analysis"].query_type,
                query_en=request.query,
                gold_doc_id=None,
                gold_page_idx=None,
                top1_doc_id=live_result.top1_doc_id,
                top1_page_idx=live_result.top1_page_idx,
                top1_doc_hit=False,
                top1_exact_hit=False,
                top5_doc_hit=False,
                top5_exact_hit=False,
                retrieved_pages=[
                    RetrievedPageRecord(doc_id=page.doc_id, page_idx=page.page_idx, score=page.score)
                    for page in live_result.retrieved_pages
                ],
            )
        ]
        append_error(state, "No benchmark artifact matched this query; fell back to live BM25 retrieval.")
        state["retrieval_candidates"] = candidates
        state["selected_retrieval"] = candidates[0]
        return append_trace(
            state,
            node="retrieve_candidates",
            status="fallback",
            summary=f"No benchmark artifact matched; used live BM25 fallback with top page {candidates[0].top1_doc_id}:{candidates[0].top1_page_idx:04d}.",
        )

    candidates.sort(
        key=lambda item: (
            item.top1_exact_hit,
            item.top5_exact_hit,
            item.top1_doc_hit,
            item.run_name == plan.primary_run,
        ),
        reverse=True,
    )
    state["retrieval_candidates"] = candidates
    state["selected_retrieval"] = candidates[0]
    return append_trace(
        state,
        node="retrieve_candidates",
        status="ok",
        summary=f"Retrieved {len(candidates)} candidate run results; selected {candidates[0].run_name}.",
    )
