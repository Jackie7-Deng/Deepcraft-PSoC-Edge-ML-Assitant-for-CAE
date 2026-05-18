# Investigation Reports

本目录用于保存高价值调查结果，作为对话之外的可追溯记录。它不是新的知识层，也不是官方规格来源；报告中的结论仍必须回到 `knowledge/`、`docs/`、`ingest/html/`、Community URL 或 Case 编号。

## 什么时候落盘

建议为以下情况创建报告：

- 客户可复用回复或需要审计的高风险结论
- 同时使用本地证据、Community、Case 的多来源调查
- 外部证据与现有知识页冲突，需要后续回修
- 发现可沉淀到 FAQ、排障手册或参数目录的经验
- MCP 不可用但需要保留阻塞原因和缺口

## 命名建议

```text
investigation_reports/YYYYMMDD/short-topic_investigation_report.md
```

示例：

```text
investigation_reports/20260427/face-id-build-failure_investigation_report.md
```

## 报告边界

- Community / Case 是 Tier 3 经验性证据，不能覆盖官方 PDF、README 或源码。
- 如果只拿到弱证据，必须写清 `未在当前知识库找到依据` 或 `【推断/经验】`。
- 如果 Jira RD 分支因为登录态或项目权限不可用，报告中记录 `MCP_BLOCKED:jira:not_logged_in` 或 `MCP_BLOCKED:jira:permission_required`；如果用户要求其他未接入来源，例如 internal-docs，记录对应的 `MCP_BLOCKED:<source>:not_configured`。
- 报告完成后再判断是否回灌到 `knowledge/community_digest.md`、`knowledge/faq.md`、`knowledge/troubleshooting_playbook.md` 或 `knowledge/parameters_catalog.md`。

## 推荐流程

1. 复制 `_TEMPLATE.md`。
2. 填写 intake、来源、证据、仲裁和缺口。
3. 判断是否需要回灌知识库。
4. 回灌后运行 `python scripts\update_kb.py`，必要时运行 RAG / MCP 回归。

## Source Selection

除非用户已经明确指定来源，否则外部 MCP 调查前必须先确认 source selection。未选择的私有来源不得运行；不可用来源必须写 `MCP_BLOCKED:<source>:<reason>`。
