# RobotDoc Skills

This directory stores repo-local skills for the `robotdoc-agent` system.

These skills are meant to make the runtime and the surrounding engineering workflow easier to understand and extend. They are lightweight by design, but they are still useful for:

- routing questions to the right retrieval path
- defining what grounded answers should look like
- debugging retrieval failures
- summarizing experiment state

## Skill Layout

Each skill may contain:

- `SKILL.md`
  The main description of when and how the skill should be used
- `references.md` or `checklist.md`
  Supporting notes for developers or agents
- `scripts/`
  Helper scripts that make the skill operational, not just descriptive

## Current Skills

### `query-routing`

Explains how the runtime should think about:

- `fact`
- `layout`
- `navigation`
- `semantic`

and how those categories map to retrieval behavior.

### `evidence-grounding`

Explains how answer claims should be checked against OCR-backed evidence.

### `retrieval-debug`

Includes a helper script for summarizing retrieval failures from exported CSV files.

### `experiment-report`

Includes a helper script for summarizing the current system and artifact state.

## Who This Is For

This directory is useful for:

- contributors trying to understand runtime behavior
- researchers extending the verification or routing logic
- developers who want a quick overview of the current agent-oriented utilities
