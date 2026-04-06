from __future__ import annotations

import argparse
import json
from pathlib import Path

from robotdoc_rag.services import EvaluationService


ROOT = Path(__file__).resolve().parents[5]
DEFAULT_OUTPUT = ROOT / "outputs" / "reports" / "agent_runtime_report.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build a compact experiment/runtime report.")
    parser.add_argument("--output-file", type=Path, default=DEFAULT_OUTPUT, help="Output JSON report path.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    service = EvaluationService(ROOT)
    snapshot = service.build_baseline_snapshot()
    payload = {
        "project_name": snapshot.project_name,
        "documents": snapshot.documents,
        "pages": snapshot.pages,
        "pages_with_clean_text": snapshot.pages_with_clean_text,
        "retrieval_best_run": snapshot.retrieval_best_run,
        "retrieval_metrics": snapshot.retrieval_metrics,
        "generation_summary": snapshot.generation_summary,
        "artifact_inventory": snapshot.artifact_inventory,
    }
    args.output_file.parent.mkdir(parents=True, exist_ok=True)
    args.output_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
