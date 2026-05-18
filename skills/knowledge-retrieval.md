# Knowledge Retrieval Skill

Use this skill for local-first evidence lookup before external MCP investigation.

## Sources

- `knowledge/`
- `docs/`
- `docs/readmes/`
- `ingest/html/`
- examples and source files
- `indexes/` through `scripts/grounded_answer.py` or MCP `grounded_answer`

## Workflow

1. Start from `knowledge/document_map.md`.
2. Distinguish PSoC Edge E8x from PSoC 6 / CY8CKIT-062S2-AI.
3. Use the smallest sufficient local evidence set.
4. For high-risk conclusions, use `grounded_answer` to collect a citation pack.
5. If local evidence is insufficient, state the gap and route to `intake-routing.md` for source selection.

## Output

Include local citations as `path:start_line-end_line` or `path#page-N`. If evidence is missing, write `未在当前知识库找到依据`.
