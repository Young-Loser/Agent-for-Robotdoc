# Query Routing

## Purpose

Route an incoming robot-document question to the most appropriate retrieval strategy before generation starts.

## Use This Skill When

- a user asks a new question and the runtime must choose retrieval behavior
- the system needs to decide whether to prefer text-heavy retrieval, visual retrieval, or a mixed path
- a developer is reviewing why the runtime selected a certain retrieval plan

## Current Routing Policy

- `fact`
  Prefer `two_stage`
  Reason: OCR recall plus visual reranking works best for exact technical facts.

- `layout`
  Prefer `siglip_v1`
  Reason: workspace diagrams, interface drawings, and page-layout cues are strongly visual.

- `navigation`
  Prefer `bm25`
  Reason: section-like instructions and terms often align with OCR text.

- `semantic`
  Prefer `two_stage`
  Reason: mixed retrieval is the safest default when the question is open-ended but still document-grounded.

## What To Watch

- If the selected evidence spans multiple unrelated documents, lower confidence before generation.
- If the question is fact-like, keep evidence constrained to the primary document whenever possible.
- If no benchmark artifact matches the query, runtime should fall back to live retrieval instead of failing closed.

## Related Runtime Files

- `src/robotdoc_rag/agent/nodes/analyze.py`
- `src/robotdoc_rag/agent/nodes/plan_retrieval.py`
- `src/robotdoc_rag/services/retrieval_service.py`

## Recommended Developer Checks

1. Run the runtime smoke script with a benchmark fact query.
2. Run it with a layout query.
3. Run it with a custom query to confirm live fallback still respects the routing contract.
