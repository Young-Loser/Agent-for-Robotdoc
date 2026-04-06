# Pipeline Overview

This document explains the reproducible pipeline side of `robotdoc-agent`.

If the browser demo and API are the application layer, the pipeline is the engineering layer that prepares data, trains retrievers, and produces comparable evaluation artifacts.

## Why The Pipeline Exists

The repository started from many stage-specific scripts. The pipeline entrypoint makes it easier to:

- rebuild page-level corpora from raw PDFs
- standardize intermediate outputs
- rerun experiments more consistently
- avoid manually chaining many scripts

## Entrypoint

Run from the repository root:

```bash
python run_pipeline.py --list
python run_pipeline.py data_rebuild
```

## Config

The default config lives in `configs/default.json`.

Current configured pipelines include:

- `data_rebuild`
  Render PDFs, run OCR, clean OCR text, and build the page index
- `retrieval_baseline`
  Run the BM25 retrieval baseline

## Core Stages

### 1. Data rebuild

Main scripts:

- `scripts/data_preparation/render_pdfs.py`
- `scripts/data_preparation/run_ocr_baseline.py`
- `scripts/data_preparation/clean_ocr_texts.py`
- `scripts/data_preparation/build_page_index.py`

Main outputs:

- `data/documents.csv`
- `data/manifest.csv`
- `data/ocr/page_texts.csv`
- `data/ocr/page_texts_clean.csv`
- `data/page_index.csv`
- `outputs/data_preparation/data_rebuild_summary.json`

### 2. Data curation

Main scripts:

- `scripts/data_curation/build_retriever_trainset_v4.py`
- `scripts/data_curation/build_large_retriever_trainset.py`
- `scripts/data_curation/build_vision_hard_negatives.py`

These scripts prepare training pairs and hard negatives for retrieval experiments.

### 3. Training

Main scripts:

- `scripts/training/train_dual_encoder.py`
- `scripts/training/train_siglip_retriever_v1.py`
- `scripts/training/train_siglip_retriever_v2.py`

### 4. Evaluation

Main scripts:

- `scripts/evaluation/eval_bm25.py`
- `scripts/evaluation/eval_siglip_retriever_v1.py`
- `scripts/evaluation/eval_siglip_retriever_v2.py`
- `scripts/evaluation/eval_two_stage_rerank.py`
- `scripts/evaluation/compare_retrieval_runs.py`
- `scripts/evaluation/analyze_retrieval_failures.py`

### 5. Generation

Main script:

- `scripts/generation/minimal_multimodal_generator.py`

## Typical Reproducibility Path

For someone new to the repository, the cleanest order is:

1. inspect `data/raw_pdfs/`
2. run `python run_pipeline.py data_rebuild`
3. inspect `data/page_index.csv`
4. run retrieval evaluation scripts
5. inspect `outputs/reports/retrieval_comparison_summary.json`
6. run or inspect generation outputs

## Relationship To The Agent Runtime

The pipeline and the agent runtime solve different problems:

- the pipeline produces artifacts and experiment outputs
- the agent runtime turns those artifacts into a usable QA application

The runtime depends heavily on:

- `data/page_index.csv`
- retrieval summaries and caches in `outputs/`
- generation artifacts in `outputs/generator_cases/`

## Current Limitations

- the configured pipeline is still small and intentionally lightweight
- some advanced experiments still depend on standalone scripts
- environment setup is not fully pinned yet
