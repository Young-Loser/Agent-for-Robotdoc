# Retrieval Debug

## Purpose

Diagnose why a retrieval path failed and identify whether the issue is due to wrong document selection, wrong page selection, or noisy candidates.

## Use This Skill When

- retrieval metrics regress
- a query is answered incorrectly despite strong generation behavior
- a developer wants to inspect common failure modes by query type

## Debug Questions

- Did the retriever miss the correct document entirely?
- Did it hit the correct document but wrong page?
- Are top candidates dominated by a single wrong document?
- Is the failure concentrated in `fact`, `layout`, `navigation`, or `semantic` questions?

## Key Files

- `outputs/reports/siglip_v2_failures.csv`
- `outputs/reports/retrieval_comparison.csv`
- `outputs/reports/retrieval_best_by_query.csv`

## Helper Script

Run:

```bash
export PYTHONPATH=$PWD/src
python src/robotdoc_rag/skills/retrieval-debug/scripts/summarize_failures.py
```

This prints:

- failure count by query type
- top mistaken documents
- how often the correct document was found but the exact page was missed
