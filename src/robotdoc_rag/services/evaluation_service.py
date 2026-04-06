from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from ..paths import get_project_root
from .generation_service import GenerationService
from .retrieval_service import RetrievalService


@dataclass(frozen=True)
class BaselineSnapshot:
    project_name: str
    documents: int
    pages: int
    pages_with_clean_text: int
    retrieval_best_run: str | None
    retrieval_metrics: dict[str, dict[str, float]]
    generation_summary: dict[str, Any]
    artifact_inventory: dict[str, str]


class EvaluationService:
    """High-level reporting service for baseline and evaluation artifacts."""

    def __init__(self, project_root: Path | None = None) -> None:
        self.project_root = project_root or get_project_root()
        self.retrieval_service = RetrievalService(self.project_root)
        self.generation_service = GenerationService(self.project_root)
        self.rebuild_summary_path = self.project_root / "outputs" / "data_preparation" / "data_rebuild_summary.json"
        self.retrieval_summary_path = self.project_root / "outputs" / "reports" / "retrieval_comparison_summary.json"
        self.baseline_snapshot_path = self.project_root / "outputs" / "reports" / "agent_foundation_baseline.json"

    def load_baseline_snapshot(self, path: Path | None = None) -> BaselineSnapshot:
        target = path or self.baseline_snapshot_path
        if not target.exists():
            raise FileNotFoundError(f"Missing baseline snapshot: {target}")
        payload = json.loads(target.read_text(encoding="utf-8"))
        return BaselineSnapshot(**payload)

    def build_baseline_snapshot(self) -> BaselineSnapshot:
        rebuild_summary = self._read_json(self.rebuild_summary_path)
        retrieval_summary = self._read_json(self.retrieval_summary_path)
        retrieval_metrics = retrieval_summary.get("run_metrics", {})
        retrieval_best_run = self._best_run_name(retrieval_metrics)
        generation_summary = self.generation_service.summarize_cases()
        artifact_inventory = {
            "rebuild_summary": str(self.rebuild_summary_path),
            "retrieval_summary": str(self.retrieval_summary_path),
            "generation_results": str(self.generation_service.default_multistrategy_file),
            "retrieval_comparison_csv": str(self.project_root / "outputs" / "reports" / "retrieval_comparison.csv"),
            "retrieval_best_by_query_csv": str(self.project_root / "outputs" / "reports" / "retrieval_best_by_query.csv"),
        }
        return BaselineSnapshot(
            project_name="robotdoc-agent",
            documents=int(rebuild_summary.get("documents", 0)),
            pages=int(rebuild_summary.get("pages", 0)),
            pages_with_clean_text=int(rebuild_summary.get("pages_with_clean_text", 0)),
            retrieval_best_run=retrieval_best_run,
            retrieval_metrics=retrieval_metrics,
            generation_summary=generation_summary,
            artifact_inventory=artifact_inventory,
        )

    def write_baseline_snapshot(self, path: Path | None = None) -> Path:
        target = path or self.baseline_snapshot_path
        target.parent.mkdir(parents=True, exist_ok=True)
        snapshot = self.build_baseline_snapshot()
        target.write_text(json.dumps(asdict(snapshot), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    def refresh_retrieval_comparison(self) -> int:
        cmd = [
            sys.executable,
            str(self.project_root / "scripts" / "evaluation" / "compare_retrieval_runs.py"),
        ]
        completed = subprocess.run(cmd, cwd=self.project_root)
        return completed.returncode

    @staticmethod
    def _read_json(path: Path) -> dict[str, Any]:
        if not path.exists():
            raise FileNotFoundError(f"Missing JSON artifact: {path}")
        with path.open("r", encoding="utf-8") as f:
            payload = json.load(f)
        if not isinstance(payload, dict):
            raise TypeError(f"Expected JSON object in {path}")
        return payload

    @staticmethod
    def _best_run_name(run_metrics: dict[str, dict[str, float]]) -> str | None:
        if not run_metrics:
            return None
        ranked = sorted(
            run_metrics.items(),
            key=lambda item: (
                item[1].get("top1_exact_acc", 0.0),
                item[1].get("top5_exact_recall", 0.0),
                item[1].get("top1_doc_acc", 0.0),
            ),
            reverse=True,
        )
        return ranked[0][0]
