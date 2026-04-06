from __future__ import annotations

import re

from ..state import AgentRuntimeState, append_trace
from ..tools import EvidenceVerifier
from ...schemas import VerificationResult


def verify_answer_node(state: AgentRuntimeState) -> AgentRuntimeState:
    analysis = state["analysis"]
    selected = state.get("selected_retrieval")
    candidate = state["candidate_answer"]
    evidence = state["evidence_bundle"]
    issues: list[str] = []
    verifier = EvidenceVerifier()
    claim_report = verifier.verify_answer(candidate.answer_text, evidence)
    supported_claims = [check.claim for check in claim_report.claim_checks if check.supported]
    unsupported_claims = [check.claim for check in claim_report.claim_checks if not check.supported]
    claim_support_map = {check.claim: check.matched_pages for check in claim_report.claim_checks if check.matched_pages}

    if selected is None:
        verification = VerificationResult(
            grounded=False,
            confidence=0.1,
            verdict="No retrieval evidence was available.",
            issues=["missing_retrieval"],
            supported_claims=supported_claims,
            unsupported_claims=unsupported_claims,
            claim_support_map=claim_support_map,
        )
    else:
        grounded = bool(selected.top5_doc_hit)
        confidence = 0.65 if grounded else 0.25
        evidence_doc_ids = {item.doc_id for item in evidence.items}
        if len(evidence_doc_ids) > 1:
            issues.append("cross_document_evidence_noise")
            confidence -= 0.2
        if analysis.needs_precise_grounding and not selected.top1_exact_hit:
            issues.append("top1_not_exact")
            confidence -= 0.2
        if analysis.query_type == "fact" and not re.search(r"\d", candidate.answer_text):
            issues.append("fact_answer_without_numeric_signal")
            confidence -= 0.15
        if analysis.needs_precise_grounding and evidence.items and any(item.doc_id != selected.top1_doc_id for item in evidence.items):
            issues.append("primary_doc_not_preserved")
            confidence -= 0.15
        if "No cached generation case matched" in candidate.answer_text:
            issues.append("fallback_answer")
            confidence -= 0.15
        if selected.run_name == "bm25_live":
            issues.append("live_bm25_unverified")
            confidence -= 0.15
        if claim_report.unsupported_claims > 0:
            issues.append("unsupported_answer_claims")
            confidence -= min(0.25, 0.1 * claim_report.unsupported_claims)
        if claim_report.supported_claims > 0:
            confidence += min(0.15, 0.05 * claim_report.supported_claims)
        if claim_report.support_ratio < 0.5 and claim_report.claim_checks:
            grounded = False
        if claim_report.support_ratio >= 0.75 and selected.run_name != "bm25_live":
            grounded = grounded or True

        verification = VerificationResult(
            grounded=grounded,
            confidence=max(0.0, min(1.0, confidence)),
            verdict="Answer is supported by retrieved evidence." if grounded else "Answer grounding is weak.",
            issues=issues,
            supported_claims=supported_claims,
            unsupported_claims=unsupported_claims,
            claim_support_map=claim_support_map,
        )

    state["verification"] = verification
    return append_trace(
        state,
        node="verify_answer",
        status="ok",
        summary=f"Verification grounded={verification.grounded} confidence={verification.confidence:.2f}.",
    )
