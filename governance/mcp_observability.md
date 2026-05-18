# MCP Observability

## 每条回归必须落盘的字段

- `trace_id`
- `span_id`
- `session_id`
- `case_id`
- `mode`
- `query`
- `elapsed_ms`
- `stop_reason`
- `result_count`
- `result_quality_score`
- `queries_tried`
- `top_titles`
- `error`

## Stop Reason 约定

- `results_found`
- `empty_results`
- `query_errors_only`
- `runner_exception`
- `mcp_blocked`
- `time_budget`
- `stale_queries`
- `stale_variants`
- `quality_budget`

## Tool Trace Events

Browser-backed MCP tools append compact span events to:

- `governance/mcp_trace_events.jsonl`

Each event includes:

- `timestamp_utc`
- `event_type`: `span_start` / `span_end`
- `tool_name`
- `trace_id`
- `span_id`
- `parent_span_id`
- `status`
- `elapsed_ms`
- compact `metadata`

Use the same `trace_id` across health check, search, read, summarize, report confirmation, and backfill to evaluate one investigation trajectory.

## Trajectory Evaluation

Run:

```powershell
python scripts\evaluate_mcp_trajectory.py --json
```

Rules live in:

- `governance/mcp_tool_trajectory_rules.json`

The evaluator is intentionally lightweight. It flags missing health checks, read-before-search patterns, and report/backfill events that lack a prior human confirmation checkpoint.

## Browser Budget Diagnostics

Search and read tools include `diagnostics.budget` with effective defaults and any environment overrides. Current configurable environment variables:

- `IFX_MCP_SEARCH_TIME_BUDGET_SEC`
- `IFX_MCP_STALE_QUERY_LIMIT`
- `IFX_MCP_EARLY_STOP_QUALITY`
- `IFX_MCP_EARLY_STOP_RESULTS`
- `IFX_MCP_MAX_READ_MESSAGES`
- `IFX_MCP_MAX_READ_CHARS`
- `IFX_MCP_MAX_REPLY_SNIPPETS`

## 日志位置

- `governance/mcp_regression_last_run.json`
- `governance/mcp_regression_events.jsonl`
- `governance/mcp_trace_events.jsonl`
- `governance/investigation_sessions/*.json`
