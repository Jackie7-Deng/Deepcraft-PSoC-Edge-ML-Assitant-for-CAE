# Jira MCP Integration Plan

This note captures the Jira context collected from Infineon Change Management Confluence through the Edge CDP browser session and translates it into a future MCP integration plan for the PSoC Edge + DEEPCRAFT assistant.

## Source Context

Collected from:

- `Change Management Home`
- `Jira User Guide`
- `Jira How-Tos`
- `How to Search Issues and Create a Filter`
- `Request a Jira Project`
- `Get Access to Jira`
- `Definitions`
- `Support Channels`
- `Jira REST API`

## What Jira Is Used For

Jira is a project and issue tracking system. In the Infineon context observed here:

- `JIRA RD` is used for change management for product, hardware, and software development in R&D.
- `JIRA DC` is used for project management, issue tracking, and task management for central and non-R&D functions.
- `JIRA iTrack` is used for issue tracking and task management with external parties.
- `JIRA GCCT` is used as a workflow management tool for logistics service requests.

For technical support investigations, Jira should be treated as an engineering history source: bugs, workarounds, implementation notes, fix versions, linked issues, and engineering comments. It is not a replacement for official specifications.

## Access And Permissions

Jira visibility is project-scoped. The search guide states that users can search issues, but only see results from projects where they have issue browsing permission.

Observed access rules:

- To get access to a Jira project, contact the project admin.
- For R&D, CSS, and DC instances, access is handled by Project Admins via the R&D Service Portal.
- No separate Jira account is needed for normal access; access is granted to the Windows account.
- For iTrack, access is handled through the Service Shop orderable `JIRA - Add user to project`.
- Do not ask generic Jira administrators for project access when the project admins are responsible for granting it.

For PSoC Edge and USB-DATA support, the practical prerequisite is to identify the relevant Jira instance and project keys, then request Browse Project access from those project admins.

## Search Behavior

Jira supports:

- basic search with project/field filters
- text search through `Contains text`
- additional parameters through `More`
- saved filters
- advanced search through JQL

Useful JQL patterns for support investigation:

```text
project = "<PROJECT_KEY>" AND text ~ "<symptom keywords>"
project = "<PROJECT_KEY>" AND updated > startOfMonth()
project = "<PROJECT_KEY>" AND assignee = currentUser()
```

MCP integration should prefer project-specific JQL. Broad wildcard or unbounded searches are discouraged.

## REST API Guidance

The Jira REST API page says REST API access is open to projects and users, but safe usage matters:

- Prefer Personal Access Tokens or service accounts.
- Reduce payload size by selecting fields.
- Use efficient JQL and indexed fields.
- Use pagination, typically `maxResults=50-100`.
- Avoid repeated metadata requests; cache stable metadata.
- Avoid N+1 request patterns.
- Control concurrency, for example 4-8 workers.
- Do not use REST API as a database dump replacement.

This maps directly to MCP tool design: slim responses, pagination, budget limits, caching, trace events, and trajectory evaluation.

## Recommended MCP Design

Add Jira as a source-specific layer above either browser-backed Edge CDP or REST API. The first implementation phase uses browser-backed Jira RD only.

### Current Phase 1 Scope

- Instance: `JIRA RD`
- Base URL: `https://jirard.intra.infineon.com`
- Default USB-DATA project observed in testing: `CDT_005497`
- Tools wired: `jira_search`, `jira_read_issue`
- Not wired yet: Jira DC, iTrack, GCCT, REST API, access check, linked issue expansion, service account/PAT

### Tools

- `jira_access_check(project=None, issue_key=None)`
- `jira_search(query=None, jql=None, project=None, product_line=None, limit=10, start_at=0)`
- `jira_read_issue(issue_key=None, url=None, include_comments=True, comment_offset=0, comment_limit=10, fields=None)`
- `jira_get_issue_links(issue_key)`
- `jira_get_project_metadata(project)`

### Response Shape

Each Jira response should include:

- `source: jira`
- `query_used` or `jql`
- `issue_key`
- `url`
- `summary`
- `project`
- `status`
- `resolution`
- `affected_version`
- `fix_version`
- `components`
- `labels`
- selected comments with exact quotes
- linked issues / commits / PRs when visible
- `diagnostics.stop_reason`
- `diagnostics.pagination`
- `diagnostics.trace`

### Blocked States

- `MCP_BLOCKED:jira:not_configured` (仅适用于未迁移 Jira RD 的其他工作区，或未来未接入的 Jira 环境)
- `MCP_BLOCKED:jira:not_logged_in`
- `MCP_BLOCKED:jira:permission_required`
- `MCP_BLOCKED:jira:project_unknown`
- `MCP_BLOCKED:jira:rate_limited`

## Product-Line Setup Checklist

Before searching customer issues for PSoC Edge or USB-DATA:

1. Identify the correct Jira instance: likely `JIRA RD` for product / hardware / software development history, but confirm with product-line contacts.
2. Identify project keys for PSoC Edge and USB-DATA.
3. Request Browse Project permission for those project keys from the project admins.
4. Confirm whether issue comments are internal-only or allowed for customer-facing summarization.
5. Prefer a service account + PAT for automated MCP access if repeated searches are expected.
6. Configure strict pagination, field allowlist, concurrency cap, and trace logging.
7. Add regression cases with harmless query terms to verify login, permission, search, read, and pagination behavior.

## Orchestration Pattern

Jira should be a specialist branch:

1. Orchestrator runs local evidence first.
2. Case or Community can run in parallel.
3. If Case/Community mentions a Jira key, `jira-agent` reads that issue directly.
4. If no key is known, `jira-agent` searches project-specific JQL.
5. Evidence arbitrator separates official facts from Jira engineering history and marks model reasoning as `【inference】`.
