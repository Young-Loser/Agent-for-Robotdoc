from __future__ import annotations

from pathlib import Path

from ..state import AgentRuntimeState, append_trace
from ...paths import get_project_root
from ...schemas import EvidenceBundle, EvidenceItem


def consolidate_evidence_node(state: AgentRuntimeState) -> AgentRuntimeState:
    selected = state.get("selected_retrieval")
    analysis = state.get("analysis")
    if selected is None:
        state["evidence_bundle"] = EvidenceBundle(summary="No retrieval result available.", evidence_status="missing")
        return append_trace(
            state,
            node="consolidate_evidence",
            status="empty",
            summary="No retrieval result available for evidence consolidation.",
        )

    root = get_project_root()
    prefer_same_doc = analysis is not None and analysis.needs_precise_grounding
    primary_doc_id = selected.top1_doc_id
    source_pages = selected.retrieved_pages
    if prefer_same_doc:
        same_doc_pages = [page for page in source_pages if page.doc_id == primary_doc_id]
        if same_doc_pages:
            source_pages = same_doc_pages
    items = []
    for page in source_pages[:3]:
        image_path = root / "data" / "pages" / page.doc_id / f"page_{page.page_idx:04d}.png"
        items.append(
            EvidenceItem(
                doc_id=page.doc_id,
                page_idx=page.page_idx,
                score=page.score,
                source_run=selected.run_name,
                image_path=str(image_path),
                note="Top retrieved evidence page.",
            )
        )

    summary = f"Selected {selected.run_name} with top page {selected.top1_doc_id}:{selected.top1_page_idx:04d}."
    if prefer_same_doc:
        summary += f" Evidence constrained to primary document {primary_doc_id}."
    state["evidence_bundle"] = EvidenceBundle(
        items=items,
        selected_run=selected.run_name,
        summary=summary,
        evidence_status="ready" if items else "empty",
    )
    return append_trace(
        state,
        node="consolidate_evidence",
        status="ok",
        summary=summary,
    )
