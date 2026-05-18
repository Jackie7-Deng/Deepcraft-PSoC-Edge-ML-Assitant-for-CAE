---
description: "Use for high-risk troubleshooting, customer-facing answers, multi-source evidence synthesis, MCP investigation, case/community lookup, or requests to archive/backfill findings. Defines intake gating, source selection, evidence arbitration, report persistence, and knowledge backfill discipline."
---
# Investigation Workflow 指令

本指令用于高风险问答、客户回复、外部取证、多来源证据合成和需要落盘的调查。普通本地问答仍优先走 `CLAUDE.md`、`knowledge/document_map.md` 和 `knowledge/retrieval_strategy.md`。

## 1. Intake Gate

进入 investigation mode 前，先确认并在输出中保留简短 intake summary：

- 任务类型：普通问答 / 排障 / 客户回复 / Community 调查 / Case 调查 / 多来源调查 / 回灌整理
- 平台边界：`PSoC Edge E8x`、`PSoC 6 / CY8CKIT-062S2-AI`，或明确未知
- 版本与工具链：ModusToolbox、DEEPCRAFT、Imagimob、MTBML、板卡、示例名，未知则写未知
- 允许来源：本地知识、官方 PDF/README/源码、Community、Case、Jira RD
- 不可用来源：`internal-docs`；Jira 仅 Jira RD 已接入，Jira DC / iTrack / GCCT 仍不得声称已查
- 期望输出：direct answer / investigation report / customer reply / knowledge backfill

默认原则：先查本地证据；只有本地证据不足、风险较高、或用户明确要求外部取证时，才升级到 MCP / 外部调查。

## 2. Source Selection

按问题风险选择来源，不要自动扩大范围：

- `local`: `knowledge/`、`docs/`、`ingest/html/`、README、源码、`indexes/`
- `community`: 现场经验、相似问题、边角排障；不能作为官方规格
- `case`: 私有历史 case、客户现象、支持建议；不能覆盖官方 PDF/README/源码。Case source 一旦被用户选择，读取 case 正文默认授权，不需要每条 case 再问一次。
- `jira`: 当前仅 Jira RD 已接入；先做 health/session check，再按 `search -> select -> read -> summarize` 执行。若未登录或无项目权限，返回 `MCP_BLOCKED:jira:not_logged_in` 或 `MCP_BLOCKED:jira:permission_required`
- `internal-docs`: 当前未接入；如果用户要求查内部文档，返回 `MCP_BLOCKED:internal-docs:not_configured`

除非用户已经明确指定来源，否则在启动外部 MCP 前必须先确认来源选择。可用一句短问确认，例如：

```text
本地证据可能不足。是否允许同时查 Community、Case 和 Jira RD？internal-docs 当前未接入。
```

如果用户只授权某个外部来源，只运行该来源。多个外部来源独立时可以并行；若一个来源产生下游关键词，再串行跟进。

## 2.1 MCP Health Check

调用任何 browser-backed source 前，先执行 health / session check：

- 当前工作区统一使用 Microsoft Edge 的 CDP 9222 路线；不要优先启动 Chrome。直接跑脚本时使用 `python scripts\launch_infineon_mcp_browser.py`，默认会拉起 Edge。
- 优先使用 MCP tool `get_mcp_status`。
- 如果直接跑脚本，先确认 CDP endpoint 可用，例如 `http://127.0.0.1:9222/json/version`。
- Case 还需要已登录 Dynamics session；如果落到登录页或被登录弹窗/会话弹窗阻塞，先记录 `MCP_BLOCKED:case:not_logged_in` 或 `MCP_BLOCKED:case:session_modal_blocked`，然后询问用户在已拉起的 Edge CDP 9222 浏览器中手动登录 Case 系统。不要完全停止当前 investigation session；已完成的 local/community 证据继续保留，等用户确认登录完成后恢复 Case 查询。
- Jira RD 同样要求已登录且具备 Browse Project 权限；如果落到登录页或权限不足，记录 `MCP_BLOCKED:jira:not_logged_in` 或 `MCP_BLOCKED:jira:permission_required`，继续其他已选来源。
- Community 如果浏览器/CDP 不可用，返回 `MCP_BLOCKED:community:browser_session_unavailable`。

