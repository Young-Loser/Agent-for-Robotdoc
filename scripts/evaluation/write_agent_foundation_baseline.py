from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from robotdoc_rag.services import EvaluationService


def main() -> None:
    service = EvaluationService(ROOT)
    target = service.write_baseline_snapshot()
    print(f"Saved baseline snapshot to: {target}")


if __name__ == "__main__":
    main()
