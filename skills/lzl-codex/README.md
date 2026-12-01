# lzl-codex

> **Cross-Family Codex CLI Subagent Orchestration & Main-Agent Critical Triage.**
> 将本机 `codex-cli`（`gpt-6.2-astra` / `gpt-6.2-sol`）调度为主会话（Gemini 4 Neon / Carbon 等）的特种子代理：按任务动态切换只读/可写沙箱、效果拉满但绝不静默继承 `ultra`、写入默认 Git `--worktree` 隔离，并强制执行**主会话批判性裁决门禁**，只解决真正有价值的问题。

---

## Core Design / 核心设计

1. **仅显式触发（绝不擅自外包）**
   只在用户明确点名调用 `lzl-codex` 或要求派 Codex / Astra / Sol 协助时启动；大仓多文件重构、前端视觉/UI 闭环与多模态任务继续留在主会话。
2. **四模型优势互补 + 效果拉满路由**
   - **`gpt-6.2-astra`（默认 `xhigh`，极难升 `max`，272K 窗口）**：核心代码/并发/架构对抗式 Review、高密度算法/数学推导、科学终端实验、疑难单点 Bug 根因深挖。
   - **`gpt-6.2-sol`（默认 `high`，复杂升 `xhigh`，500K 窗口）**：常规 Diff 审查、边界清晰的独立模块/单测/脚本编写与并行原型。
   - 封装脚本每次**显式传 `-m` 与 `-c model_reasoning_effort=...`**，绝不静默继承 `~/.codex/config.toml` 的全局 `ultra`（仅用户显式要求时开启）。
3. **按任务动态定权限 + Git Worktree 隔离**
   - `review` / `diagnose` → 强制 `-s read-only`。
   - `write` → `-s workspace-write`，Git 仓库自动启用 `--worktree` 隔离并导出 `worktree.patch`，避免污染主工作区；仅在需基于未提交改动续写时显式传 `--in-place`；非 Git 目录未传 `--in-place` 直接 Fail-Fast。
   - `resume` → 自动从本地 session rollout 继承原会话 `model`、`effort`（不静默继承 `ultra`）、`sandbox_mode`（`write` 会话打回返工自动透传 `workspace-write`）与 `worktree_path`，返工后自动更新 `worktree.patch`。
4. **★ 主会话批判性裁决门禁（绝不照单全收）**
   - 对 Codex 审查结果的每一条 `path:line`，主会话必须亲自实码核验并打上四档裁决：**`✅ 采纳并解决` / `⚠️ 需用户拍板` / `⏭️ 延后仅记录` / `❌ 驳回`**，透明列出裁决表。
   - 专门拦截缺乏全局上下文的假阳性、Astra 高发的过度工程化/无关重构、风格洁癖以及违背 Fail-Fast 红线的静默兜底建议。
   - 核心逻辑存在真实分歧时，允许主会话携带实码反证 `resume` 辩论**最多 1 轮**，随后拍板，绝不陷入死循环。

---

## Prerequisites / 前置依赖

- Python 3.10+
- 已安装并登录本机 `codex` CLI（测试基线：`codex-cli 0.172.0`）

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

- *「用 lzl-codex 让 astra 审一下当前未提交改动，你逐条核验裁决后再修有价值的」*
- *「/lzl-codex 派 sol 在 worktree 里把 utils 模块的单元测试补齐」*
- *「/lzl-codex 这个并发状态机卡住了，派 astra 只读深挖一下根因」*

也可直接调用封装脚本做 `--dry-run` 检查路由与参数：

```bash
python3 ~/.agents/skills/lzl-codex/scripts/run_codex_subagent.py \
  --mode review \
  --cwd /path/to/repo \
  --prompt "审查 git diff HEAD 中的并发与边界问题" \
  --dry-run
```

---

## Directory Structure / 目录结构

```text
skills/lzl-codex/
├── SKILL.md                           # 触发红线、动态权限、5 步闭环与主会话裁决门禁
├── README.md                          # 使用说明与安装指南
├── references/
│   ├── model-routing.md               # GPT-6.2 Astra/Sol vs Gemini 4 Neon/Carbon 路由与档位表
│   ├── review-triage-rubric.md        # 主会话四档批判性裁决协议与误判拦截清单
│   └── brief-templates.md             # 审查 / 架构挑刺 / 根因深挖 / 独立编码 4 套派单模板
├── schemas/
│   ├── review-result.schema.json      # 审查结果严格 JSON Schema
│   └── task-result.schema.json        # 诊断/编码结果严格 JSON Schema
└── scripts/
    └── run_codex_subagent.py          # 确定性 Codex CLI 封装脚本（review / diagnose / write / resume）
```