不得把 MCP / 登录态失败伪装成“查无资料”。

## 3. MCP Evidence Collection

每个 MCP / 外部来源至少记录：

- source：`community` 或 `case`
- source：`community`、`case` 或 `jira`
- query variants：实际使用的压缩 query，不是用户原句
- selected results：标题、URL 或 Case 编号、选择理由
- read targets：实际打开或读取的 URL / Case target
- stop reason：`results_found`、`empty_results`、`query_errors_only`、`runner_exception`、`no_new_evidence`、`timeout_budget`
- best evidence：可引用的原文、摘要、URL、Case 编号
- verbatim quote：外部证据必须尽量保留原文引用；英文证据可附中文解释或翻译
- relevance：为什么该证据匹配当前问题
- limitation / uncertainty：适用边界、不确定点、未读到的内容
- missing information：仍缺的版本、日志、命令输出、复现步骤

如果 MCP 来源不可用，不要静默退回模型记忆或假装已查证，必须返回：

```text
MCP_BLOCKED:<source>:<reason>
```

示例：

- `MCP_BLOCKED:case:not_logged_in`
- `MCP_BLOCKED:community:browser_session_unavailable`
- `MCP_BLOCKED:jira:not_logged_in`
- `MCP_BLOCKED:jira:permission_required`
- `MCP_BLOCKED:internal-docs:not_configured`

## 4. Evidence Arbitration

多来源调查必须显式仲裁：

- 一致点：多个来源共同支持的结论
- 冲突点：官方资料、知识页、Community、Case 之间不一致的地方
- 优先级：官方 PDF / 源码 > 官方 README > 本地知识页 > Community / Case > `【inference】`
- 缺口：无法定论所需的最小资料或命令输出
- 置信度：高 / 中 / 低，并说明主要依据

Community / Case 只能写成现场经验或排障线索；关键规格结论至少需要 Tier 1 证据。

## 5. Citation Format

回答和报告统一使用：

- 本地 Markdown / 源码：`path:start_line-end_line`
- 本地 PDF：`path#page-N`
- 网页镜像：`ingest/html/<file>.md:start_line-end_line`
- Community：`Community:<title> <URL>`
- Case：`Case:<case_number_or_target>`
- 推断：必须标注 `【inference】`

找不到直接依据时写：`未在当前知识库找到依据`。

## 6. Report And Backfill

不要因为读取了外部证据就自动落盘报告。以下情况触发 report confirmation checkpoint：先询问用户是否需要保存到 `investigation_reports/`，除非用户已经明确要求“生成/归档调查报告”。

- 用户明确要求测试 MCP、归档调查或沉淀结论
- 建议：客户可复用回复
- 建议：多来源调查结果
- Community / Case 中发现可复用经验
- 与现有知识页冲突或需要回修的证据
- 高风险结论但当前证据不足，需要保留缺口

报告完成后判断是否回灌：

默认报告路径：

```text
investigation_reports/YYYYMMDD/<topic>_investigation_report.md
```

1. 先总结归纳可复用结论，再检索现有 `knowledge/` 内容去重。
2. 如果已有相同/相近条目，综合组织新旧证据并优化原条目，不要每次都新建 FAQ 或文档。
3. 外部证据先进入 `knowledge/community_digest.md` 或 `knowledge/case_digest.md`。
4. 去重后再回灌 `knowledge/faq.md`、`knowledge/troubleshooting_playbook.md`、`knowledge/parameters_catalog.md`。
5. 回灌前需要用户确认，除非用户已明确要求“沉淀/回灌”。
6. 回灌必须保留 URL / Case 编号 / issue key / 报告路径。
7. 修改知识后运行索引刷新与相关回归：`python scripts\update_kb.py`，必要时运行 RAG / MCP regression。
