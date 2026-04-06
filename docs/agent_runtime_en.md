# Agent Runtime

## Overview

This document explains the runtime application layer in `robotdoc-agent`.

The runtime sits on top of the existing multimodal RAG pipeline and turns the repository into a usable agentic QA application with:

- a structured workflow for question answering
- artifact-backed retrieval and generation for benchmark queries
- live fallback retrieval and live multimodal generation for new queries
- OCR-aware claim verification
- a CLI, FastAPI service, and browser demo

If you are looking for deployment steps, see [deployment_en.md](deployment_en.md).

Public project name: `robotdoc-agent`
Internal Python package name: `robotdoc_rag`

## Architecture

The current system can be understood as four layers.

### 1. RAG Core

This is the original project foundation:

- PDF rendering
- OCR extraction and cleaning
- page-level retrieval
- visual reranking
- multimodal answer generation
- retrieval and generation evaluation

Key locations:

- `scripts/data_preparation/`
- `scripts/training/`
- `scripts/evaluation/`
- `scripts/generation/`
- `src/robotdoc_rag/retriever.py`

### 2. Service Layer

The service layer exposes runtime-facing access to the current project capabilities:

- `src/robotdoc_rag/services/retrieval_service.py`
- `src/robotdoc_rag/services/generation_service.py`
- `src/robotdoc_rag/services/evaluation_service.py`

This layer makes the agent runtime less dependent on raw CSV, JSON, or script entrypoints.

### 3. Agent Runtime

The formal runtime lives in:

- `src/robotdoc_rag/agent/`

Important files:

- `src/robotdoc_rag/agent/graph.py`
- `src/robotdoc_rag/agent/runtime.py`
- `src/robotdoc_rag/agent/state.py`
- `src/robotdoc_rag/agent/nodes/`
- `src/robotdoc_rag/agent/tools/evidence_tools.py`

### 4. Repo-Local Skills

The skill layer stores reusable guidance and helper utilities:

- `src/robotdoc_rag/skills/query-routing/`
- `src/robotdoc_rag/skills/evidence-grounding/`
- `src/robotdoc_rag/skills/retrieval-debug/`
- `src/robotdoc_rag/skills/experiment-report/`

## Runtime Flow

The current graph executes these stages:

1. `analyze_query`
   Classify the incoming question as `fact`, `layout`, `navigation`, or `semantic`.

2. `plan_retrieval`
   Decide which retrieval path should be preferred.

3. `retrieve_candidates`
   Read benchmark-backed retrieval artifacts when available, or fall back to live BM25 retrieval for unseen queries.

4. `consolidate_evidence`
   Select the evidence pages that should be passed into generation and verification.

5. `plan_generation`
   Choose a generation strategy, for example `single_page` or `multi_image_joint`.

6. `generate_answer`
   Reuse cached generation results when possible, or run live multimodal generation when the query is new.

7. `verify_answer`
   Check answer claims against OCR-cleaned text from the selected evidence pages.

8. `assemble_final_response`
   Build the final answer object with groundedness, confidence, evidence pages, and claim support details.

## Runtime Behavior

### Retrieval

The runtime currently prefers:

- `two_stage` for fact and many semantic queries
- `siglip_v1` for layout-heavy queries
- `bm25` for text/navigation-style cases

If no benchmark artifact matches the query, the runtime falls back to live BM25 retrieval.

### Generation

The runtime currently supports two modes:

- cached generation reuse from existing experiment outputs
- live multimodal generation using Qwen2.5-VL for unseen queries

### Verification

The runtime now performs OCR-aware, claim-level evidence checks.

Current verification output includes:

- `supported_claims`
- `unsupported_claims`
- `claim_support_map`
- `issues`
- `confidence`
- `grounded`

This is especially important for:

- fact questions
- long multi-page answers
- live fallback retrieval
- cross-document evidence contamination

## Skills

The current repo-local skills are:

### Query Routing

Defines routing intent and preferred retrieval behavior.

### Evidence Grounding

Defines how answer claims should be checked against evidence pages.

