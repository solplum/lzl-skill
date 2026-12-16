# lzl-google-flow

> **Google Flow（`flow.google.com`）与 Google Flow Music（`flowmusic.google`）全模态创作指南**
> 主通道采用 **`ego-browser` 直操官网**（Day-0 第一时间使用最新模型与完整网页交互），辅以 **`gflow-cli`（MCP / CLI）** 做 0 浏览器查余额、退役检查与静默大批量任务，交付验收后默认关闭 Ego 标签页。

---

## 四大创作域与双通道分工

| 创作需求 | 官方入口 | 首选最新模型 / 模式 | 执行通道 |
|---|---|---|---|
| **生图 / 局部改图 / 拆层 / 可编辑 SVG** | `https://flow.google.com/` | **Nano Banana 3**（Thinking 档位、14 参考图、Image Layers、SVG Layers、最高 8K）；备选 **Nano Banana 2.1** | 🥇 `ego-browser`（大批量静默可用 `gflow-cli`） |
| **单镜头视频 / 视频编辑 / 续写 / 放大** | `https://flow.google.com/` | **Omni 1.2 Flash**（3–15s、原生音频、7 参考图、`360p` 抽卡 + `1080p` 免费放大） / **Veo 3.1 Lite** | 🥇 `ego-browser`（无头批产/查账可用 `gflow-cli`） |
| **15–60 秒多镜头完整短片** | `https://flow.google.com/`（**Flow Agent**） | **Flow Agent**（Deep Thinking / Standard + 旁白卡点 + Lyria 配乐 + Logo 动效） | 🥇 **仅 `ego-browser`** |
| **独立歌曲 / BGM / 哼唱作曲 / 分轨编辑** | **`https://flowmusic.google/`** | **Lyria 4**（45s–5min 48kHz、Song Plan、Stem Editing、Targeted Inpainting、保旋律多语改词） | 🥇 **仅 `ego-browser`** |

---

## 核心安全与防烧积分护栏

1. **Flow Agent 两段式审批**：规划免费、渲染扣费。首轮强制仅输出分镜脚本、旁白与预估镜头数，经用户确认后再放行渲染；返工仅做单镜头/单标题卡局部替换。
2. **Lyria 4 先审蓝图后精修**：先核对 Pre-Generation Song Plan 再生成音频；局部调整优先用 Stem Editing（分轨替换）或 Targeted Inpainting（段落重绘），不盲目整首重抽。
3. **扣费前核价 + 严禁盲目重发**：付费渲染前核对余额或页面报价；遇超时或异常先检查项目网格或 `charged` / `next_action`（`reconcile` 绝不重发）。
4. **只下原件 + 人工交棒 + 默认关闭**：通过 Download 菜单下载 `Original` / `2K` / `1080p` / 无损音频（绝不存缩略图）；登录/2FA/reCAPTCHA/上传条款弹窗调用 `task.handOff()` 交给本人处理；验收完调用 `task.finish({ keep: [] })` 关闭标签页。

---

## 前置依赖

* **主通道（必需）**：已配置 **`ego-browser`**，且本机 Chrome/Ego 会话具备可访问 `flow.google.com` / `flowmusic.google` 的 Google 账号（Ultra 订阅可解锁 Flow Agent 60s 与 4K 放大等完整能力）。
* **辅助通道（可选）**：安装 **[`gflow-cli`](https://github.com/ffroliva/gflow-cli)**（建议开启 MCP 服务），用于秒查账号积分与实时模型退役列表、无头静默批产与 `movie.toml` 编排。

---

## 安装

从 `solplum/lzl-skill` 仓库引入完整的 `skills/lzl-google-flow/` 目录（含 `references/`，不要只复制 `SKILL.md`）：

```bash
git clone https://github.com/solplum/lzl-skill.git /tmp/lzl-skill
mkdir -p ~/.agents/skills
cp -R /tmp/lzl-skill/skills/lzl-google-flow ~/.agents/skills/lzl-google-flow

# Antigravity / Gemini
mkdir -p ~/.gemini/config/skills && ln -sfn ~/.agents/skills/lzl-google-flow ~/.gemini/config/skills/lzl-google-flow

# Codex
mkdir -p ~/.codex/skills && ln -sfn ~/.agents/skills/lzl-google-flow ~/.codex/skills/lzl-google-flow

# Claude Code
mkdir -p ~/.claude/skills && ln -sfn ~/.agents/skills/lzl-google-flow ~/.claude/skills/lzl-google-flow
```

---

## 目录结构

```text
skills/lzl-google-flow/
├── SKILL.md                         # 总控路由、7 条红线、动态追新原则与 5 步执行 SOP
├── README.md                        # 说明文档与安装指南
└── references/
    ├── ego-flow-playbook.md         # Ego 直操实战剧本（PowerShell .mjs、Space 生命周期、Flow Agent & Lyria 4 模板）
    ├── models-and-recipes.md        # 最新模型能力矩阵、退役黑名单、成本账本与 5 大省积分/高质配方
    └── gflow-cli-sidecar.md         # gflow-cli 辅线速查（MCP 工具、互斥参数、exit code 与防重扣决策表）
```
