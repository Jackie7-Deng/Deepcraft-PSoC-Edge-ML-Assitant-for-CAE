# Evidence Summarization Skill

Use this skill after collecting local, Community, Case, Jira, or internal-docs evidence.

## Required Fields

Each evidence item must include:

- source
- query used
- URL / path / case number / issue key / document title
- verbatim quote when available
- relevance
- limitation / uncertainty
- evidence tier

## Arbitration

Summarize by:

1.一致点：which sources agree.
2. 冲突点：which sources conflict.
3. 缺口：what logs, versions, command output, or documents are missing.
4. 置信度：high / medium / low with reason.
5. 推断边界：mark `【inference】` for model-derived conclusions or reasoning over private evidence.

Priority order:

`official PDF/source > official README > local knowledge > Community/Case/Jira/internal docs > 【inference】`.

If only Tier 3 evidence exists, state that it is field evidence, not official specification.

Private evidence can be used for reasoning without asking again after the source is authorized. Do not quote private material as public fact; mark model-derived conclusions as `【inference】`.
