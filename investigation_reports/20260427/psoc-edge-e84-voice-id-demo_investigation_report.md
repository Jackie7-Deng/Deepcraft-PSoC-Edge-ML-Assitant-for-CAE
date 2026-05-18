# PSoC Edge E84 Voice ID / 声纹识别 Demo Investigation Report

## 1. Intake Summary

- Date: 2026-04-27
- Task type: customer reply / demo availability check / integration-document check
- Product / platform: PSOC Edge E84, `PSOC_Edge_DEEPCRAFT_Audio_Enhancement`
- Customer question: 是否有 PSOC Edge E84 现成声纹识别 / Voice ID demo，以及是否有把声纹识别合入 `PSOC_Edge_DEEPCRAFT_Audio_Enhancement` 的操作文档。
- Expected output: direct customer-facing answer

## 2. Source Selection

| Source | Selected | Status | Notes |
|--------|----------|--------|-------|
| Local knowledge / README / web mirrors | Yes | Completed | Local-first search completed. |
| Case | Yes | Completed | User selected Case only for MCP supplement. |
| Community | No | Not queried | Not selected by user. |
| Jira | No | Not queried | Not selected. |
| Internal docs | No | Not queried | Not selected. |

## 2.1 MCP Health / Session Check

- Browser CDP health: OK
- CDP endpoint: `http://127.0.0.1:9222/json/version`
- Case session: usable, Dynamics search and case detail read succeeded.

## 3. Evidence Collected

### 3.1 Local Evidence

#### Audio Enhancement Example

- Source: local README
- File: `docs/readmes/README_Audio_Enhancement.md`
- Relevant lines: 28-44, 160-169
- Verbatim quote:
  - "This code example demonstrates how to process audio data using Infineon's DEEPCRAFT™ Audio Enhancement (AE) solution..."
  - "AFE components – such as Beam Forming, Noise Suppression, AEC/Echo Suppression, Dereveberation, and High Pass filters"
- Relevance: Confirms `PSOC_Edge_DEEPCRAFT_Audio_Enhancement` is an audio front-end / enhancement example, not a speaker recognition / voiceprint example.
- Limitation: It may provide audio pipeline context, but no local evidence shows a Voice ID model integrated into it.

#### Voice Assistant Deployment Example

- Source: local README
- File: `docs/readmes/README_Voice_Assistant_Deployment.md`
- Relevant lines: 25-35, 90-107
- Verbatim quote:
  - "deploy DEEPCRAFT™ Voice Assistant (VA) models to detect wake words and spoken commands using natural language"
  - "To customize the wake word and commands, use the DEEPCRAFT™ Voice-Assistant Cloud tool..."
- Relevance: Confirms available voice-related E84 example is wake word / command recognition, not Voice ID / voiceprint.
- Limitation: "Voice Assistant" should not be presented as a ready-made voiceprint / speaker identification demo.

#### Ready Models Catalog

- Source: local knowledge
- File: `knowledge/ready_models_catalog.md`
- Relevant lines: 28-60
- Verbatim quote:
  - "Baby Cry Detection", "Cough Detection", "Direction of Arrival (audio)", "Factory Alarm Detection", "Siren Detection", "Snore Detection"
  - "PSoC Edge 的 `Deploy Model: Audio / Motion / Radar` 示例入口"
- Relevance: Local Ready Model evidence includes audio event / direction models, not speaker recognition / voiceprint.
- Limitation: Catalog only reflects the workspace's locally indexed evidence.

#### Deploy Model Audio Entry

- Source: local web mirror
- File: `ingest/html/deepcraft-studio_deployment_deploy-models-supported-boards_deploy-model-PSOC-6-PSOC-Edge.md`
- Relevant lines from search result: 31-35
- Verbatim quote:
  - "The following code examples are available for PSOC™ Edge in ModusToolbox™:"
  - "DEEPCRAFT™ Studio Deploy Model: Audio"
- Relevance: Confirms a generic PSoC Edge audio model deployment path exists.
- Limitation: This is not evidence of a released Voice ID demo or an Audio Enhancement merge guide.

### 3.2 Case Evidence

#### IFX-251111-1909794

- Source: Case
- Query used:
  - `PSoC Edge E84 speaker recognition voiceprint Audio Enhancement`
  - `Voice ID`
  - `psoc edge e84 voice`
- Case number: `IFX-251111-1909794`
- Subject: `询问_PSoC Edge E84_Voice ID demo`
- Customer problem quote:
  - "在Infineon官网上有看到PSoC Edge E84 EVB有关Voice ID的介绍影片... 在MTB中没有看到关键字Voice ID, 请问这个应该要用哪一个project?"
- Support quote:
  - "Voice ID 这个demo 还在内部调试中， 还没有正式release."
  - "这个项目现在还处于demo 阶段， 具体什么时候能发布和上Modus 还没有计划。"
- Relevance: Directly answers the availability question for PSoC Edge E84 Voice ID in ModusToolbox.
- Limitation: Case is closed, but no public release date or integration instruction was provided in the discussion.

## 4. Evidence Arbitration

- Consistent points:
  - Local docs do not show a released PSoC Edge E84 voiceprint / Voice ID code example.
  - Local ModusToolbox-visible voice example is Voice Assistant deployment for wake word and spoken command recognition.
  - Case evidence directly states Voice ID is internal / demo-stage and not formally released, with no ModusToolbox release plan.
- Conflict points:
  - Marketing/demo video exists, but it does not imply a released ModusToolbox project.
- Missing information:
  - No public operation document found for merging Voice ID / speaker recognition into `PSOC_Edge_DEEPCRAFT_Audio_Enhancement`.
  - No release timeline found.
- Confidence: High for "no released ModusToolbox Voice ID demo found"; Medium-High for "no merge guide available", because only local docs and selected Case source were checked, not Community.

## 5. Recommended Customer Answer

目前看，PSoC Edge E84 的 Voice ID / 声纹识别 demo 还不是一个已经正式发布到 ModusToolbox 的现成 code example。内部 Case 中针对同类问题的答复是：Voice ID demo 仍在内部调试 / demo 阶段，尚未正式 release，也没有明确什么时候会上 ModusToolbox。

在 ModusToolbox / 本地公开资料中能找到的相关工程主要有两类：`PSOC_Edge_DEEPCRAFT_Voice_Assistant_Deployment`，用于 wake word / spoken command recognition；以及 `PSOC_Edge_DEEPCRAFT_Audio_Enhancement`，用于 Beam Forming、Noise Suppression、AEC、Dereverberation、High Pass Filter、AGC 等音频前端增强。这两者都不是现成的声纹识别 / speaker identification demo。

也没有找到把 Voice ID / 声纹识别直接合入 `PSOC_Edge_DEEPCRAFT_Audio_Enhancement` 的公开操作文档。若客户目标是语音命令识别，建议从 `PSOC_Edge_DEEPCRAFT_Voice_Assistant_Deployment` 开始；若目标是识别说话人身份，则需要作为自定义音频 ML / speaker recognition 项目评估，不能按已有 Audio Enhancement 文档直接保证可合入。

## 6. Backfill Decision

- Decision: Do not backfill automatically.
- Reason: The strongest new evidence is from a private Case. Knowledge backfill should be confirmed by the user and should avoid exposing private customer details. A sanitized FAQ entry could be added later if approved.
