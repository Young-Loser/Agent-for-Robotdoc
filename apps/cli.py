from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from robotdoc_rag.agent import run_runtime_query, state_to_payload


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Formal CLI entrypoint for the robotdoc-agent runtime.")
    parser.add_argument("query", help="User question.")
    parser.add_argument("--query-id", default=None, help="Optional benchmark query id.")
    parser.add_argument("--user-id", default=None, help="Optional user identifier.")
    parser.add_argument("--session-id", default=None, help="Optional session identifier.")
    parser.add_argument("--use-langgraph", action="store_true", help="Use the compiled LangGraph runtime.")
    parser.add_argument(
        "--output",
        choices=["pretty", "json"],
        default="pretty",
        help="Choose pretty terminal output or raw JSON.",
    )
    return parser


def render_pretty(payload: dict) -> str:
    final_answer = payload["final_answer"]
    verification = payload["verification"]
    lines = [
        "Answer",
        final_answer["answer_text"],
        "",
        f"Strategy: {final_answer.get('strategy')}",
        f"Grounded: {final_answer.get('grounded')}",
        f"Confidence: {final_answer.get('confidence')}",
        "",
        "Evidence",
        ", ".join(final_answer.get("evidence_pages", [])) or "(none)",
    ]

    supported_claims = final_answer.get("supported_claims", [])
    unsupported_claims = final_answer.get("unsupported_claims", [])
    if supported_claims:
        lines.extend(["", "Supported Claims"])
        lines.extend(f"- {claim}" for claim in supported_claims)
    if unsupported_claims:
        lines.extend(["", "Unsupported Claims"])
        lines.extend(f"- {claim}" for claim in unsupported_claims)
    if verification.get("issues"):
        lines.extend(["", "Issues"])
        lines.extend(f"- {issue}" for issue in verification["issues"])
    return "\n".join(lines)


def main() -> None:
    args = build_parser().parse_args()
    state = run_runtime_query(
        query=args.query,
        query_id=args.query_id,
        user_id=args.user_id,
        session_id=args.session_id,
        use_langgraph=args.use_langgraph,
    )
    payload = state_to_payload(state)

    if args.output == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    print(render_pretty(payload))


if __name__ == "__main__":
    main()
