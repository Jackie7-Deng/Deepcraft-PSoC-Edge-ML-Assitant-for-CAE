# Investigation Report: ML Converter failure causes and checks

**日期**: 2026-04-27  
**状态**: reviewed  
**作者**: AI assistant  
**适用平台**: PSoC Edge E8x  
**相关版本**: DEEPCRAFT Model Converter / ModusToolbox / TensorFlow / Keras / unknown

> 历史说明：本报告形成于 Jira RD 接入前的测试阶段；其中 Jira blocked 状态仅反映当时工作区状态，不代表当前状态。

## 1. Intake Summary

- 任务类型：真实 MCP 检索测试 / Community 调查 / Case 调查 / 多来源调查
- 用户问题：ML converter 失败通常有几种原因，需要检查哪些条件
- 平台 / 板卡：PSoC Edge E84 / E8x
- 工具链 / 版本：搜索结果涉及 ModusToolbox 2025.4.0、2025.8、tools_3.6 / tools_3.7、DEEPCRAFT Model Converter 5.x、TensorFlow 2.15 / 2.16+ / 2.17 / 2.19
- 允许来源：用户明确要求 Case 和 Community 同时搜索
- 不可用来源：Jira 在该次测试对应的工作区状态下未接入；未执行 Jira 查询

## 2. Source Selection

| 来源 | 是否使用 | 目的 | 状态 |
|------|----------|------|------|
| local knowledge / docs / indexes | no | 本轮用户要求真实 MCP 测试，未做本地官方交叉引用 | not_run |
| Community | yes | 查找公开现场经验 | `results_found` |
| Case | yes | 查找私有历史 case 与支持建议 | `results_found` |
| Jira | no | 该次测试对应的工作区当时未接入 | `MCP_BLOCKED:jira:not_configured` |

## 3. Evidence Collected

### Community Evidence

- `Community:Building Computer Vision Project https://community.infineon.com/t5/ModusToolbox/Building-Computer-Vision-Project/td-p/1186506`
- query variants：`PSoC Edge DEEPCRAFT Model Converter error model format`
- read targets：`https://community.infineon.com/t5/ModusToolbox/Building-Computer-Vision-Project/td-p/1186506`
- stop reason：`results_found`
- result count：5
- result quality score：0.52

关键摘录：

- 用户在 E84 Eval Kit 上部署 DEEPCRAFT object detection model，旧教程说替换 `model` folder 中的 C/H 文件，但实际工程结构变成 `mtb_ml_gen/mtb_ml_models`，替换后 build 出错。
- Infineon 回复要求确认模型来源、input data type / size，并提醒 PSoC Edge 部署模型必须 quantized 且为 `int8x8` 格式。
- Accepted solution 建议使用更新后的 DEEPCRAFT developer portal 流程，以及 DEEPCRAFT Deploy code examples；生成 `model.c` / `model.h` 后替换项目 `models` 目录中的示例模型文件。
- 需要检查 `model.c` 是否引用正确的 `model.h` header；使用 GUI 时可从 Eclipse Quick Panel 打开 `project.byom` 以生成正确输出目录。

### Case Evidence

- `Case:IFX-250917-1848953`
- matched subject：`Macnica / TEAC / IC Recorder, etc. / PSOC Edge E84 / DEEPCRAFT Model Converter / #21306198`
- query variants：`PSoC Edge DEEPCRAFT Model Converter error`、`ml converter`
- stop reason：`results_found`
- result quality score：0.91

关键摘录：

- 客户使用 TensorFlow 模型部署到 PSoC Edge，问题集中在 TensorFlow / Keras 格式支持。
- Case 中多次说明：TensorFlow 2.16 起默认生成 Keras 3；当工具链只支持 Keras 2 时，可能出现 `InputLayer` / `batch_shape` / `Unrecognized keyword arguments` 这类模型加载失败。
- 历史建议包括确认客户实际 TensorFlow/Keras 版本，临时使用 TensorFlow 2.15，或在脚本中设置 legacy Keras workaround；该 workaround 不是正式保证，需要客户验证。
- Case 提到 Model Converter 与 ML Configurator 底层能力接近，应查 Model Converter 的 supported model formats / supported layers and operators。

- `Case:IFX-260318-2069803`
- matched subject：`PSOC Edge E84 Eval Deploy Vision Model`
- stop reason：`results_found`

关键摘录：

