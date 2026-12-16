---
name: lzl-goole-flow
description: |
  Google Flow（flow.google.com）与 Google Flow Music（flowmusic.google）创作与自动化总控指南。
  默认首选 `ego-browser` 直操官网以第一时间使用最新模型与完整交互（Nano Banana 3 生图/局部改图/拆层/SVG、Omni 1.2 Flash 与 Veo 3.1 Lite 视频、60 秒新版 Flow Agent 导演模式、Lyria 4 音乐共创与分轨编辑），辅以 `gflow-cli`（MCP/CLI）做 0 浏览器查余额/退役检查与静默大批量任务。
  Use when the user asks to generate, edit, decompose, or upscale images/SVGs/videos/music via Google Flow, goole flow, Flow Agent, Flow Music, Nano Banana 3/2.1, Omni 1.2, Veo 3.1, or Lyria 4.
  不用于：纯 Gemini API SDK 应用开发（改用 `gemini-api-cli`）或纯本地离线剪辑转码（直接用 `ffmpeg`）。
---

# Google Flow 创作与自动化指南（`lzl-goole-flow`）

> 核心原则：**Ego 直操官网为主（Day-0 用最新模型与全交互）+ `gflow-cli` 为辅（秒查账与静默批量）+ 交付后默认关闭 Ego 标签页**。

---

## 1. 双通道优先级与分工

| 通道 | 定位 | 适用场景 |
|---|---|---|
| **🥇 主通道：`ego-browser` 直操官网** | **默认首选**（操作前先跑 `ego-browser skill` 读当期 API） | 日常生图/局部改图/拆层/分层 SVG、单镜头生视频/编辑/放大、**60 秒新版 Flow Agent**、**Lyria 4 音乐共创（`flowmusic.google`）**，以及任何刚上新的官方模型/面板 |
| **🥈 辅助通道：`gflow-cli`（MCP 优先，CLI 兜底）** | **提效外挂** | ① 0 浏览器秒查余额与模型退役状态（`gflow_get_credits` / `gflow_list_models`）；② 无头静默大批量生图或 `movie.toml` 多镜头批产；③ 用户显式要求走 CLI/MCP |

> **禁用提示**：未加载 `gflow-cli` MCP 时再退回 `gflow ... --json`；`gflow_generate_audio` 底层调 ElevenLabs 音效，**不是** Google Lyria 4。

---

## 2. 四大创作域一秒路由表

| 创作需求 | 官方入口 | 首选最新模型 / 模式 | 执行通道 |
|---|---|---|---|
| **生图 / 局部改图 / 拆层 / 可编辑 SVG** | `https://flow.google.com/`（Image Editor） | **Nano Banana 3**（复杂排版/图文开 Thinking；支持 14 参考图、拆层、SVG、最高 8K）；日池耗尽降级 **Nano Banana 2.1** | 🥇 `ego-browser`（大批量静默跑图可用 `gflow-cli`） |
| **单镜头视频 / 视频重绘 / 续写 / 放大** | `https://flow.google.com/`（Classic Video） | **Omni 1.2 Flash**（3–15s 逐秒、原生音画同步、7 参考图、唯一支持视频局部编辑）或 **Veo 3.1 Lite**（稳健高批产首尾帧） | 🥇 `ego-browser`（无头批产/查账可用 `gflow-cli`） |
| **15–60 秒多镜头完整短片**（剧本+分镜+旁白+配乐+Logo动效） | `https://flow.google.com/`（**Flow Agent**） | **Flow Agent**（**Deep Thinking** / Standard + 原生 Lyria 配乐） | 🥇 **仅 `ego-browser`**（`gflow-cli` 不支持） |
| **独立音乐 / BGM / 哼唱作曲 / 分轨编辑 / 保旋律改词** | **`https://flowmusic.google/`**（Google Flow Music） | **Lyria 4**（45s–5min 48kHz、Song Plan、Stem 编辑、段落重绘） | 🥇 **仅 `ego-browser`**（严防误进非官方 `.app` 站） |

---

## 3. 动态追新与退役黑名单

1. **实时扫描而非死记硬背**：通过 Ego 打开页面后，务必先用 `page.snapshot()` 展开模型下拉菜单读取当前最新可用模型；若官网已上新代际（如更新版 Nano Banana / Omni / Veo / Lyria），按「最新非退役优先」原则选用并向用户说明。
2. **退役与禁用黑名单（截至 2026-12）**：
   - ❌ `Nano Banana Pro`（`GEM_PIX_2`，2026-12-22 退役，菜单逐步隐藏）
   - ❌ `Imagen 4`（`IMAGEN_3_5`，已从 Flow 菜单移除）
   - ❌ `Omni Flash`（`omni_flash`）、`Veo 3.1 Fast`（`veo_3_1_fast`）、`Veo 3.1 Quality`（`veo_3_1_quality`）（均已于 2026-12-07 退役）

