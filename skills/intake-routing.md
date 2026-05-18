# Intake Routing Skill

Use this skill when a request involves external evidence, MCP, case/community lookup, customer replies, or report generation.

## Intake Gate

Treat the user's first message as the canonical problem statement. Do not ask the user to re-enter it unless it is empty or too vague.

Before running any external MCP source, confirm:

- task type: direct answer / troubleshooting / customer reply / investigation report / backfill
- platform: PSoC Edge E8x / PSoC 6 / unknown
- product context: board, example, toolchain, DEEPCRAFT / MTBML / Imagimob, version if available
- selected sources: local / community / case / jira / internal-docs
- expected output: direct answer / report / customer-ready draft

## Source Selection Rule

- Default to `local` first.
- If the user explicitly selected sources, run only those sources.
- If sources are missing but external investigation is needed, ask a short source-selection question before running tools.
- Do not run private or unavailable sources automatically.
- `jira` means Jira RD in this workspace. Run it only after source authorization and a health/session check. If Jira login or project permission is missing, return `MCP_BLOCKED:jira:not_logged_in` or `MCP_BLOCKED:jira:permission_required`.
- `internal-docs` is still unavailable in this workspace; return `MCP_BLOCKED:internal-docs:not_configured`.

## After Intake

Return a short intake summary, then route to the relevant source skills.
