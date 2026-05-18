# Case Search Skill

Use this skill when `case` is selected for historical customer issues, support recommendations, or private case evidence.

## Tools

- Search: `case_search` or `scripts/case_search_playwright.py`
- Read: `case_read` or `scripts/case_read_playwright.py`

## Workflow

1. Confirm `case` was selected in intake.
2. Run MCP health/session check before extraction. Use the workspace-standard Microsoft Edge CDP session on `http://127.0.0.1:9222`; do not start Chrome for Case work.
3. Use global case search through the existing Edge browser session.
4. Keep `search -> select -> read -> summarize` separate.
5. Read only high-relevance cases.
6. Expand discussion when available; if expansion is incomplete, record the limitation.

## Login Interrupt

Case search depends on a valid Microsoft Dynamics login session. If the page lands on login or an interactive modal blocks search:

- Record `MCP_BLOCKED:case:not_logged_in` or `MCP_BLOCKED:case:session_modal_blocked`.
- Ask the user to manually log in or clear the modal in the Edge window launched with CDP port 9222.
- Do not discard current local/community evidence or terminate the whole investigation.
- Resume `case_search` / `case_read` after the user confirms the login state is ready.

## Evidence Record

For each relevant case, record:

- source: `case`
- query used
- case number, subject, status, URL
- customer quote, verbatim
- Infineon response quote, verbatim
- Chinese explanation or translation when useful
- relevance note
- limitation / uncertainty

Case evidence is Tier 3 field evidence. It can support troubleshooting but cannot override official PDF / README / source evidence.
