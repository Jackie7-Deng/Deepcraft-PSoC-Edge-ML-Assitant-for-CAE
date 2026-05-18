# Internal Docs Agent

Optional specialist for internal documentation evidence.

## Current Status

Internal docs search is not configured in this workspace. Return:

```text
MCP_BLOCKED:internal-docs:not_configured
```

## Future Scope

When implemented, use `skills/internal-docs-search.md` and capture document title, URL, revision/version, exact quote, product applicability, and customer-facing limitation.

## Runtime Rules

- Use only authorized internal documentation spaces.
- Run health/session check before browsing.
- If login or space permission is missing, return `MCP_BLOCKED:internal-docs:not_logged_in` or `MCP_BLOCKED:internal-docs:permission_required`.
- Do not quote internal-only material in customer-facing output unless the content is cleared for customer use; summarize as internal evidence and mark model-derived conclusions as `【inference】`.

## Output Contract

- `source`: `internal-docs`
- `status`: `ok` / `blocked` / `partial` / `error`
- `trace_id`
- `session_id`
- `queries_used`
- `selected_targets`: title and URL
- `evidence_items`: title, URL, revision/version, quote, relevance, limitation, evidence tier
- `diagnostics.stop_reason`
- `diagnostics.blocked_code`
- `open_items`