### Retrieval Debug

Provides a helper script for summarizing retrieval failures.

### Experiment Report

Provides a helper script for summarizing the overall system state.

## Entrypoints

### 1. Smoke Test Script

Use this for full debug output during development:

```bash
export PYTHONPATH=$PWD/src
python scripts/agent/run_agent_runtime_smoke.py
python scripts/agent/run_agent_runtime_smoke.py --query "workspace diagram" --query-id q005
python scripts/agent/run_agent_runtime_smoke.py --use-langgraph
```

### 2. Formal CLI

Pretty output:

```bash
export PYTHONPATH=$PWD/src
python apps/cli.py "degrees of freedom 7" --query-id q003
```

JSON output:

```bash
export PYTHONPATH=$PWD/src
python apps/cli.py "what is the safety rating" --query-id custom001 --output json
```

### 3. FastAPI

Start the server:

```bash
export PYTHONPATH=$PWD/src
uvicorn apps.api:app --host 127.0.0.1 --port 8000 --log-level info
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

Full debug payload:

```bash
curl -X POST http://127.0.0.1:8000/qa \
  -H "Content-Type: application/json" \
  -d '{"query":"degrees of freedom 7","query_id":"q003"}'
```

Simplified user-facing payload:

```bash
curl -X POST http://127.0.0.1:8000/qa/simple \
  -H "Content-Type: application/json" \
  -d '{"query":"degrees of freedom 7","query_id":"q003"}'
```

### 4. Browser Demo

After the API server starts, open:

```text
http://127.0.0.1:8000/
```

The demo calls `/qa/simple` and shows:

- answer
- groundedness
- confidence
- evidence pages
- supported claims
- unsupported claims
- issues
- evidence page previews
- benchmark vs live usage cues
- recent query history in the browser

## How To Validate

Recommended validation sequence:

1. Run the CLI on a benchmark fact query.

```bash
export PYTHONPATH=$PWD/src
python apps/cli.py "degrees of freedom 7" --query-id q003
```

2. Run the CLI on a benchmark layout query.

```bash
export PYTHONPATH=$PWD/src
python apps/cli.py "workspace diagram" --query-id q005 --output json
```

3. Run the CLI on an unseen query to validate live retrieval and live generation.

```bash
export PYTHONPATH=$PWD/src
python apps/cli.py "what is the safety rating" --query-id custom001 --output json
```

4. Start the API server and call `/qa/simple`.

```bash
curl -X POST http://127.0.0.1:8000/qa/simple \
  -H "Content-Type: application/json" \
  -d '{"query":"robot components","query_id":"q010"}'
```

5. Open the browser demo and test:

- a benchmark query with a matching `query_id`
- a live query with an empty `query_id`
- evidence image previews

## Current Limitations

- live fallback retrieval currently defaults to BM25
- verification is stronger than before, but still heuristic
- live generation can be slow on the first model load
- `/qa` returns a full debug payload, while `/qa/simple` is the cleaner user-facing endpoint
- layout questions can still suffer from cross-document evidence contamination
- dependency installation is not fully pinned yet

## Recommended Open-Source Usage

If you are new to this repository, the easiest adoption path is:

1. use the included artifacts and launch the demo
2. test benchmark queries first
3. test one or two live queries with an empty `query_id`
4. inspect `src/robotdoc_rag/services/` and `src/robotdoc_rag/agent/` if you want to extend runtime behavior

## Current Project State

At this stage, the project already has:

- a rebuildable multimodal RAG pipeline
- shared services
- formal schemas
- a LangGraph runtime
- claim-level verification
- repo-local skills
- a CLI
- an API
- a browser demo

In other words, this is already a usable agentic RAG prototype.

## Suggested Extension Points

The most practical places to extend the runtime are:

- `retrieval_service.py`
  Add stronger live fallback retrieval
- `generation_service.py`
  Add caching or alternative generators
- `agent/nodes/verify.py`
  Improve grounding heuristics
- `apps/api.py`
  Replace the demo with a custom frontend
