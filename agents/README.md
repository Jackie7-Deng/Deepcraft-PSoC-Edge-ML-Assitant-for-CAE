# Multi-Agent Investigation Subsystem

This directory defines a lightweight, optional multi-agent workflow for complex PSoC Edge + DEEPCRAFT investigations. It follows the same principle used by mature agent systems: keep a single orchestrator responsible for scope and safety, then delegate narrow evidence tasks to source specialists.

## When To Use

Use multi-agent mode when at least one condition is true:

- The user selected two or more sources, such as local + Community + Case.
- The answer is customer-facing or high risk.
- One source may block on human login while other sources can continue.
- Evidence must be compared across official docs, field experience, and inference.
- The result may become a report or knowledge backfill candidate.

For a simple local lookup or one known file, a single main agent is enough.

## Runtime Roles

- `orchestrator.md`: owns intake, source selection, trace/session IDs, dispatch, interrupts, and final synthesis.
- `knowledge-agent.md`: local-only evidence from `knowledge/`, `docs/`, `ingest/html/`, source files, and RAG tools.
- `community-agent.md`: public Community/KBA evidence through Edge CDP browser tools.
- `case-agent.md`: Dynamics Case evidence through Edge CDP browser tools.
- `jira-agent.md`: future Jira evidence through Edge CDP browser tools or Jira APIs.
- `internal-docs-agent.md`: future Confluence/internal-doc evidence.
- `evidence-arbitrator.md`: cross-source consistency, confidence, and inference boundaries.

## Shared Handoff Contract

Every specialist returns the same shape:

```text
source:
status: ok | blocked | partial | error
trace_id:
session_id:
queries_used:
selected_targets:
evidence_items:
  - title_or_id:
    url_or_path:
    verbatim_quote:
    relevance:
    limitation:
    evidence_tier:
diagnostics:
  stop_reason:
  elapsed_ms:
  blocked_code:
  pagination:
open_items:
```

## Dispatch Policy

1. The orchestrator always runs local knowledge first.
2. Independent authorized sources may run in parallel.
3. If a source needs another source's key, run serially. Example: Case mentions a Jira issue key, then Jira follows.
4. If Case login blocks, pause only the Case branch and ask the user to log in through the Edge CDP 9222 browser; continue or preserve other branches.
5. If a source returns `MCP_BLOCKED`, do not replace it with model memory. Keep the gap in the final answer.
6. Use the same `trace_id` and `session_id` across all source agents.

## Human Interrupts

Interrupts are allowed and should be explicit:

- `case_login_required`: user must log in to Dynamics Case in Edge CDP 9222.
- `source_selection_required`: user must authorize private sources.
- `report_confirmation_required`: user must confirm report persistence.
- `backfill_confirmation_required`: user must confirm curated knowledge edits.

An interrupt pauses only the blocked branch, not the entire investigation.

## Final Synthesis

The orchestrator sends all specialist outputs to `evidence-arbitrator.md`, then produces:

- answerable facts
- field-experience findings
- conflicts
- missing information
- `【inference】` boundaries
- recommended customer-facing response
- whether to ask for report/backfill confirmation
