# lzl-codex

> **Cross-Family Codex CLI Subagent Orchestration & Falsification-First Second Review.**
> 面向主会话（Gemini 4 Neon / Carbon）的 **GPT-6.3 Astra** 调度协议：全模式默认统一使用 `gpt-6.3-astra`，通过 `--effort` 档位调节成本与深度，覆盖 **1-Shot 架构顾问（`advise`）、代码/后端对抗审核（`review`）、`anything2video` 成片与 3D/游戏录屏原生音视频质检、3D/游戏与后端执行（`write`）**，并由主会话执行**去噪消化 + `pre_audit` + 控辩分离二审 + 亲自落地修复**。

---

## Core Design / 核心设计

1. **仅显式触发 + 分领域边界**
   只在用户明确点名调用 `lzl-codex` 或要求派 Codex / Astra 协助时启动；网页前端 UI 审美、视觉改稿与大仓全量重构继续留在主会话（Gemini 4）。
2. **全路由统一 `gpt-6.3-astra`，用 `--effort` 替代换模型**
   - **1.05M 窗口、速度 +25%、订阅额度 3x、原生音视频理解**，支持 7 档推理强度（`low` / `medium` / `high` / `xhigh` / `max`，以及显式按需开启的 `ultra` / `persistent`）。
   - `--mode advise`（只读 1-Shot 顾问）：默认 `high`（重大架构升 `xhigh`）。
   - `--mode review`（对抗审查 / 原生音视频质检）：默认 `high`（核心后端/并发升 `xhigh`）。
   - `--mode diagnose`（疑难根因深挖）：默认 `xhigh`。
   - `--mode write`（后端 / 3D / 游戏 / 脚本实现）：默认 `medium`（轻量杂活可降 `low`，复杂逻辑/3D 物理升 `high`）。
   - 封装脚本每次**显式传 `-m` 与 `-c model_reasoning_effort=...`**，绝不静默继承 `~/.codex/config.toml` 的 `ultra` 或 `persistent`；已下线的 `Pro`/`Ultrafast` 禁止使用；`--effort persistent` 仅在用户显式要求且具备确定性自动化验收闭环时按需传入（需配合增大 `--timeout`）。
3. **不给子代理套语气紧箍咒，主会话负责去噪拍板**
   顺应 6.3 官方指南“少即是多”，不在 Brief 里堆砌宽泛的代码格式或说话语气规则；Codex 返回的防御性套话由主会话自行剥离，主会话替用户做判断并用干净人话交付。
4. **短脉冲 1-Shot 铁律 + 发现归 Codex、修复归主会话**
   - Astra 第 1 轮最强、第 10~20 轮易退化，且极善找错但不善原地修错。
   - `--mode resume` 严格限 **1 轮**；经二审确认的 `✅` 问题与视频视觉改稿，优先由主会话亲自修复落地。
5. **动态沙箱 + Worktree 隔离 + 四层防伪问题门禁**
   - `advise`/`review`/`diagnose` 强制 `-s read-only`；`write` 强制 `-s workspace-write` 且 Git 仓库默认 `--worktree` 隔离并导出 `worktree.patch`。
   - `review` 继续保留 **Brief 源头降噪 → 自证 Schema → 脚本 `pre_audit` → 控辩对抗二审（先证伪再立项）** 四层门禁。

---

## Prerequisites / 前置依赖

- Python 3.10+
- 已安装并登录本机 `codex` CLI，且本地模型列表已包含 `gpt-6.3-astra`（若 `/model` 中尚无 `gpt-6.3-astra`，请先运行 `codex update`）

---

## Installation / 安装

从 `solplum/lzl-skill` 引入完整的 `skills/lzl-codex/` 目录（含 `references/`、`schemas/` 与 `scripts/`，不要只复制 `SKILL.md`）：

```bash
git clone https://github.com/solplum/lzl-skill.git /tmp/lzl-skill
mkdir -p ~/.agents/skills
cp -R /tmp/lzl-skill/skills/lzl-codex ~/.agents/skills/lzl-codex
chmod +x ~/.agents/skills/lzl-codex/scripts/run_codex_subagent.py

# Antigravity
mkdir -p ~/.gemini/config/skills && ln -sfn ~/.agents/skills/lzl-codex ~/.gemini/config/skills/lzl-codex

# Claude Code（可选）
mkdir -p ~/.claude/skills && ln -sfn ~/.agents/skills/lzl-codex ~/.claude/skills/lzl-codex
```

> 注意：不要软链到 `~/.codex/skills/`，避免 Codex 自身加载并递归调用自己。

---

## Usage / 使用方式

在主会话中直接点名触发：

- *「用 lzl-codex 让 astra 当一次架构顾问，评估一下这两套方案的取舍」*
- *「用 lzl-codex 让 astra 审一下当前未提交改动，你做完二审证伪后再修真问题」*
- *「/lzl-codex 让 astra 用原生音视频看下 `anything2video` 刚渲染的成片 MP4，按时间戳挑毛病」*
- *「/lzl-codex 派 codex（轻量 medium）在 worktree 里把这几个后端单测补齐」*

也可直接调用封装脚本做 `--dry-run` 检查路由与参数：

```bash
python ~/.agents/skills/lzl-codex/scripts/run_codex_subagent.py \
  --mode review \
  --cwd /path/to/repo \
  --diff-base main...HEAD \
  --effort xhigh \
  --prompt "审查当前分支相对 main 的并发与边界问题" \
  --dry-run
```

---

## Directory Structure / 目录结构

```text
skills/lzl-codex/
├── SKILL.md                           # 触发红线、领域边界、动态档位、5 步闭环与二审协议
├── README.md                          # 使用说明与安装指南
├── references/
│   ├── model-routing.md               # GPT-6.3 Astra vs Gemini 4 优势边界与 effort 分层表
│   ├── review-triage-rubric.md        # 先证伪再立项二审手册、6 类伪问题拦截与去噪规范
│   └── brief-templates.md             # 审查 / 挑刺 / 根因 / 编码 / 反诘 / 二审官 / 顾问(G) / 音视频质检(H) 模板
├── schemas/
│   ├── review-result.schema.json      # 审查结果自证 JSON Schema（含 assumptions/disproof/unverified_concerns）
│   └── task-result.schema.json        # 诊断/编码结果严格 JSON Schema
└── scripts/
    └── run_codex_subagent.py          # 确定性 Codex CLI 封装脚本（含 review pre_audit 静态预审）
```
