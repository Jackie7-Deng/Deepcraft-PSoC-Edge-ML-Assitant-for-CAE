# 知识治理规则

## 1. 资料分层

1. **一级证据层**：官方 PDF、README、源码、原始 Community/KBA/Case
2. **二级知识层**：`knowledge/*.md`
3. **三级经验层**：community digest、case 摘要、`【推断/经验】`

## 2. 优先级

`官方 PDF / 源码 > 官方 README > 本地知识页 > Community/KBA/Case > 推断`

## 3. 回灌规则

1. 新外部证据先进入 digest：Community / KBA 进入 `community_digest.md`；Case / Jira / internal-docs 进入 `case_digest.md`
2. 去重后再回灌 `faq.md` / `troubleshooting_playbook.md` / `parameters_catalog.md`
3. 回灌前需要用户确认，除非用户已明确要求“沉淀 / 回灌”
4. 回灌时必须保留来源 URL、Case 编号、issue key 或 investigation report 路径

### 3.1 Investigation report 回灌准入

从 `investigation_reports/` 回灌知识库前，必须满足：

1. 报告包含 intake summary、来源选择、证据引用、仲裁结论和缺口
2. 外部证据保留 Community URL 或 Case 编号
3. 可复用经验先进入 `knowledge/community_digest.md` 或 `knowledge/case_digest.md`
4. 去重后才进入 `knowledge/faq.md`、`knowledge/troubleshooting_playbook.md` 或 `knowledge/parameters_catalog.md`
5. 回灌条目保留原 investigation report 路径，方便追溯
6. 回灌后刷新索引，并按影响范围执行 RAG / MCP / investigation regression

## 4. 冲突处理

1. 若官方 PDF 与 community 冲突，以官方 PDF 为准
2. 若知识页与原始证据冲突，先修知识页
3. 若版本不一致，显式写出适用范围

## 5. 多来源调查仲裁

多来源调查、客户回复或高风险排障必须先仲裁再回灌：

1. 列出一致点：哪些结论被官方资料、本地知识页、Community 或 Case 共同支持
2. 列出冲突点：哪些来源互相矛盾，按 `官方 PDF / 源码 > 官方 README > 本地知识页 > Community/KBA/Case > 推断` 判断
3. 列出缺口：还缺日志、版本、命令输出、复现步骤还是原始文档页码
4. 标注置信度：高 / 中 / 低，并说明证据层级
5. 判断是否回灌：只有稳定、可复用、边界清楚的结论才进入 FAQ / playbook / parameters

Community / Case 经验可以进入 digest；只有被 Tier 1 证据或稳定复现支持后，才能作为标准答案写入 FAQ 或参数表。

## 6. 缺口处理

- 没有证据时不输出精确参数
- 优先把缺口改写成“还需要哪份资料 / 哪个命令输出”
- 推断内容必须标 `【推断/经验】`
