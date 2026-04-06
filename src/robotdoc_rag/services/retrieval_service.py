from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from rank_bm25 import BM25Okapi

from ..paths import get_project_root


@dataclass(frozen=True)
class RetrievedPage:
    doc_id: str
    page_idx: int
    score: float


@dataclass(frozen=True)
class QueryRetrievalResult:
    run_name: str
    query_id: str
    query_type: str
    query_en: str
    gold_doc_id: str
    gold_page_idx: int
    top1_doc_id: str
    top1_page_idx: int
    top1_doc_hit: bool
    top1_exact_hit: bool
    top5_doc_hit: bool
    top5_exact_hit: bool
    retrieved_pages: list[RetrievedPage]
    raw_row: dict[str, Any]


class RetrievalService:
    """Stable runtime-facing access to retrieval artifacts and refresh commands."""

    RUN_ARTIFACTS = {
        "bm25": "outputs/bm25_eval_details.csv",
        "siglip_v1": "outputs/siglip_retriever_v1_eval_details.csv",
        "siglip_v2": "outputs/siglip_retriever_v2_eval_details.csv",
        "two_stage": "outputs/two_stage_rerank_eval_details.csv",
        "vision_smoke": "outputs/vision_smoke_details.csv",
    }

    REFRESH_COMMANDS = {
        "bm25": ["scripts/evaluation/eval_bm25.py"],
        "siglip_v1": ["scripts/evaluation/eval_siglip_retriever_v1.py"],
        "siglip_v2": ["scripts/evaluation/eval_siglip_retriever_v2.py"],
        "two_stage": ["scripts/evaluation/eval_two_stage_rerank.py"],
        "vision_smoke": ["scripts/evaluation/vision_retrieval_smoke.py"],
    }

    def __init__(self, project_root: Path | None = None) -> None:
        self.project_root = project_root or get_project_root()
        self._bm25_frame: pd.DataFrame | None = None
        self._bm25_index: BM25Okapi | None = None

    def artifact_path(self, run_name: str) -> Path:
        if run_name not in self.RUN_ARTIFACTS:
            raise KeyError(f"Unknown retrieval run: {run_name}")
        return self.project_root / self.RUN_ARTIFACTS[run_name]

    def list_available_runs(self) -> list[str]:
        return [
            run_name
            for run_name in self.RUN_ARTIFACTS
            if self.artifact_path(run_name).exists()
        ]

    def load_run_frame(self, run_name: str) -> pd.DataFrame:
        path = self.artifact_path(run_name)
        if not path.exists():
            raise FileNotFoundError(f"Missing retrieval artifact: {path}")
        return pd.read_csv(path)

    def get_query_result(self, run_name: str, query_id: str) -> QueryRetrievalResult:
        df = self.load_run_frame(run_name)
        matched = df[df["query_id"] == query_id]
        if matched.empty:
            raise KeyError(f"Query id not found in {run_name}: {query_id}")
        row = matched.iloc[0]
        return self._row_to_result(run_name, row.to_dict())

    def find_query_result(
        self,
        run_name: str,
        *,
        query_id: str | None = None,
        query_en: str | None = None,
    ) -> QueryRetrievalResult:
        df = self.load_run_frame(run_name)
        matched = df
        if query_id:
            matched = matched[matched["query_id"] == query_id]
        if query_en:
            matched = matched[matched["query_en"] == query_en]
        if matched.empty:
            details = {"run_name": run_name, "query_id": query_id, "query_en": query_en}
            raise KeyError(f"No retrieval result matched query lookup: {details}")
        row = matched.iloc[0]
        return self._row_to_result(run_name, row.to_dict())

    def load_run_results(self, run_name: str) -> list[QueryRetrievalResult]:
        df = self.load_run_frame(run_name)
        return [self._row_to_result(run_name, row) for row in df.to_dict(orient="records")]

    def summarize_run(self, run_name: str) -> dict[str, float | int]:
        df = self.load_run_frame(run_name)
        return {
            "num_queries": int(len(df)),
            "top1_exact_acc": float(df["top1_exact_hit"].mean()) if len(df) else 0.0,
            "top5_exact_recall": float(df["top5_exact_hit"].mean()) if len(df) else 0.0,
            "top1_doc_acc": float(df["top1_doc_hit"].mean()) if len(df) else 0.0,
            "top5_doc_recall": float(df["top5_doc_hit"].mean()) if len(df) else 0.0,
        }

    def refresh_run(self, run_name: str, extra_args: list[str] | None = None) -> int:
        if run_name not in self.REFRESH_COMMANDS:
            raise KeyError(f"Unknown retrieval run: {run_name}")
        cmd = [sys.executable, str(self.project_root / self.REFRESH_COMMANDS[run_name][0])]
        if extra_args:
            cmd.extend(extra_args)
        completed = subprocess.run(cmd, cwd=self.project_root)
        return completed.returncode

    def search_live_bm25(self, query: str, *, topk: int = 5) -> QueryRetrievalResult:
        df_docs, bm25 = self._get_bm25_index()
        q_tokens = self._tokenize(query)
        scores = bm25.get_scores(q_tokens)

        tmp = df_docs.copy()
        tmp["score"] = scores
        tmp = tmp.sort_values("score", ascending=False).head(topk).reset_index(drop=True)
        top1 = tmp.iloc[0]

        retrieved_pages = [
            RetrievedPage(
                doc_id=str(row.doc_id),
                page_idx=int(row.page_idx),
                score=float(row.score),
            )
            for row in tmp.itertuples(index=False)
        ]

        return QueryRetrievalResult(
            run_name="bm25_live",
            query_id="live_query",
            query_type="unknown",
            query_en=query,
            gold_doc_id="",
            gold_page_idx=-1,
            top1_doc_id=str(top1["doc_id"]),
            top1_page_idx=int(top1["page_idx"]),
            top1_doc_hit=False,
            top1_exact_hit=False,
            top5_doc_hit=False,
            top5_exact_hit=False,
            retrieved_pages=retrieved_pages,
            raw_row={"live_query": True},
        )

    def _row_to_result(self, run_name: str, row: dict[str, Any]) -> QueryRetrievalResult:
        doc_ids = self._load_json_list(row.get("retrieved_doc_ids"))
        page_idxs = self._load_json_list(row.get("retrieved_page_idxs"))
        scores = self._load_json_list(row.get("retrieved_scores"))
        retrieved_pages = []
        for doc_id, page_idx, score in zip(doc_ids, page_idxs, scores):
            retrieved_pages.append(
                RetrievedPage(
                    doc_id=str(doc_id),
                    page_idx=int(page_idx),
                    score=float(score),
                )
            )
        return QueryRetrievalResult(
            run_name=run_name,
            query_id=str(row["query_id"]),
            query_type=str(row["query_type"]),
            query_en=str(row["query_en"]),
            gold_doc_id=str(row["gold_doc_id"]),
            gold_page_idx=int(row["gold_page_idx"]),
            top1_doc_id=str(row["top1_doc_id"]),
            top1_page_idx=int(row["top1_page_idx"]),
            top1_doc_hit=bool(row["top1_doc_hit"]),
            top1_exact_hit=bool(row["top1_exact_hit"]),
            top5_doc_hit=bool(row["top5_doc_hit"]),
            top5_exact_hit=bool(row["top5_exact_hit"]),
            retrieved_pages=retrieved_pages,
            raw_row=row,
        )

    @staticmethod
    def _load_json_list(value: Any) -> list[Any]:
        if isinstance(value, list):
            return value
        if value is None:
            return []
        if isinstance(value, float) and pd.isna(value):
            return []
        try:
            return json.loads(value)
        except Exception:
            return []

    def _get_bm25_index(self) -> tuple[pd.DataFrame, BM25Okapi]:
        if self._bm25_frame is not None and self._bm25_index is not None:
            return self._bm25_frame, self._bm25_index

        doc_file = self.project_root / "data" / "ocr" / "page_texts_clean.csv"
        if not doc_file.exists():
            raise FileNotFoundError(f"Missing OCR clean text file for BM25 live retrieval: {doc_file}")

        df_docs = pd.read_csv(doc_file)
        df_docs = df_docs[df_docs["ocr_text_clean"].fillna("").str.len() > 0].reset_index(drop=True)
        corpus = df_docs["ocr_text_clean"].fillna("").tolist()
        tokenized = [self._tokenize(text) for text in corpus]
        self._bm25_frame = df_docs
        self._bm25_index = BM25Okapi(tokenized)
        return self._bm25_frame, self._bm25_index

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        if not isinstance(text, str):
            return []
        return re.findall(r"[a-zA-Z0-9]+", text.lower())