---

## 4. 七条不可违背红线

1. **付费渲染前先查账并确认**：Ultra 月度 25,000 积分（不结转）。视频生成、4K 放大与 Flow Agent 实际渲染均扣积分；开跑前先调 `gflow_get_credits` 或读取网页积分报价，大额或首次批产需用户确认。
2. **Flow Agent 两段式审批闸门**：Flow Agent 规划免费、渲染扣费。首轮指令**必须明确要求“仅输出分镜脚本、旁白与预估镜头数，禁止直接渲染”**；用户确认后再放行生成；返工只下达“单镜头/单标题卡局部替换”指令，严禁整片重跑。
3. **Lyria 4 先审蓝图后精修**：生成前先审阅/修改 Pre-Generation Song Plan；局部不满时优先用 **Targeted Inpainting（段落重绘）** 或 **Stem Editing（分轨替换）**，避免盲目整首重抽。
4. **严禁对计费提交盲目重试**：
   - Ego 遇超时/网络抖动，先 `snapshot()` 检查项目网格是否已出现新任务，**绝不直接再点一次 Generate**；
   - `gflow-cli` 报错必读 `charged`（`no`/`maybe`/`yes`）与 `next_action`，凡 `next_action="reconcile"` 或 `charged != "no"` **绝不重发**。
5. **只下载原画/原片/无损音轨**：严禁直接抓网格预览缩略图（`lh3.googleusercontent.com`）。必须点开作品 **Download 菜单**（选 `Original` / `2K` / `1080p` / 无损音频），提前挂 `page.waitForEvent("download")` 并在**同一轮脚本内** `download.saveAs()` 落盘。
6. **遇登录/验证码/条款弹窗立即人工交棒**：调用 `await task.handOff()` 并停止当前回合提示用户操作，**绝不绕过登录、2FA、reCAPTCHA 或首次上传版权确认**；用户确认后用 `takeOverTaskSpace(id)` 原地接管。
7. **真实文件验收 + 默认关闭页面**：图片落盘后用 `read_file` 看图验收构图/文字/比例，音视频核验真实体积与 `ffprobe`/播放状态；全部确认完成后，在独立收尾脚本中调用 **`await task.finish({ keep: [] })`** 关闭 Ego 标签页（仅当用户明确要求留页面继续手调时传 `keep: ["p1"]`）。

---

## 5. 标准五步执行 SOP（Ego 主线）

1. **定域与准备**：对照第 2 节路由表确定产品入口与模型；涉及积分消耗时先秒调 `gflow_get_credits` 核对余额；整理所有本地参考图/音频的**绝对路径**（正斜杠 `/`）。
2. **打开/续接单 Space**：阅读 `ego-browser skill` 确认当期 API，用文件工具写 UTF-8 `.mjs` 脚本（见 [ego-flow-playbook.md](references/ego-flow-playbook.md)）启动或复用同一 `TaskSpace`，打开官网后先 `snapshot()` 核验登录态与实时模型菜单（未登录则 `handOff`）。
3. **配置与闸门确认**：
   - *Classic 图/视频*：选最新非退役模型与画幅，按需传参考图或 `@Character`，提交前核对页面报价；
   - *Flow Agent / Lyria 4*：发送结构化 Brief，锁定“先出分镜/曲式蓝图并确认后再渲染”闸门。
4. **单次提交与原件落盘**：点击生成后轮询页面可观测完成状态（不设盲等死循环、不重复点提交）；生成完成立即通过 Download 菜单触发浏览器下载并 `saveAs()` 到目标目录。
5. **验收与收尾关闭**：核验磁盘文件真实可用，再运行收尾脚本 `await task.finish({ keep: [] })` 关闭页面；向用户汇报产物路径、所用模型、消耗积分与剩余余额。

---

## 6. 参考手册索引（按需读取）

- **Ego 实操剧本与代码模板**：[references/ego-flow-playbook.md](references/ego-flow-playbook.md)（Windows PowerShell `.mjs` 规范、单 Space 续跑/交棒/关闭、上传/提示词/下载代码片段、Flow Agent 与 Lyria 4 操作模板）
- **最新模型能力与省钱配方**：[references/models-and-recipes.md](references/models-and-recipes.md)（NB3/NB2.1/Omni 1.2/Veo 3.1 Lite/Lyria 4/Flow Agent 参数与配额、`360p 抽卡 + 1080p 免费放大`、拆层与 SVG 配方）
- **gflow-cli 辅助通道手册**：[references/gflow-cli-sidecar.md](references/gflow-cli-sidecar.md)（MCP 工具清单、CLI 专属能力、参数互斥与 `exit 36`/`45`/`47`/`80` 排障、`charged`/`next_action` 对账表）
