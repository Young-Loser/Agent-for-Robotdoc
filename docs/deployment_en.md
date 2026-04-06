# Deployment Guide

## Scope

This guide explains how to run and deploy the current `robotdoc-agent` application for local demos, internal sharing, or lightweight self-hosting.

The current application exposes:

- a CLI
- a FastAPI backend
- a browser demo

It is best suited for research demos and prototype deployments rather than high-scale production traffic.

## 1. Environment

Recommended runtime:

- Linux
- Python 3.10+
- CUDA-capable GPU for live multimodal generation

CPU-only execution is possible for some workflows, but live generation will be much slower.

## 2. Install Dependencies

Create an environment:

```bash
conda create -n robotrag python=3.10 -y
conda activate robotrag
```

Install runtime dependencies:

```bash
pip install pandas rank-bm25 pillow torch transformers fastapi uvicorn pydantic langgraph qwen-vl-utils
```

If you also want the full rebuild pipeline:

```bash
pip install pymupdf paddlex tqdm
```

If you want the optional vision-retrieval scripts:

```bash
pip install colpali-engine
```

## 3. Repository Setup

From the repository root:

```bash
cd /path/to/robotdoc-agent
export PYTHONPATH=$PWD/src
```

The current demo can run directly from the included data and cached outputs.

## 4. Run The API

```bash
uvicorn apps.api:app --host 0.0.0.0 --port 8000 --log-level info
```

Local browser demo:

```text
http://127.0.0.1:8000/
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

## 5. API Endpoints

### `GET /health`

Basic health check.

### `GET /`

Interactive browser demo.

### `GET /demo/examples`

Returns built-in example queries for the demo UI.

### `GET /page-image/{doc_id}/{page_idx}`

Returns a rendered page image for evidence preview.

### `POST /qa`

Returns the full debug payload from the runtime.

Example:

```bash
curl -X POST http://127.0.0.1:8000/qa \
  -H "Content-Type: application/json" \
  -d '{"query":"degrees of freedom 7","query_id":"q003"}'
```

### `POST /qa/simple`

Returns the simplified user-facing response.

Example:

```bash
curl -X POST http://127.0.0.1:8000/qa/simple \
  -H "Content-Type: application/json" \
  -d '{"query":"robot components","query_id":"q010"}'
```

## 6. Deployment Recommendations

For a lightweight internal deployment:

- run `uvicorn` directly on a GPU-enabled machine
- keep the repository data and outputs on local disk
- use the existing browser demo as the main UI

For a more polished setup:

- place FastAPI behind `nginx`
- use `systemd` or a process manager to keep `uvicorn` alive
- serve on an internal hostname
- persist logs separately from the repo

## 7. Example Production-Like Start Command

```bash
uvicorn apps.api:app --host 0.0.0.0 --port 8000 --workers 1
```

Use a single worker if the GPU model is loaded in-process and memory is limited.

## 8. Verification Checklist

After deployment:

1. Confirm `/health` returns `{"status":"ok"}`
2. Open `/` in a browser
3. Run a benchmark query with a matching `query_id`
4. Run a live query with an empty `query_id`
5. Confirm page-image previews render correctly

## 9. Known Limitations

- first live generation can take time because the model must load
- verification is heuristic, not a formal proof system
- live fallback retrieval is still BM25-based
- the repository does not yet provide a fully pinned lockfile

## 10. Suggested Future Hardening

- add a pinned `requirements.txt` or `environment.yml`
- add structured logging
- add request rate limiting
- add authentication if exposed outside a trusted network
- cache more live-generation results
