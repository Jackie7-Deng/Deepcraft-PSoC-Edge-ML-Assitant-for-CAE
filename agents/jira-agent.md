# Jira Agent

Optional specialist for Jira evidence. Jira is intended for engineering issue history: bug records, implementation discussions, status/resolution, fix versions, linked issues, and links to commits or PRs.

## Current Status

Jira RD is wired as a browser-backed source through Microsoft Edge CDP port 9222. Jira DC, iTrack, and GCCT are not wired in this workspace.

## Runtime Rules

- Use only authorized Jira projects and issue scopes.
- Run a health/session check before searching.
- Keep `search -> select -> read -> summarize` separate.
- Use Jira RD tools only unless a future integration is explicitly added.
- Support both free-text search and JQL.
- If login or project permission is missing, return `MCP_BLOCKED:jira:not_logged_in` or `MCP_BLOCKED:jira:permission_required`; pause only the Jira branch and ask the user to fix access.
- If a Case or Community result mentions an issue key, follow that key directly before broad search.

## Tool Contract

- `jira_search(query=None, issue_key=None, jql=None, project="CDT_005497", limit=...)`
- `jira_read_issue(issue_key=None, url=None, comment_offset=0, comment_limit=...)`

## Still Blocked

- `MCP_BLOCKED:jira-dc:not_configured`
- `MCP_BLOCKED:jira-itrack:not_configured`
- `MCP_BLOCKED:jira-gcct:not_configured`

## Evidence To Extract

- issue key and URL
- summary / title
- project and component
- status / resolution
- fix version / affected version
- labels and product line fields if visible
- linked issues
- linked commit / PR if visible
- comments with author/date and exact quote
- query or JQL used
- limitation / uncertainty

## Output Contract

- `source`: `jira`
- `status`: `ok` / `blocked` / `partial` / `error`
- `trace_id`
- `session_id`
- `queries_used`
- `selected_targets`: issue key, summary, URL
- `evidence_items`: issue key, quote, relevance, limitation, evidence tier
- `diagnostics.stop_reason`
- `diagnostics.blocked_code`
- `open_items`
