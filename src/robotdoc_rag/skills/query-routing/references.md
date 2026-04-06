# Routing References

Useful artifacts for understanding current routing quality:

- `outputs/reports/retrieval_comparison_summary.json`
- `outputs/reports/retrieval_best_by_query.csv`
- `outputs/reports/agent_foundation_baseline.json`

Current high-level takeaway:

- `two_stage` is the strongest general retrieval baseline
- `siglip_v1` is especially useful on layout-oriented queries
- live fallback currently uses BM25 and should be treated as lower-confidence retrieval
