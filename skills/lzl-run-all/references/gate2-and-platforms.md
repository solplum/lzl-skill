# 门2 多平台驱动分流与判定通则（lzl-run-all）

> 本文件由 [SKILL.md](../SKILL.md) 按需拆分，在执行门2（界面层复测、`ui` 模式或 `full` 模式第 6 步）前必读。

## 多平台驱动分流

清单 `target.platform`（默认 `web`）决定门2 执行通道；`target.app` 可携带驱动参数（包名/入口 Activity/可执行文件路径等自由字段，AI 驱动层读取）：

| platform | 通道 | 工具与要点 |
|----------|------|-----------|
| web | run.py 脚本驱动 | `--gate ui`（Playwright Chromium），`ui_base` 必填 |
| android | AI 驱动 | android-emulator MCP：`android_build_and_run` 装启 / `android_ui_describe` 读树 / `android_ui_tap`·`android_ui_swipe` / `android_ui_type_text` / `android_screenshot` / `android_logs` |
| flutter | AI 驱动 | 同 android（跑在模拟器上）；已有 integration_test 的直接用 cli 步骤跑 `flutter test` |
| desktop | AI 驱动 | computer-use MCP（截图/点击/键入） |
| cli | 无门2 | 纯命令行目标用 cli 步骤；门2 记 N/A 并披露 |

### AI 驱动通道规则（铁律 8）

- `run.py` 会拒绝非 web 平台的 `--gate ui` 并指路到这里；由你照同一份 manifest 的 ui/fork 步骤逐路径驱动。
- 动作映射：`goto`→启动应用/切页；`click`→tap（先 ui_describe/截图定位）；`fill`→type；`expect_visible`→ui_describe 找元素；`text_contains`→屏幕文本；fork `read:"$page"` → 读当前屏文本。
- 路径枚举与探针语义不变：照常全组合、照常注入异常探针。
- 每条路径建 `<项目>/tests/fullflow/reports/<时间戳>_ui/artifacts/agent-ui/<runID>/`，落截图 + UI 树 + 日志摘录；结果按 `results.json` 单 run 同构手写进 `agent_results.json`，最后并入总结论。

## 门2 判定通则（web 脚本通道与 AI 驱动通道通用）

- **内容级断言**：产物由 AI/LLM 生成界面内容的应用（LLM 回答渲染、AI 生图、AI 摘要卡等），「页面渲染成功」≠ PASS——页面/屏幕文本命中自述失败文案（「弄错了」「抱歉」「无法」「未找到」「搜索失败」等）判 FAIL；断言粒度存疑时读内容语义再下判，别只看元素存在。
- **概率性路径复跑**：依赖外部服务的路径（联网搜索/第三方 API/LLM 调用）默认复跑 2–3 次取多数，一次通过不计稳；复跑后仍偶发失败 → 记挂账，并在根因分析按归因纪律下结论。
- **单测/逻辑链锁定 ≠ 端到端正确**：解析器正确、链路通是门1 的事；门2 的职责恰恰是抓「链路通但结果错」——别拿门1 证据给门2 放行。
- **流式完成度**：流式/AI 输出路径必须断言「输出完整」——完整性以「API 全文对照」为权威判据，由 AI 编排层在门2 收尾直调同输入 API 执行（`run.py` 的 save 只在门1 生效且门1/门2 分进程，跨门对照做不进清单）；纯前端流式取不到 API 全文时由 AI 读屏全文做收尾语义判断并落证。「文本停止增长」不得单独作为完整判据（实证：问世/中医流式中断）；首字延迟被用户抱怨过的目标加首字时间实测断言；思考混进正文/被 TTS 念出（`<think>`、reasoning 内容进正文或转写）判 FAIL。对照口径、证据落法与阈值见 [experience-audit.md](experience-audit.md) C 节。
- **有状态客户端（IM/长连接/流式通道）**：门1 单请求探针覆盖不了重连重放与并发——由 AI 编排层补场景（移动端走 AI 驱动通道，web 目标用浏览器工具手工驱动）：断开→重连→断言无消息重复渲染（同 ID 只出现一次，DB 一条不算过）；并发 N 发→断言无重复副作用；计费/额度/库存类流程加边界数据形态探针（空账单/零余额）与账面守恒断言（预扣=实扣，cli 步骤查库对比）。后端 API 幂等全绿不代表前端幂等——单端点重放只走双通道中的一路。
- **配置矩阵覆盖**：agent/模型/skill 绑定类目标，每个配置组合（含空配置=零绑定技能、AI 自触发、运行期外部资产如上传包词表过滤器）至少一条路径覆盖；「静默不响应」判 FAIL——等待超时无任何输出即 FAIL，无错误码无失败文案也算失败。
- **设备层级策略**：模拟器先穷尽（业务流/状态机/几何布局/内容断言，模拟器截图肉眼可见的问题不允许漏到真机）；真机是否必抽、抽哪些面以 [device-matrix.md](device-matrix.md) 判据表为准，真机走 AI 驱动 + 铁律 8 证据，报告披露格式同见该文件。
- **音视频人耳终验**：响度/听感/起播完整性自动化断不了——音视频功能（语音通话/TTS/播放/录音）门2 结论标注「待人耳终验」即挂账（铁律 9）不得记全绿；详述与披露格式见 [device-matrix.md](device-matrix.md)。
