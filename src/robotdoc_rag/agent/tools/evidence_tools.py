from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from ...paths import get_project_root
from ...schemas import EvidenceBundle


STOPWORDS = {
    "the",
    "a",
    "an",
    "is",
    "are",
    "was",
    "were",
    "for",
    "with",
    "and",
    "or",
    "of",
    "to",
    "in",
    "on",
    "from",
    "this",
    "that",
    "it",
}


@dataclass(frozen=True)
class ClaimCheck:
    claim: str
    supported: bool
    matched_pages: list[str]
    support_type: str


@dataclass(frozen=True)
class EvidenceVerificationReport:
    claim_checks: list[ClaimCheck]
    supported_claims: int
    unsupported_claims: int
    support_ratio: float


class EvidenceVerifier:
    def __init__(self, project_root: Path | None = None) -> None:
        self.project_root = project_root or get_project_root()
        self.page_index_path = self.project_root / "data" / "page_index.csv"
        self._page_index = None

    def verify_answer(self, answer_text: str, evidence_bundle: EvidenceBundle) -> EvidenceVerificationReport:
        claims = self._extract_claims(answer_text)
        evidence_text_by_page = self._load_evidence_texts(evidence_bundle)
        checks: list[ClaimCheck] = []

        for claim in claims:
            matched_pages: list[str] = []
            support_type = "none"
            for page_key, page_text in evidence_text_by_page.items():
                if self._claim_supported(claim, page_text):
                    matched_pages.append(page_key)

            if matched_pages:
                if re.search(r"\d", claim):
                    support_type = "numeric_or_exact"
                else:
                    support_type = "keyword_overlap"

            checks.append(
                ClaimCheck(
                    claim=claim,
                    supported=bool(matched_pages),
                    matched_pages=matched_pages,
                    support_type=support_type,
                )
            )

        supported_claims = sum(1 for check in checks if check.supported)
        unsupported_claims = sum(1 for check in checks if not check.supported)
        total = len(checks)
        support_ratio = supported_claims / total if total else 0.0
        return EvidenceVerificationReport(
            claim_checks=checks,
            supported_claims=supported_claims,
            unsupported_claims=unsupported_claims,
            support_ratio=support_ratio,
        )

    def _load_page_index(self) -> pd.DataFrame:
        if self._page_index is None:
            self._page_index = pd.read_csv(self.page_index_path)
        return self._page_index

    def _load_evidence_texts(self, evidence_bundle: EvidenceBundle) -> dict[str, str]:
        df = self._load_page_index()
        texts: dict[str, str] = {}
        for item in evidence_bundle.items:
            matched = df[(df["doc_id"] == item.doc_id) & (df["page_idx"] == item.page_idx)]
            if matched.empty:
                continue
            row = matched.iloc[0]
            page_key = f"{item.doc_id}:{int(item.page_idx):04d}"
            texts[page_key] = str(row.get("ocr_text_clean", "") or "")
        return texts

    def _extract_claims(self, answer_text: str) -> list[str]:
        answer = answer_text.strip()
        if not answer:
            return []

        claims: list[str] = []
        lines = [line.strip(" -\t") for line in answer.splitlines() if line.strip()]
        for line in lines:
            if len(line) < 3:
                continue
            claims.append(line)

        numeric_chunks = re.findall(r"[A-Za-z][A-Za-z0-9/()\- ]{0,40}\d+(?:\.\d+)?(?:\s*[A-Za-z/%\-]+)?", answer)
        claims.extend(chunk.strip() for chunk in numeric_chunks if chunk.strip())

        # Deduplicate while preserving order.
        seen = set()
        deduped = []
        for claim in claims:
            normalized = claim.lower()
            if normalized in seen:
                continue
            seen.add(normalized)
            deduped.append(claim)
        return deduped

    def _claim_supported(self, claim: str, page_text: str) -> bool:
        claim_low = claim.lower()
        page_low = page_text.lower()
        if not page_low.strip():
            return False
        if claim_low in page_low:
            return True

        numbers = re.findall(r"\d+(?:\.\d+)?", claim_low)
        if numbers and not all(number in page_low for number in numbers):
            return False

        keywords = [
            token
            for token in re.findall(r"[a-zA-Z][a-zA-Z0-9\-]+", claim_low)
            if token not in STOPWORDS and len(token) >= 4
        ]
        if not keywords:
            return False

        matched = sum(1 for token in keywords if token in page_low)
        threshold = max(1, min(len(keywords), 2))
        return matched >= threshold
