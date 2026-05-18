# Report Generation Skill

Use this skill for high-value investigations, customer-facing drafts, MCP tests, or reusable findings after the user confirms that a report should be persisted.

## Default Path

```text
investigation_reports/YYYYMMDD/<topic>_investigation_report.md
```

Use local date for `YYYYMMDD`. Create the date folder if needed.

## Required Sections

- Intake summary
- Selected sources
- MCP health/session status
- Findings by source
- Evidence quotes
- Cross-source consistency check
- Confidence and limitations
- Recommended answer
- Backfill decision

## Rules

- Do not automatically create a report just because external evidence was read.
- Ask the user for confirmation before writing under `investigation_reports/`, unless the user explicitly requested a report/archive in the current turn.
- If the user declines report persistence, still summarize findings in chat and record any missing evidence or caveats in the answer.
- Include original quotes for external evidence.
- Add Chinese explanation or translation when helpful.
- Record `MCP_BLOCKED:<source>:<reason>` for blocked sources.
- Report files are investigation records, not official specifications.
