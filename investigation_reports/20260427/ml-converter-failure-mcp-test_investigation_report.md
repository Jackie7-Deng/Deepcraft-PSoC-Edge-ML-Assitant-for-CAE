# Investigation Report: ML Converter failure causes and checks

**日期**: 2026-04-27  
**状态**: reviewed  
**适用平台**: PSoC Edge E8x  
**来源**: Community + Case MCP / Playwright search-read test

> 历史说明：本报告形成于 Jira RD 接入前的测试阶段；其中 Jira blocked 状态仅反映当时工作区状态，不代表当前状态。

## Intake Summary

- 用户问题：ML converter 失败通常有几种原因，需要检查哪些条件
- 用户已明确选择来源：Case 和 Community 同时搜索
- 未使用来源：Jira / internal-docs
- Blocked sources（历史状态）：`MCP_BLOCKED:jira:not_configured`、`MCP_BLOCKED:internal-docs:not_configured`

## Sources Used

| Source | Query / Target | Status |
|--------|----------------|--------|
| Community | `PSoC Edge DEEPCRAFT Model Converter error model format` | `results_found` |
| Case | `PSoC Edge DEEPCRAFT Model Converter error` / `ml converter` | `results_found` |

## Evidence

### Community

- `Community:Building Computer Vision Project https://community.infineon.com/t5/ModusToolbox/Building-Computer-Vision-Project/td-p/1186506`
- Relevance: PSoC Edge E84 custom DEEPCRAFT model deployment, project structure mismatch, `model.c` / `model.h` replacement, build errors.
- Quote: "the model must be quantised and in int8x8 format."
- Quote: "Generate your model.c and model.h files using the DEEPCRAFT Model Converter ... Replace the example model files in the project's models directory..."
- Limitation: Community is field evidence and must be cross-checked with official supported-format / supported-layer docs.

### Case

- `Case:IFX-250917-1848953`
- Relevance: TensorFlow / Keras compatibility and Model Converter / ML Configurator model loading failures.
- Quote: "Starting from TensorFlow 2.16, it generates Keras 3 format by default."
- Quote: "we currently only support Keras 2 format."
- Quote: "Currently we only support the TensorFlow models generated with version between 2.4.0 and 2.15.0."
- Limitation: Case is historical support evidence; official docs must be checked before customer-facing specification claims.

- `Case:IFX-260318-2069803`
- Relevance: PSoC Edge E84 Deploy Vision custom model integration, missing libraries, linker memory, include path failures.
- Quote: "model.c and model.h are the correct file names"
- Quote: "your linker error cannot move location pointer backwards was because your model files were large in size, and SRAM did not have enough space."
- Quote: "run the make eclipse and make getlibs commands in the project terminal."
- Limitation: Case is still `Pending Customer`; some findings are troubleshooting guidance, not final closed root cause.

## Findings

Common failure buckets:

1. TensorFlow / Keras version mismatch, especially TensorFlow 2.16+ defaulting to Keras 3.
2. Unsupported model format, layer, or operator.
3. Missing quantization or incorrect input type / input size for PSoC Edge deployment.
4. Wrong generated file names, header references, output directory, or project structure.
5. Missing ModusToolbox dependencies, failed `make getlibs`, failed `make eclipse`, or git lock in `.modustoolbox/global`.
6. Model too large for SRAM / linker layout, requiring memory placement review.
7. Include path / BSP / graphics component missing headers.

## Confidence

Medium. Community and Case agree on practical troubleshooting buckets, but Tier 1 local official evidence still needs cross-check before writing a final customer specification answer.

## Backfill Decision

Suggested but not yet performed. Ask user before backfilling to:

- `knowledge/community_digest.md`
- `knowledge/case_digest.md`
- `knowledge/troubleshooting_playbook.md`
