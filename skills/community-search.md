# Community Search Skill

Use this skill when `community` is selected for field experience, public forum evidence, or KBA-like troubleshooting signals.

## Tools

- Search: `community_search` or `scripts/community_search_playwright.py`
- Read: `community_read_article` or `scripts/community_read_playwright.py`

## Workflow

1. Confirm `community` was selected in intake.
2. Run MCP health check or confirm the CDP browser session is available.
3. Compress the problem into short query variants.
4. Run `search -> select -> read -> summarize`.
5. Select only relevant results for reading.
6. Stop on time budget, stale results, repeated URL, or no new evidence.

## Evidence Record

For each selected article/thread, record:

- source: `community`
- query used
- title and URL
- verbatim quote
- Chinese explanation or translation when useful
- relevance note
- limitation / uncertainty

Community is Tier 3 field evidence. Do not present it as official specification.
