# Evidence Grounding

## Purpose

Check whether an answer is actually supported by the retrieved page evidence.

## Use This Skill When

- the runtime has produced an answer and must decide how trustworthy it is
- a fact answer contains numeric values or standards references
- a multi-page answer looks plausible but may mix evidence from unrelated documents

## Grounding Rules

- Prefer claims that can be matched directly in OCR text for the selected evidence pages.
- For fact-style answers, numeric values should appear in evidence whenever possible.
- If evidence pages come from multiple documents, confidence must be reduced unless the answer truly depends on cross-document comparison.
- Live fallback retrieval should never be treated as highly trustworthy without further support checks.

## Current Runtime Signals

- `supported_claims`
- `unsupported_claims`
- `claim_support_map`
- `issues`
- `confidence`
- `grounded`

## Failure Patterns To Look For

- answer uses facts from the wrong product
- answer combines correct and incorrect pages
- answer is fluent but unsupported
- answer is partially supported, especially in long multi-line outputs

## Related Runtime Files

- `src/robotdoc_rag/agent/tools/evidence_tools.py`
- `src/robotdoc_rag/agent/nodes/verify.py`
- `src/robotdoc_rag/schemas/evidence.py`
- `src/robotdoc_rag/schemas/answer.py`
