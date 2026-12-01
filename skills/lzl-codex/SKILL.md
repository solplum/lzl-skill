---
name: lzl-codex
description: >-
  仅在用户显式调用或明确点名要使用 Codex CLI 作为子代理时触发，不要在日常任务中擅自启用。
  将本机 Codex CLI（gpt-6.2-astra / gpt-6.2-sol）调度为主会话（Gemini 4 Neon / Carbon）的特种子代理：
  按任务类型自动匹配模型、效果拉满的推理深度与沙箱权限（审核/诊断只读，写代码可写且默认 Git worktree 隔离），
  并强制执行「主会话批判性裁决门禁」——对 Codex 的每条审查意见和代码改动逐条实码核验、筛除假阳性与过度工程化，只解决真正有价值的问题。
  触发词："lzl-codex"、"/lzl-codex"、"让 codex 审一下"、"派 codex 去做"、"调 codex 子代理"、"用 astra 审"、"用 sol 写"。
---

# LZL Codex (`lzl-codex`) — Codex CLI 特种子代理调度与主会话裁决协议

将本机 `codex-cli` 作为当前主会话（Gemini 4 Neon / Carbon）的跨家族子代理，发挥 **OpenAI GPT-6.2（Astra / Sol）** 与 **Gemini 4（Neon / Carbon）** 的互补优势。

## 触发红线（仅显式调用）

- **只在用户明确点名调用本 Skill 或明确要求派 Codex / Astra / Sol 协助时启动**；日常任务中严禁擅自把工作外包给 Codex。
- 即便被显式调用，若任务明显落在 Gemini 主会话的压倒性优势区（如前端视觉截图还原、1M 跨十几文件全仓大重构、需调用 Antigravity 专属浏览器/MCP 插件），应先一句话提醒用户再按用户决定执行或只把其中适合的子切片交给 Codex。

## 核心协作原则

1. **按任务动态定权限**：
   - 审核、挑刺、诊断、根因排查 → **只读**（`--mode review` / `--mode diagnose`，`-s read-only`）。
   - 写代码、补单测、写脚本、出独立原型 → **可写**（`--mode write`，`-s workspace-write`，Git 仓库默认自动启用 `--worktree` 隔离，避免与主会话冲突；仅在必须基于当前未提交改动继续修改且无并发冲突时使用 `--in-place`）。
2. **效果拉满，但绝不裸继承全局 `ultra`**：
   - 本机 `~/.codex/config.toml` 可能配置为 `ultra`，每次调用必须经由封装脚本显式传入 `-m` 与 `-c model_reasoning_effort=...`。
   - 效果拉满默认档位：`gpt-6.2-astra` 默认 **`xhigh`**（极难算法/核心并发可升 `max`）；`gpt-6.2-sol` 默认 **`high`**（复杂多文件子模块可升 `xhigh`）。仅用户明确要求时开启 `ultra`。
3. **★ 主会话批判性裁决（铁律）**：
   - **主会话绝不能无脑照单全收 Codex 的审查意见，也绝不能未经逐 hunk 审阅就合入 Codex 写的代码。**
   - 必须亲自对照源码与主会话全局上下文逐条核验，裁定哪些真正有价值才去解决，明确驳回假阳性、过度工程化、风格洁癖和违背「禁止过早降级」红线的建议。
4. **绝不绕过本机门禁，显性失败（Fail-Fast）**：
   - 严禁传 `--dangerously-bypass-approvals-and-sandbox`、`--dangerously-bypass-hook-trust` 或 `--ignore-rules`。
   - 本机 `~/.codex/hooks/qa_gate.py` 在 Codex 写文件后会触发门禁校验；封装脚本会透明回报 `qa_gate_triggered` 与 worktree diff，由主会话复核并独立实测。
   - 若 Codex 未登录、配额耗尽、超时或命令失败，直接向用户报告真实报错与根因，绝不静默吞错或悄悄退化。

---

## 执行工作流（5 步闭环）

### Step 1：按路由表选模型、档位与模式

详细四模型优缺点与分场景边界见 [references/model-routing.md](./references/model-routing.md)。快速路由：

| 任务 | `--mode` | 推荐 `--model` | 默认 `--effort` | 沙箱 / 隔离 |
| :--- | :--- | :--- | :--- | :--- |
| 核心代码 / 并发 / 架构对抗审查 | `review` | `gpt-6.2-astra` | `xhigh`（极难可 `max`） | `read-only` |
| 常规 Diff / PR 审查 | `review` | `gpt-6.2-sol` | `high` | `read-only` |
| 数学 / 算法 / 科学终端 / 疑难单点 Bug 深挖 | `diagnose` | `gpt-6.2-astra` | `xhigh`（极难可 `max`） | `read-only` |
| 边界清晰的独立模块 / 单测 / 脚本编写 | `write` | `gpt-6.2-sol` | `high`（复杂可 `xhigh`） | `workspace-write` + `--worktree` |
| 硬核算法 / 严苛规格独立实现 | `write` | `gpt-6.2-astra` | `xhigh` | `workspace-write` + `--worktree` |
| 针对已有结论做 1 轮反证追问或返工 | `resume` | 沿用原模型 | 沿用原档位 | 继承原会话 |

> **关键窗口提示**：`gpt-6.2-astra` 在 Codex 内窗口为 **272K**（`gpt-6.2-sol` 为 **500K**）。派单前主会话必须把目标缩窄到精确的文件/diff/问题域，严禁让 Astra 漫无目的扫描整个大仓。

