# Knowledge Backfill Skill

Use this skill after an investigation report identifies reusable knowledge.

## User Confirmation

Ask for confirmation before changing curated knowledge pages unless the user explicitly requested backfill.

## Backfill Flow

1. Keep the investigation report as the audit record.
2. Summarize and normalize reusable findings before editing any knowledge file.
3. Check existing `knowledge/` pages for duplicates or overlapping guidance.
4. If an existing entry overlaps, merge and improve that entry instead of creating a new FAQ/document fragment.
5. External evidence first goes to:
   - `knowledge/community_digest.md` for Community/KBA-style public evidence
   - `knowledge/case_digest.md` for Case/Jira/internal field evidence
6. After dedupe, promote stable knowledge to:
   - `knowledge/faq.md`
   - `knowledge/troubleshooting_playbook.md`
   - `knowledge/parameters_catalog.md`
7. Preserve URL, case number, issue key, or report path.
8. Refresh indexes with `python scripts/update_kb.py`.
9. Run relevant RAG / grounded answer / MCP regression based on impact.

## Guardrails

- Do not turn one Case into official specification.
- Do not overwrite Tier 1 evidence with external experience.
- If evidence conflicts, update the conflict note before promotion.
- Do not create a new FAQ or digest entry when the same knowledge already exists; consolidate and cite both sources.
