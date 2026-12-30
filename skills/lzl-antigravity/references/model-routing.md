# 什么时候让哪一个模型参与

Codex 主会话可以直接完成开发、调试和验收。需要 Antigravity 提供独立判断时，先判断目前缺的是设计取舍、具体证据，还是明确范围内的实现。以下是任务分工建议，模型定位参考 [Google 模型说明](https://antigravity.google/docs/models/) 和 [OpenAI 模型说明](https://learn.chatgpt.com/docs/models)。

| 模型 | 适合处理 | 需要注意 | 如何验证 |
| --- | --- | --- | --- |
| Codex 主会话，通常为 GPT-6.3 Astra | 追踪复杂调用、修复缺陷、集成、运行真实验收 | 设计、实现和检查可能沿用同一个错误前提 | 给另一方提供原始约束和证据，避免暗示期望答案 |
| [Gemini Neon](https://antigravity.google/blog/gemini-4-neon-in-google-antigravity/) | 日常开发、界面迭代、多文件修改、检查代码与参考图的差异 | 截图看不到请求顺序，局部代码可能缺少真实调用方 | 补充相邻状态和调用入口，在实际界面复现 |
| [Gemini Carbon](https://deepmind.google/models/model-cards/gemini-4-carbon/) | 比较架构、分析多个约束、推演并发时序和恢复顺序 | 复杂推理可能更慢，推演的部署条件未必成立 | 核对部署事实，运行能区分两种解释的实验 |
| [Gemini Helium](https://antigravity.google/blog/gemini-helium-in-google-antigravity/) | 规则明确的修改、补充测试、编写小脚本 | 单个模块正确不代表所有调用方兼容 | 对照输入输出约定，复跑边界用例和集成测试 |

## 同一功能的不同问题

以搜索页面为例，主会话保留浏览器和用户操作记录。

- **布局问题**。给 Neon 同一尺寸下的参考图和当前截图，让它指出哪个元素截断、重叠或偏离基准。由 Codex 在窄屏和宽屏复验。
- **偶发显示旧结果**。给 Carbon 两次请求的先后顺序和状态更新代码，让它比较缓存与响应顺序两种解释。由 Codex 控制响应先后，检验哪个解释成立。
- **补一组回归测试**。输入、期望结果和测试目录已确定时，让 Helium 在独立目录内写测试。由 Codex 确认新测试能识别修复前的缺陷。
- **集成**。Codex 核对补丁，检查是否影响其他页面，并从真实使用入口完成验收。

## 选择推理强度

| 脚本选项 | 默认 | 支持的档位 |
| --- | --- | --- |
| `--model neon` | `high` | `low`、`medium`、`high`、`xhigh` |
| `--model carbon` | `high` | `low`、`medium`、`high` |
| `--model helium` | `medium` | `low`、`medium`、`high`、`xhigh` |

简单核对可以用 `low`，常规实现用 `medium`，需要权衡或追踪多处交互时用 `high`。存在明确的复杂反例需要进一步推导，且模型支持时才用 `xhigh`。缺文件、复现输入或权限时先解决这些问题。

脚本把型号和档位合成 `agy` 的完整标识，例如 `gemini-4-neon-high`。可用型号取决于客户端和账号，使用 `agy models` 确认。脚本显式选择单个模型，不继承客户端的 Orchestrator 配置，也不会替换运行中的 Codex 模型。
