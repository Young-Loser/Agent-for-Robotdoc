# Experiment Report

## Purpose

Build a concise report of the current project state for debugging, demos, or progress reviews.

## Use This Skill When

- you need a quick summary of the best retrieval route
- you want a machine-readable snapshot plus a human-readable report
- you are preparing a presentation or checkpoint update

## Report Sources

- `outputs/reports/agent_foundation_baseline.json`
- `outputs/reports/retrieval_comparison_summary.json`
- `outputs/generator_cases/multistrategy_generator_results.json`

## Helper Script

Run:

```bash
export PYTHONPATH=$PWD/src
python src/robotdoc_rag/skills/experiment-report/scripts/build_report.py
```

This produces a compact JSON report with:

- corpus snapshot
- current best retrieval run
- available retrieval metrics
- generation strategy summary
