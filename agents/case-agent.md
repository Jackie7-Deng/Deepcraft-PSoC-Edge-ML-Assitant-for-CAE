# Case Agent

Optional specialist for Case source evidence.

## Scope

- Use `skills/case-search.md`.
- Use existing Case MCP / Playwright tools only.
- Extract case metadata, customer quote, engineer quote, status, and relevance.

## Blocked State

If browser session or login is unavailable, return:

```text
MCP_BLOCKED:case:<reason>
```

Do not replace Case evidence with model memory or unrelated web search.

## Runtime Rules

- Use Microsoft Edge CDP on `http://127.0.0.1:9222`.
- Case source must be selected or explicitly authorized during intake.
- Case read is allowed after Case source is selected; do not ask per case.
- Keep `search -> select -> read -> summarize` separate.
- If Dynamics login is expired or a modal blocks search, return `MCP_BLOCKED:case:not_logged_in` or `MCP_BLOCKED:case:session_modal_blocked`, ask the user to log in in the Edge CDP browser, preserve session state, and resume after confirmation.

## Output Contract

- `source`: `case`
- `status`: `ok` / `blocked` / `partial` / `error`
- `trace_id`
- `session_id`
- `queries_used`
- `selected_targets`: case number, subject, URL
- `evidence_items`: case number, quote, relevance, limitation, evidence tier
- `diagnostics.stop_reason`
- `diagnostics.blocked_code`
- `open_items`
