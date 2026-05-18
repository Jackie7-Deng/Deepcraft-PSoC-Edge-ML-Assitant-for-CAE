# Internal Docs Search Skill

Use this skill when `internal-docs` is selected for Confluence, SharePoint, wiki, internal appnote, or portal evidence.

## Current Status

Internal docs search is not configured in this workspace. Do not claim internal docs were searched unless a future integration is added.

When selected today, return:

```text
MCP_BLOCKED:internal-docs:not_configured
```

## Future Workflow

1. Run health/session check for the configured internal-docs source.
2. Search by product + feature + symptom or document ID.
3. Open the selected document/page.
4. Capture title, URL, revision/version if visible, and exact quote.
5. Validate product applicability before using the evidence.

## Evidence Record

- source: `internal-docs`
- query used
- document title and URL
- revision / version if available
- verbatim quote
- relevance note
- limitation / uncertainty

Internal docs may not be customer-shareable. Mark customer-facing limits explicitly.
