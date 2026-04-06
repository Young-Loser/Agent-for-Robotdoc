# Agent Foundation Baseline

This document freezes the current `robotdoc-rag` baseline before the agent/runtime refactor starts.

## Why This Exists

The project is moving toward:

- a LangGraph-based runtime agent
- a repo-local skills layer
- service/tool abstractions above the current retriever, generation, and evaluation modules

Before those changes, we need a stable reference point for:

- current retrieval quality
- currently available project artifacts
- which scripts/results define the non-agent baseline

## Baseline Artifacts

Primary rebuild and retrieval artifacts:

- `outputs/data_preparation/data_rebuild_summary.json`
- `outputs/reports/retrieval_comparison_summary.json`
- `outputs/reports/retrieval_comparison.csv`
- `outputs/reports/retrieval_best_by_query.csv`
- `outputs/generator_cases/multistrategy_generator_results.json`

Machine-readable baseline snapshot:

- `outputs/reports/agent_foundation_baseline.json`

## Current Corpus Snapshot

From `outputs/data_preparation/data_rebuild_summary.json`:

- documents: `8`
- pages: `1205`
- pages with clean OCR text: `1195`

## Current Retrieval Snapshot

From `outputs/reports/retrieval_comparison_summary.json`:

- best current run: `two_stage`
- `BM25`: `top1_exact_acc = 0.2`, `top5_exact_recall = 0.6`
- `SigLIP v1`: `top1_exact_acc = 0.3`, `top5_exact_recall = 0.5`
- `SigLIP v2`: `top1_exact_acc = 0.2`, `top5_exact_recall = 0.2`
- `Two-stage`: `top1_exact_acc = 0.5`, `top5_exact_recall = 0.6`

## What Counts As The Frozen Baseline

Before runtime-agent changes, the baseline is defined by:

1. Existing training/evaluation scripts under `scripts/`
2. Existing outputs under `outputs/`
3. Existing shared modules under `src/robotdoc_rag/`

The next refactor stage should not replace those assets. It should wrap them behind runtime-facing services and later an agent graph.

## Immediate Refactor Goal

The first engineering goal is not to change retrieval quality. It is to create a stable runtime-facing layer for:

- retrieval access
- generation access
- evaluation/baseline reporting

That service layer becomes the contract for the future agent runtime.