### Step 2：构造结构化 Brief（严禁裸甩模糊指令）

按 [references/brief-templates.md](./references/brief-templates.md) 组织派单 Brief，必须写清 4 要素：
1. **目标与背景**（要审什么 / 改什么、期望行为是什么）
2. **精确范围**（文件路径、行号或 git diff 区间，以及严禁触碰的范围）
3. **全局不变量与红线**（已有上游校验/契约；严禁 TODO/stub/模拟兜底；严禁静默降级；严禁顺手重构无关代码）
4. **验收标准**（审查需给出可触发路径与 `path:line`；编码需注明必须实跑的检查命令）

### Step 3：通过封装脚本调用 Codex CLI

始终使用 [scripts/run_codex_subagent.py](./scripts/run_codex_subagent.py) 发起调用（通过 `--prompt-file` 或 stdin 传入 Brief，避免 Shell 转义问题）。

**示例 1：派 Astra (`xhigh`) 做只读对抗式审查（带结构化 JSON Schema）**
```bash
python3 ~/.agents/skills/lzl-codex/scripts/run_codex_subagent.py \
  --mode review \
  --cwd /path/to/repo \
  --model gpt-6.2-astra \
  --effort xhigh \
  --prompt-file /tmp/codex_brief.txt
```

**示例 2：派 Sol (`high`) 在隔离 `--worktree` 中写独立模块/单测**
```bash
python3 ~/.agents/skills/lzl-codex/scripts/run_codex_subagent.py \
  --mode write \
  --cwd /path/to/repo \
  --model gpt-6.2-sol \
  --effort high \
  --prompt-file /tmp/codex_brief.txt
```
> 若当前主仓库存在未提交改动、且明确要求 Codex 基于这些未提交改动继续写代码（主会话此时不会并发改同一目录），传 `--in-place` 替代默认的 `--worktree`。

**示例 3：携带实码反证追问 1 轮（或打回返工）**
```bash
python3 ~/.agents/skills/lzl-codex/scripts/run_codex_subagent.py \
  --mode resume \
  --cwd /path/to/repo \
  --session-id <session_id> \
  --prompt-file /tmp/followup.txt
```
> `--mode resume` 会自动从本地 session rollout 继承原会话的 `model`、`effort`（不继承 `ultra`）、`sandbox_mode`（如原 `write` 会话继续以 `workspace-write` 返工）与 `worktree_path`，并在可写返工结束后自动导出最新 `git_changes` / `worktree.patch`；如需覆盖，可显式传 `--model`、`--effort` 或 `--sandbox read-only|workspace-write`。若找不到本地 rollout，则必须显式传 `--model`。

> 若需要 Codex 原生无自定义 Prompt 的默认审查命令，可加 `--native-review --uncommitted`（或 `--base <branch>` / `--commit <sha>`）；注意 `codex-cli` 不允许将 `--uncommitted/--base/--commit` 与自定义 Prompt 同时使用，带自定义审查清单时直接用默认 `--mode review` 即可。

### Step 4：★ 主会话批判性裁决（强制门禁，不可跳过）

完整细则与误判清单见 [references/review-triage-rubric.md](./references/review-triage-rubric.md)。主会话拿到脚本输出的 JSON 后，**必须亲自执行裁决**：

1. **审查/诊断结果裁决**：
   - 逐条读回 Codex 引用的 `path:line` 及上下游调用链，利用主会话全局上下文核实是否为真问题、在真实路径能否触发。
   - 为每条意见打上四档裁决之一：
     - **✅ 采纳并解决**：确证的正确性/并发/安全/契约/真实回归问题。
     - **⚠️ 需用户拍板**：真实存在但涉及产品语义、兼容性或高成本架构取舍。
     - **⏭️ 延后 / 仅记录**：影响极微或属于无关存量债，不扩大本次改动面。
     - **❌ 驳回**：缺乏上下文的假阳性、Astra 过度工程化/多余抽象、风格洁癖、或违背「禁止过早降级」的兜底建议。
   - **仅对核心 P0/P1 分歧允许 `resume` 携带反证辩论最多 1 轮**；之后由主会话或用户拍板，绝不无限拉锯。
2. **写入结果（Worktree / In-place Diff）裁决**：
   - 读完 `git_changes.patch_file` 与 `untracked_files` 的每一个 hunk。
   - 拦截早停 stub/TODO、静默降级、越界重构与过度抽象；只挑选并合入有价值、干净的改动（必要时由主会话精简或 `resume` 打回一次）。
   - 合入完成后按需清理临时 worktree（`git worktree remove <worktree_path>`），避免残留脏工作树。

### Step 5：精准落地、主会话实测与透明汇报

- **只解决 Step 4 判定为 ✅ 的有价值问题**；若用户只要求审查未授权改代码，则只交付裁决表并等待用户确认修复范围。
- 所有实际落地到主工作区的修改，必须由**主会话运行真实测试/类型检查/验证命令**确认通过后才汇报完成。
- 最终汇报必须包含：
  1. 本次调用的模型、档位、模式与 `session_id`（及若涉及 worktree，写明处理状态与 `qa_gate` 情况）。
  2. **主会话裁决表**（逐条列出采纳项、驳回项、待拍板项及一句话核验依据，让用户清楚知道“为什么修这条、为什么不修那条”）。
  3. 实际已解决项与主会话验证结果。
