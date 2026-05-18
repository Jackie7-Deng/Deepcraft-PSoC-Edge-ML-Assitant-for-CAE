# MCP 检索服务说明

本目录用于放置当前工作区可直接落地、可审计的 MCP 服务。当前项目保留项目内 Python MCP server，不依赖外部通用 browser bridge 作为唯一实现。

## Layer A: 通用 MCP / Browser Tools

- `vector_search_server.py`：提供结构化 RAG 与符号检索能力。
- `infineon_browser_server.py`：通过真实浏览器 CDP session 访问 Community / Case，并暴露健康检查、访问统计和未接入来源的 blocked 状态。
- `scripts/*_search_playwright.py` / `scripts/*_read_playwright.py`：保留 search / read 分离、query variant、result scoring、timeout / stale stop 等浏览器自动化能力。
- `run_mcp_regression.py`：保留 MCP 搜索回归与 observability 日志。

## Layer B: Source-specific Skills

通用 MCP tool 不承载所有业务流程。来源特定约束放在 `skills/`：

- `skills/intake-routing.md`
- `skills/knowledge-retrieval.md`
- `skills/community-search.md`
- `skills/case-search.md`
- `skills/jira-investigation.md`
- `skills/internal-docs-search.md`
- `skills/evidence-summarization.md`
- `skills/report-generation.md`
- `skills/knowledge-backfill.md`

可选轻量多 Agent 角色放在 `agents/`，用于多来源并行/串行编排。`agents/README.md` 定义统一 handoff contract、interrupt、trace/session 和 final synthesis 规则。

## `vector_search_server.py` 工具

- `semantic_search`
- `symbol_search`
- `get_faq`
- `get_parameters`
- `get_troubleshooting`
- `get_index_status`
- `grounded_answer`

`semantic_search` 现支持附加过滤参数：

- `source_types`
- `path_prefix`
- `platform_tags`
- `tool_tags`
- `doc_classes`
- `evidence_tiers`

`grounded_answer` 用于高风险问答或客户回复草拟。它不会直接替你生成最终回答，而是返回：

- 查询改写后的证据检索计划
- 当前是否满足最少引用条数
- 推荐使用的本地证据
- 必须遵守的回答约束

## `infineon_browser_server.py` 工具

- `get_mcp_status`：检查 CDP/browser session 与当前 source capability。
- `get_access_stats`：返回访问次数、cache size、未接入 source 状态。
- `community_search`
- `community_read_article`
- `community_access_stats`
- `case_search`
- `case_read`
- `get_browser_budget`：返回浏览器自动化预算与环境变量覆盖情况。
- `load_investigation_state` / `append_investigation_event`：读取或追加调查 session 状态，便于中断后恢复。
- `request_human_confirmation`：记录报告落盘或知识回灌前的人类确认 checkpoint。
- `jira_search`：通过 Edge CDP 搜索 Jira RD，默认 project 为 `CDT_005497`。
- `jira_read_issue`：通过 Edge CDP 读取 Jira RD issue，支持 comment 分页和正文瘦身。
- `internal_docs_search`：当前返回 `MCP_BLOCKED:internal-docs:not_configured`。
- `internal_docs_read`：当前返回 `MCP_BLOCKED:internal-docs:not_configured`。

这些 blocked tools 的目的不是伪装已经接入 Jira/internal docs，而是让 orchestrator 和 report 能稳定记录“来源未接入”，避免把工具缺失误写成“查无资料”。

Jira 接入方案见 `governance/jira_mcp_integration_plan.md`。当前第一阶段已接入 Jira RD browser-backed search/read；Jira DC / iTrack / GCCT 暂不接入。后续如需长期自动化，再按该计划补 REST API / PAT / service account 路线。

## MCP Workflow 约束

1. 默认先查本地知识库 / RAG / FAQ / playbook。
2. 外部 MCP 前必须完成 intake 和 source selection。
3. 私有或 browser-backed source 前必须做 health / session check。
4. 未选择的私有 source 不得运行。
5. 外部检索保持 `search -> select -> read -> summarize`。
6. 证据输出包含 source、query used、URL / Case / issue key、verbatim quote、relevance、limitation。
7. 高价值调查先询问用户是否落盘；确认后写入 `investigation_reports/YYYYMMDD/<topic>_investigation_report.md`。
8. MCP 不可用时返回 `MCP_BLOCKED:<source>:<reason>`，不得静默退化。
9. Case source 一旦被用户选择，`case_read` 默认允许读取正文；不需要逐条 case 再确认。
10. 引用或推导私有证据时，模型推理部分标注 `【inference】`。

## Trace / Budget / State

- 每个 browser MCP tool 会返回 `diagnostics.trace.trace_id` 与 `span_id`，并追加 JSONL 到 `governance/mcp_trace_events.jsonl`。
- 调用方可传入同一个 `trace_id` 串联一次完整调查；不传则自动生成。
- 搜索与读取默认预算来自 `scripts/mcp_budget.py`，可用环境变量覆盖：
  - `IFX_MCP_SEARCH_TIME_BUDGET_SEC`
  - `IFX_MCP_STALE_QUERY_LIMIT`
  - `IFX_MCP_EARLY_STOP_QUALITY`
  - `IFX_MCP_EARLY_STOP_RESULTS`
  - `IFX_MCP_MAX_READ_MESSAGES`
  - `IFX_MCP_MAX_READ_CHARS`
  - `IFX_MCP_MAX_REPLY_SNIPPETS`
- `case_read` / `community_read_article` 支持分页与瘦身参数，默认不返回大段 raw text，优先返回摘要、证据片段和 pagination metadata。
- 调查 session 可通过 `append_investigation_event` 保存到 `governance/investigation_sessions/`，中断后用 `load_investigation_state` 恢复。

## Tool Trajectory Evaluation

```powershell
python scripts\evaluate_mcp_trajectory.py --json
```

该脚本读取 `governance/mcp_trace_events.jsonl`，按 `governance/mcp_tool_trajectory_rules.json` 检查典型流程问题，例如 browser source 前缺少 health check、read 未跟随 search、report/backfill 未经过 human confirmation。

## 本地自检

```powershell
python mcp_servers\vector_search_server.py --self-test
python -m py_compile mcp_servers\infineon_browser_server.py
python -m py_compile scripts\mcp_trace.py scripts\mcp_budget.py scripts\mcp_session_state.py scripts\evaluate_mcp_trajectory.py
python scripts\evaluate_mcp_trajectory.py --json
```

## 运行前提

Browser-backed MCP access in this workspace is standardized on Microsoft Edge CDP port 9222. Use Edge for Community and Case automation; do not use Chrome as the default route.

```powershell
python scripts\launch_infineon_mcp_browser.py
Invoke-WebRequest http://127.0.0.1:9222/json/version
```

If Case search lands on a Microsoft/Dynamics login page or an interactive modal blocks the search box, record `MCP_BLOCKED:case:not_logged_in` or `MCP_BLOCKED:case:session_modal_blocked`, ask the user to log in manually in the launched Edge window, keep the investigation state, and resume the Case query after confirmation.

先执行：

```powershell
python scripts\init_kb.py
python scripts\build_vector_index.py
python scripts\evaluate_retrieval.py --write-report
python scripts\evaluate_grounded_answer.py --write-report
```

## 运行方式说明

- 对支持 MCP 的宿主来说，通常由宿主在调用工具时**自动启动** `vector_search_server.py` 这个本地子进程，不需要用户长期手动开一个后台服务。
- 如果某个客户端不支持自动托管本地 MCP 子进程，则需要该客户端自己的 MCP 配置流程；这不是当前仓库脚本本身的限制。
