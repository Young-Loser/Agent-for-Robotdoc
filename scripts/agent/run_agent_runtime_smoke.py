from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from robotdoc_rag.agent import run_runtime_query, state_to_payload


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a smoke test for the formal agent runtime.")
    parser.add_argument("--query", default="degrees of freedom 7", help="User query text.")
    parser.add_argument("--query-id", default="q003", help="Optional benchmark query id.")
    parser.add_argument("--use-langgraph", action="store_true", help="Compile and run the LangGraph graph if installed.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    state = run_runtime_query(
        query=args.query,
        query_id=args.query_id,
        use_langgraph=args.use_langgraph,
    )
    payload = state_to_payload(state)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