- 客户使用 DEEPCRAFT Model Converter / DEEPCRAFT Studio 生成模型后集成到 ModusToolbox Deploy Vision 工程，遇到 model file、project structure、missing libraries、linker memory、include path 等问题。
- 支持建议确认 `model.c` / `model.h` 文件名，先 build default project，再加入自定义模型文件。
- 如果出现 `fatal error: ... viv_dc_hardware.h: No such file or directory`，支持判断类似 include/path 或工程移植问题，可先检查 header 是否存在、Makefile include 路径、默认工程是否能通过。
- 如果出现 linker `cannot move location counter backwards`，支持判断模型文件可能过大，SRAM 不足，建议考虑移动到 SOCMEM 区域。
- 如果出现 `bsp core-make recipe-make not found`、`make eclipse` 失败，建议在 Modus Shell / project terminal 中运行 `make getlibs`，必要时使用新 workspace / import existing application，并排查 `.modustoolbox/global` 中的 git lock。

## 4. Evidence Arbitration

### 一致点

- Model Converter / deploy 失败不只有一种根因，通常需要分层检查：模型格式、量化、输入 shape/type、工具版本、生成文件集成、项目依赖、路径/include、linker memory。
- Community 与 Case 都指向 `model.c` / `model.h`、工程结构和默认 project 先 build 通过的重要性。
- Case 与 Community 都显示 PSoC Edge 自定义模型部署应以更新后的 DEEPCRAFT Deploy workflow / code example 为准。

### 冲突点

- Community 主要是公开经验帖，能说明实际用户遇到的 project structure 和 int8x8 检查点，但不能作为官方规格。
- Case 包含内部支持建议和版本背景，但仍需要和本地官方 supported formats / supported layers 文档交叉引用后，才能写成正式规格性答复。

### 缺口

- 本轮没有读取本地官方文档或网页镜像，因此还需要交叉检查 `ingest/html/deepcraft-model-converter_additional-resources_supported-model-formats.md`、`ingest/html/deepcraft-model-converter_additional-resources_supported-layers-operators.md` 等本地证据。
- 若面对具体客户问题，还需要客户提供完整 converter error、TensorFlow/Keras version、model file、Python export script、input shape/type、工具版本、完整 build log。

### 置信度

中：Case 和 Community 对常见检查方向一致，但本轮回答未补 Tier 1 官方文档交叉引用，所以不能作为最终规格性答案。

## 5. Conclusion

基于本次真实 MCP 调查，ML / DEEPCRAFT Model Converter 失败常见原因可以归为：

1. TensorFlow / Keras 版本不兼容，尤其 TensorFlow 2.16+ 默认 Keras 3 与旧工具链支持范围不匹配。
2. 模型格式、layer/operator 或 converter supported model formats 不匹配。
3. PSoC Edge 部署模型未满足 quantized `int8x8`、input data type / size 等条件。
4. `model.c` / `model.h` 文件名、header 引用、输出目录或工程结构不匹配。
5. ModusToolbox 工程依赖未完整拉取，例如 `make getlibs`、`make eclipse`、`bsp core-make recipe-make`、`device-db` git lock 等问题。
6. 自定义模型过大导致 CM55 linker / SRAM 布局失败，需要检查 memory placement / SOCMEM。
7. include path、BSP、graphics / generated source 组件缺失，导致 header not found 或 `cy_graphics.h` 相关错误。

## 6. Recommended Answer

如果客户说 ML Converter 失败，建议先不要只看 converter 本身，而是按以下顺序收集信息：

1. 模型来源：DEEPCRAFT Studio、TensorFlow、Keras、TFLite；确认 TF/Keras 版本。
2. 模型格式：是否属于当前 Model Converter 支持格式，是否包含 unsupported layer/operator。
3. 部署约束：PSoC Edge 是否使用 quantized `int8x8`，input shape / type / size 是否明确。
4. 生成文件：`model.c` 是否 include 正确 `model.h`，文件是否放到当前 code example 期望目录。
5. 工程基线：默认 DEEPCRAFT Deploy project 是否能 build / program，通过后再加入自定义模型。
6. 依赖状态：运行 `make getlibs`，检查 `mtb_shared`、BSP、device-db、git lock、网络和 workspace。
7. 内存与链接：若出现 linker location counter 或 SRAM 不足，检查模型大小和 memory placement。
8. 日志：提供完整 converter error、build log、工具版本、model file 和生成脚本。

## 7. Backfill Decision

- 是否回灌：建议 yes，但需要先补本地官方文档交叉引用。
- 目标文件：`knowledge/community_digest.md`、`knowledge/troubleshooting_playbook.md`、必要时 `knowledge/faq.md`
- 回灌理由：Case / Community 都显示该类问题高频且有明确排查顺序。
- 保留来源：`Community:Building Computer Vision Project`、`Case:IFX-250917-1848953`、`Case:IFX-260318-2069803`、本报告路径 `investigation_reports/20260427-ml-converter-failure-mcp-test.md`

## 8. Follow-up

- 需要补充本地官方证据：supported model formats、supported layers/operators、deploy model using code example。
- 建议下一步运行本地 RAG / grounded answer，补齐 Tier 1 / Tier 2 引用后再写客户正式答复。
