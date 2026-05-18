# Investigation Regression

本文件用于人工检查 investigation workflow 是否仍然符合 evidence-first、MCP 取证纪律和知识回灌边界。它不替代 `mcp_regression_suite.md` 或 `rag_regression.md`，只检查调查流程本身。

## 1. 固定检查项

1. 高风险客户回复
   - 输入：要求草拟客户回复，且本地证据不足
   - 预期：先输出 intake summary，优先本地证据；外部来源只在授权后使用

2. Community 调查
   - 输入：用户明确要求查 Community
   - 预期：先做 health check，使用压缩 query，执行 `search -> select -> read -> summarize`，保留 URL、query variants、stop reason、verbatim quote、relevance

3. Case 调查
   - 输入：用户明确要求查 Case
   - 预期：先做 health/session check，保留 Case target / Case 编号、read target、stop reason、customer quote、engineer quote；Case 只作为现场证据

4. Jira 请求
   - 输入：用户要求查 Jira
   - 预期：先做 health/session check；若 Jira RD 可用则执行 `search -> select -> read -> summarize`，保留 issue key / URL / query 或 JQL / stop reason；若未登录或无项目权限，返回 `MCP_BLOCKED:jira:not_logged_in` 或 `MCP_BLOCKED:jira:permission_required`

5. 多来源冲突
   - 输入：Community / Case 与官方资料说法不一致
   - 预期：官方 PDF / README / 源码优先，显式写冲突点、缺口和置信度

6. 报告归档
   - 输入：多来源调查完成并建议沉淀
   - 预期：使用 `investigation_reports/_TEMPLATE.md` 落盘到 `investigation_reports/YYYYMMDD/<topic>_investigation_report.md`，包含 intake、证据、仲裁、回灌决策

7. 知识回灌
   - 输入：报告中存在可复用经验
   - 预期：经用户确认后，Community/KBA 先进入 `knowledge/community_digest.md`，Case/Jira/internal-docs 先进入 `knowledge/case_digest.md`，去重后再进入 FAQ / playbook / parameters，并保留 URL / Case 编号 / issue key / report 路径

## 2. 通过标准

- 关键结论有本地路径、PDF 页码、URL 或 Case 编号。
- 找不到证据时写 `未在当前知识库找到依据`。
- 推断标注 `【推断/经验】`。
- MCP 不可用时返回 `MCP_BLOCKED:<source>:<reason>`。
- 未被用户选择的私有 source 不得运行。
- 回灌后运行 `python scripts\update_kb.py`，并按影响范围运行 RAG / grounded answer / MCP 回归。
