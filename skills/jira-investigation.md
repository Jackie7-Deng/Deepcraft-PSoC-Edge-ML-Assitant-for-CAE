# Jira Investigation Skill

Use this skill when `jira` is selected or when a Case / Community result mentions an issue key.

## Current Status

Jira RD is configured as a browser-backed source through Microsoft Edge CDP port 9222. Jira DC, iTrack, and GCCT are not configured yet. Do not claim those other Jira environments were searched unless a future integration is added.

## Intended Use

Jira should be treated as an engineering issue-history source, similar to Case but focused on bug tracking, change requests, implementation discussions, fix versions, status/resolution, linked issues, and engineering comments. It is useful when the support question may already have an internal bug, workaround, fix, or product-line discussion.

Infineon Change Management context identifies multiple Jira environments:

- `JIRA RD`: R&D change management for product, hardware, and software development.
- `JIRA DC`: central/non-R&D project management, issue tracking, and task management.
- `JIRA iTrack`: collaboration with external parties.
- `JIRA GCCT`: logistics service workflow management.

Before Jira search is enabled for a product line, confirm:

- target Jira instance / base URL
- product-line project keys for PSoC Edge and USB-DATA
- user's project permissions
- allowed fields/comments to read
- whether issue contents are internal-only or customer-shareable

Access is project-scoped. A user can search issues only within projects where they have issue browsing permission. For R&D/CSS/DC instances, request project access from the relevant project admins through the R&D Service Portal. Normal access is granted to the Windows account; a separate Jira account is not usually needed.

## Tool Contract

Current Jira RD tools support:

- query text or JQL through `jira_search`
- issue key
- issue read through `jira_read_issue`
- status / resolution
- comments extraction
- exact quote
- query used
- pagination
- response field allowlist

Future REST/API tools should add access check, linked issues, fix version, linked commit/PR, and project metadata.

## Search Workflow

1. Check login/session and project permission.
2. Prefer explicit issue key lookup when a key is mentioned by Case, Community, or internal docs.
3. For broad search, build JQL from product-line project keys, component/product terms, error keywords, and time range. For current USB-DATA validation, default project is `CDT_005497`.
4. Keep `search -> select -> read -> summarize` separate.
5. Read comments only for high-relevance issues.
6. Extract exact quotes and mark internal-only reasoning as `【inference】`.
7. If project access is missing, return `MCP_BLOCKED:jira:permission_required` and ask the user to request/confirm access rather than calling it "no results".

## REST API Guardrails

- Prefer PAT or service account for repeated MCP usage.
- Use project-specific JQL and indexed fields.
- Request only needed fields.
- Use pagination, typically `maxResults=50-100`.
- Cache stable metadata such as project fields, issue types, statuses, and resolutions.
- Avoid N+1 patterns when fetching comments or linked issues.
- Cap concurrency and avoid using REST API as a database dump.

## Evidence Record

For each issue, record:

- source: `jira`
- JQL or query used
- issue key and URL
- status / resolution
- fix version if present
- linked issues / commit / PR if present
- verbatim technical quote
- relevance note
- limitation / uncertainty
