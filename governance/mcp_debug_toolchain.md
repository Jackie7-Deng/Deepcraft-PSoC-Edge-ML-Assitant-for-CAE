# MCP Debug Toolchain

This guide keeps MCP debugging focused on the current project-owned Python server and Playwright scripts. It does not require replacing the stable browser automation path.

## 1. Static Checks

```powershell
python -m py_compile mcp_servers\infineon_browser_server.py
python -m py_compile scripts\case_search_playwright.py scripts\case_read_playwright.py
python -m py_compile scripts\community_search_playwright.py scripts\community_read_playwright.py
python -m py_compile scripts\mcp_trace.py scripts\mcp_budget.py scripts\mcp_session_state.py scripts\evaluate_mcp_trajectory.py
```

## 2. Browser Session Health

Start or reuse Microsoft Edge with remote debugging. This workspace standardizes browser-backed MCP on Edge CDP port 9222; do not use Chrome as the default route.

```powershell
python scripts\launch_infineon_mcp_browser.py
```

Check CDP:

```powershell
Invoke-WebRequest http://127.0.0.1:9222/json/version
```

Expected failures:

- CDP unavailable: report `MCP_BLOCKED:<source>:browser_session_unavailable`.
- Case page lands on login: report `MCP_BLOCKED:case:not_logged_in`, ask the user to log in manually in the launched Edge window, keep the current investigation state, then resume after confirmation.
- Case search box is blocked by an interactive Microsoft/Dynamics modal: report `MCP_BLOCKED:case:session_modal_blocked`, ask the user to clear it in Edge, then retry.
- Jira RD page lands on login or lacks project access: report `MCP_BLOCKED:jira:not_logged_in` or `MCP_BLOCKED:jira:permission_required`.
- Internal docs: report `MCP_BLOCKED:internal-docs:not_configured`.

## 3. Script Smoke Tests

Use scripts when debugging DOM extraction or Playwright behavior outside the MCP host:

```powershell
$env:PYTHONIOENCODING="utf-8"
python scripts\community_search_playwright.py "PSoC Edge ML deploy" --limit 3 --json
python scripts\case_search_playwright.py "PSoC Edge ML deploy" --limit 3 --json
```

Read tools support response slimming:

```powershell
python scripts\community_read_playwright.py "<community-url>" --reply-limit 3 --max-body-chars 2000 --no-raw-excerpt --json
python scripts\case_read_playwright.py "<case-number-or-url>" --message-limit 5 --max-body-chars 3000 --no-raw-text --json
```

## 4. MCP Host / Inspector Checks

When using an MCP-capable host or Inspector, validate tools in this order:

1. `get_mcp_status`
2. `get_browser_budget`
3. `community_search` or `case_search`
4. selected `community_read_article` or `case_read`
5. `get_access_stats`

Pass the same `trace_id` across calls if the client allows manual arguments. This makes one investigation visible as a single trajectory.

## 5. Trace And Trajectory

Trace events are appended to:

```text
governance/mcp_trace_events.jsonl
```

Evaluate tool order:

```powershell
python scripts\evaluate_mcp_trajectory.py --json
```

Typical warnings mean:

- `browser_source_requires_status_check`: run `get_mcp_status` before browser-backed source calls.
- `case_read_after_case_search_or_explicit_target`: pass an explicit target or run `case_search` first.
- `community_read_after_search`: run search before read unless the user supplied a specific URL.

Errors mean report persistence or knowledge backfill happened without a prior human confirmation checkpoint.

## 6. Budget Overrides

Defaults live in `scripts/mcp_budget.py`. Override cautiously:

```powershell
$env:IFX_MCP_SEARCH_TIME_BUDGET_SEC="90"
$env:IFX_MCP_STALE_QUERY_LIMIT="2"
$env:IFX_MCP_EARLY_STOP_QUALITY="0.72"
$env:IFX_MCP_MAX_READ_MESSAGES="8"
$env:IFX_MCP_MAX_READ_CHARS="6000"
```

Every tool returns `diagnostics.budget`, so a captured payload should explain which budget was active.

## 7. Regression

Run the existing suite after changes that affect search/read behavior:

```powershell
python run_mcp_regression.py --json
```

Regression outputs:

- `governance/mcp_regression_last_run.json`
- `governance/mcp_regression_events.jsonl`

Use regression for search quality drift; use trace trajectory evaluation for orchestration discipline.
