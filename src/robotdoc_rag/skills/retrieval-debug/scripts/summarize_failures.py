from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[5]
DEFAULT_INPUT = ROOT / "outputs" / "reports" / "siglip_v2_failures.csv"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Summarize retrieval failure cases.")
    parser.add_argument("--input-file", type=Path, default=DEFAULT_INPUT, help="Failure CSV to summarize.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    df = pd.read_csv(args.input_file)

    summary = {
        "input_file": str(args.input_file),
        "num_failures": int(len(df)),
        "by_query_type": {k: int(v) for k, v in df["query_type"].value_counts().to_dict().items()},
        "top1_doc_mistakes": {k: int(v) for k, v in df["top1_doc_id"].value_counts().head(5).to_dict().items()},
        "doc_hit_but_page_miss": int(((df["top1_doc_hit"]) & (~df["top1_exact_hit"])).sum()),
        "full_doc_miss": int((~df["top1_doc_hit"]).sum()),
    }

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
