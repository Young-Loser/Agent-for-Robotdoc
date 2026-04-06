# robotdoc-agent

`robotdoc-agent` is an open-source page-level multimodal document agent and multimodal QA project for robot manuals, datasheets, and other mixed-layout technical documents.

Instead of treating a PDF as plain OCR text, this repository keeps page images as first-class retrieval units. That design makes it easier to work with diagrams, tables, captions, and other layout-heavy evidence that standard OCR-first pipelines often lose.

The repository now supports both:

- an experimental page-level RAG pipeline for rebuild, training, evaluation, and generation
- a runnable agent application with CLI, FastAPI, and a browser demo

For compatibility, the internal Python package is still named `robotdoc_rag`.

## Highlights

- Page-level document rebuild from raw PDFs
- OCR extraction and cleaned page indexing
- Multiple retrieval paths: `BM25`, `SigLIP v1`, `SigLIP v2`, `two-stage rerank`
- Multi-page visual answer generation
- LangGraph-based agent runtime
- OCR-aware claim verification
- Repo-local skills for routing, grounding, debugging, and reporting
- Deployable API and demo interface

## Current Project Status

The repository already includes processed data and experiment artifacts for a small robot-document benchmark.

Current retrieval snapshot from `outputs/reports/retrieval_comparison_summary.json`:

- `BM25`: `top1_exact_acc = 0.2`
- `SigLIP v1`: `top1_exact_acc = 0.3`
- `SigLIP v2`: `top1_exact_acc = 0.2`
- `Two-stage`: `top1_exact_acc = 0.5`

At the moment, the strongest overall retrieval route is the two-stage pipeline.

## Repository Structure

- `apps/`
  User-facing entrypoints for the CLI and FastAPI demo
- `configs/`
  Pipeline configuration files
- `data/`
  Raw PDFs, rendered pages, OCR outputs, training sets, and evaluation assets
- `docs/`
  Runtime, deployment, and workflow documentation
- `outputs/`
  Reports, checkpoints, caches, and generation results
- `scripts/`
  Data preparation, curation, training, evaluation, and generation scripts
- `src/robotdoc_rag/`
  Shared Python modules, runtime code, services, schemas, and skills

## Architecture

The current project can be understood as four layers:

1. `RAG core`
   Data rebuild, training, evaluation, retrieval, and generation logic
2. `service layer`
   Stable runtime access to retrieval, generation, and evaluation artifacts
3. `agent runtime`
   Query analysis, retrieval planning, evidence consolidation, generation, verification, and response assembly
4. `repo-local skills`
   Reusable guidance and helper scripts for routing, grounding, debugging, and reporting

## Quickstart

If you only want to run the existing app and demo, you can start from the included data and artifacts.

### 1. Create an environment

Recommended: Python 3.10 or newer.

```bash
conda create -n robotrag python=3.10 -y
conda activate robotrag
```

### 2. Install dependencies

This repository does not yet ship a fully pinned lockfile, so install dependencies by use case.

Core runtime and demo:

```bash
pip install pandas rank-bm25 pillow torch transformers fastapi uvicorn pydantic langgraph
```

Data rebuild and OCR:

```bash
pip install pymupdf paddlex tqdm
```

Optional vision-retrieval experiments:

```bash
pip install colpali-engine
```

Optional helper used by live Qwen2.5-VL generation:

```bash
pip install qwen-vl-utils
```

### 3. Set `PYTHONPATH`

Run commands from the repository root:

```bash
cd /path/to/robotdoc-rag
export PYTHONPATH=$PWD/src
```

### 4. Run the demo API

```bash
uvicorn apps.api:app --host 127.0.0.1 --port 8000 --log-level info
```

Open:

```text
http://127.0.0.1:8000/
```

## Running The Application

### CLI

Pretty output:

```bash
python apps/cli.py "degrees of freedom 7" --query-id q003
```

JSON output:

```bash
python apps/cli.py "workspace diagram" --query-id q005 --output json
```

Live query:

```bash
python apps/cli.py "what is the estop output category" --output json
```

### API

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
  -d '{"query":"robot components","query_id":"q010"}'
```

## Common Workflows

### List available pipelines

```bash
python run_pipeline.py --list
```

### Rebuild data

```bash
python run_pipeline.py data_rebuild
```

### Build training data

```bash
python scripts/data_curation/build_retriever_trainset_v4.py
```

### Train retrievers

```bash
python scripts/training/train_dual_encoder.py --describe-only
python scripts/training/train_siglip_retriever_v2.py
```

### Evaluate retrieval

```bash
python scripts/evaluation/eval_bm25.py
python scripts/evaluation/eval_siglip_retriever_v1.py --force-reencode
python scripts/evaluation/eval_siglip_retriever_v2.py --force-reencode
python scripts/evaluation/eval_two_stage_rerank.py
python scripts/evaluation/compare_retrieval_runs.py
python scripts/evaluation/analyze_retrieval_failures.py
```

### Run generation

```bash
python scripts/generation/minimal_multimodal_generator.py --limit 3
```

### Run runtime smoke tests

```bash
python scripts/agent/run_agent_runtime_smoke.py
python scripts/agent/run_agent_runtime_smoke.py --query "workspace diagram" --query-id q005
python scripts/agent/run_agent_runtime_smoke.py --use-langgraph
```

## Demo And Deployment Notes

The current FastAPI app is suitable for local demos, internal sharing, and lightweight self-hosting.

It includes:

- `GET /health`
- `GET /`
- `GET /demo/examples`
- `GET /page-image/{doc_id}/{page_idx}`
- `POST /qa`
- `POST /qa/simple`

For deployment guidance, see:

- [English deployment guide](docs/deployment_en.md)
- [中文部署指南](docs/deployment_zh.md)

## Documentation

- [Agent runtime guide (EN)](docs/agent_runtime_en.md)
- [Agent runtime guide (ZH)](docs/agent_runtime_zh.md)
- [Pipeline overview](docs/pipeline_overview.md)
- [Agent foundation baseline](docs/agent_foundation_baseline.md)
- [Retriever training notes](docs/retriever_training.md)
- [Evaluation workflow](docs/evaluation_workflow.md)
- [Generation workflow](docs/generation_workflow.md)

## Skills

Repo-local skills live in:

- `src/robotdoc_rag/skills/query-routing/`
- `src/robotdoc_rag/skills/evidence-grounding/`
- `src/robotdoc_rag/skills/retrieval-debug/`
- `src/robotdoc_rag/skills/experiment-report/`

See the skill index here:

- [Skill README](src/robotdoc_rag/skills/README.md)

## Known Limitations

- Live fallback retrieval currently defaults to BM25
- Verification is stronger than before, but still heuristic
- Live generation can be slow on first model load
- Layout questions can still suffer from cross-document evidence contamination
- Dependency installation is not yet fully pinned across all workflows

## Suggested First Demo

If you want to evaluate the app quickly after cloning:

1. Start the API server
2. Open the browser demo
3. Try `degrees of freedom 7` with `query_id=q003`
4. Try `robot components` with `query_id=q010`
5. Try `what is the estop output category` with an empty `query_id`

## License And Release Notes

This repository is currently organized as an open project codebase and demo prototype. If you plan to publish it broadly, it is a good idea to add:

- a repository license
- a pinned environment file
- model and dataset provenance notes
- contribution guidelines
