---
name: lzl-codex
description: >-
  仅在用户显式调用或明确点名要使用 Codex CLI 作为子代理时触发，不要在日常任务中擅自启用。
  将本机 Codex CLI（gpt-6.2-astra / gpt-6.2-sol）调度为主会话（Gemini 4 Neon / Carbon）的特种子代理：
  按任务类型自动匹配模型、效果拉满的推理深度与沙箱权限（审核/诊断只读，写代码可写且默认 Git worktree 隔离），
  并通过「审查结构化自证 + 脚本确定性预审 + 控辩分离二审证伪门禁」专门审核 Codex 审出来的问题——先尝试证伪、筛除假阳性与非问题，只解决经实证真正有价值的问题。
  触发词："lzl-codex"、"/lzl-codex"、"让 codex 审一下"、"派 codex 去做"、"调 codex 子代理"、"用 astra 审"、"用 sol 写"。
---

# LZL Codex (`lzl-codex`) — Codex CLI 特种子代理调度与二审证伪裁决协议

将本机 `codex-cli` 作为当前主会话（Gemini 4 Neon / Carbon）的跨家族子代理，发挥 **OpenAI GPT-6.2（Astra / Sol）** 与 **Gemini 4（Neon / Carbon）** 的互补优势：**Codex 负责高召回一审与隔离执行，脚本做确定性预审，主会话 / 独立只读辩护官负责二审证伪与终审裁决。**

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
3. **★ 控辩分离 + 先证伪再立项（铁律：必须审核 Codex 审出来的问题）**：
   - **Codex 审查能力强但召回偏激进，必然伴随“不是问题的问题”。主会话绝不能把 Codex findings 当成待办清单照单全收，也绝不能未经逐 hunk 审阅就合入 Codex 写的代码。**
   - 所有 findings 默认状态为 **`PENDING_SECOND_REVIEW`（默认假阳性推定）**：先看脚本 `pre_audit` 确定性预审信号，再由主会话（或 findings ≥ 5 / 需去偏见时派独立只读 `research` 子代理）以“辩护官”立场逐条实码核验、追踪调用链并尝试证伪；**双向举证**（采纳必证可达或实跑复现，驳回必给具体反证 `file:line`）。
4. **绝不绕过本机门禁，显性失败（Fail-Fast）**：
   - 严禁传 `--dangerously-bypass-approvals-and-sandbox`、`--dangerously-bypass-hook-trust` 或 `--ignore-rules`。
   - 本机 `~/.codex/hooks/qa_gate.py` 在 Codex 写文件后会触发门禁校验；封装脚本会透明回报 `qa_gate_triggered` 与 worktree diff，由主会话复核并独立实测。
   - 若 Codex 未登录、配额耗尽、超时、参数非法或命令失败，直接向用户报告真实报错与根因，绝不静默吞错或悄悄退化。

---

## 执行工作流（5 步闭环）

### Step 1：按路由表选模型、档位与模式

详细四模型优缺点与分场景边界见 [references/model-routing.md](./references/model-routing.md)。快速路由：

| 任务 | `--mode` | 推荐 `--model` | 默认 `--effort` | 沙箱 / 隔离 |
| :--- | :--- | :--- | :--- | :--- |
| 核心代码 / 并发 / 架构对抗审查 | `review` | `gpt-6.2-astra` | `xhigh`（极难可 `max`） | `read-only` |
| 常规 Diff / PR 审查 | `review` | `gpt-6.2-sol` | `high` | `read-only` |
| 数学 / 算法推导 / 科学终端 / 疑难单点 Bug 深挖 | `diagnose` | `gpt-6.2-astra` | `xhigh`（极难可 `max`） | `read-only` |
| 边界清晰的独立模块 / 单测 / 脚本编写 | `write` | `gpt-6.2-sol` | `high`（复杂可 `xhigh`） | `workspace-write` + `--worktree` |
| 硬核算法 / 严苛规格独立实现 | `write` | `gpt-6.2-astra` | `xhigh` | `workspace-write` + `--worktree` |
| 高危分歧 1 轮举证倒置反诘 / 写入返工 | `resume` | 沿用原模型 | 沿用原档位 | 继承原会话 |

> **关键窗口提示**：`gpt-6.2-astra` 在 Codex 内窗口为 **272K**（`gpt-6.2-sol` 为 **500K**）。派单前主会话必须把目标缩窄到精确的文件/diff/问题域，严禁让 Astra 漫无目的扫描整个大仓。

### Step 2：构造结构化 Brief（源头降噪，严禁裸甩模糊指令）

按 [references/brief-templates.md](./references/brief-templates.md) 组织派单 Brief，必须写清 **5 要素**：
1. **目标与预期行为**（要审什么 / 改什么、期望行为是什么）
2. **精确范围与禁止蔓延区**（文件路径、行号或 git diff 区间，以及严禁触碰的无关存量代码）
3. **运行环境、信任边界与已知不变量（Known Invariants & Non-Issues）**（单机 CLI 还是高并发公网 API；上游已做校验/鉴权/锁；刻意 Fail-Fast 严禁建议静默降级或默认兜底）
4. **取消挑刺 KPI + 强制自证纪律（审查类必填）**：明确允许 `verdict: "approve"` + `findings: []`；要求每条 finding 显式填写 `assumptions`、`disproof_attempted`、`evidence_type` 与 `introduced_by_change`，拿不准的疑点必须分流至 `unverified_concerns` / `missing_context`
5. **验收标准**（审查需给出可触发路径与 `path:line`；编码需注明必须实跑的检查命令）

### Step 3：通过封装脚本调用 Codex CLI（自动附带确定性预审）

始终使用 [scripts/run_codex_subagent.py](./scripts/run_codex_subagent.py) 发起调用（通过 `--prompt-file` 或 stdin 传入 Brief，避免 Shell 转义问题）。

**示例 1：派 Astra (`xhigh`) 做只读对抗式审查（自动启用结构化 Schema + 确定性 `pre_audit`）**
```bash
python3 ~/.agents/skills/lzl-codex/scripts/run_codex_subagent.py \
  --mode review \
  --cwd /path/to/repo \
  --diff-base main...HEAD \
  --model gpt-6.2-astra \
  --effort xhigh \
  --prompt-file /tmp/codex_brief.txt
```
> **确定性 `pre_audit` 说明**：结构化 `--mode review`（含未提交改动审查时自动检测 `HEAD` diff，或显式传 `--diff-base <git_ref>` 指定分支 diff）完成后，脚本会自动校验每条 finding 的文件/行号真实性、抽取真实源码片段、核对是否落在 diff 改动行内，并标注 `OUT_OF_DIFF_SCOPE` / `PREEXISTING_CODE` / `INFERENCE_ONLY` / `HAS_UNVERIFIED_ASSUMPTIONS` / `WEAK_DISPROOF_CHECK` / `LOCATION_*` 等预审风险标旗，同时把所有条目默认置为 `PENDING_SECOND_REVIEW`（绝不静默丢弃任何 finding）。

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

**示例 3：高危分歧 1 轮举证倒置反诘（或写入打回返工）**
```bash
python3 ~/.agents/skills/lzl-codex/scripts/run_codex_subagent.py \
  --mode resume \
  --cwd /path/to/repo \
  --session-id <session_id> \
  --prompt-file /tmp/followup.txt
```
> `--mode resume` 会自动从本地 session rollout 继承原会话的 `model`、`effort`（不继承 `ultra`）、`sandbox_mode`（如原 `write` 会话继续以 `workspace-write` 返工）与 `worktree_path`，并在可写返工结束后自动导出最新 `git_changes` / `worktree.patch`；如需覆盖，可显式传 `--model`、`--effort` 或 `--sandbox read-only|workspace-write`。若找不到本地 rollout，则必须显式传 `--model`。

> 若需要 Codex 原生无自定义 Prompt 的默认审查命令，可加 `--native-review --uncommitted`（或 `--base <branch>` / `--commit <sha>`）；注意 `codex-cli` 不允许将 `--uncommitted/--base/--commit` 与自定义 Prompt 同时使用，带自定义审查清单与 `pre_audit` 时直接用默认 `--mode review` 即可。

### Step 4：★ 控辩对抗式二审与裁决（强制门禁，不可跳过）

完整 5 关证伪流水线与 6 类伪问题拦截清单见 [references/review-triage-rubric.md](./references/review-triage-rubric.md)。拿到 `summary.json` 后，**必须完成二审才能接受任何意见或修改代码**：

1. **审查/诊断结果二审（默认假阳性推定：先证伪，再立项）**：
   - **选二审轨道**（参考 `pre_audit.recommended_second_review_track`）：
     - `0` 条 findings → 扫检 `unverified_concerns` 与 `missing_context` 确认无遗漏。
     - `1 ~ 4` 条 findings → 主会话亲自逐条过 5 关证伪核验。
     - `≥ 5` 条 findings，或代码由主会话刚亲自编写（需防盲信权威与自我护短）→ 派生一个干净上下文的**独立只读 `research` 子代理**（套用 [brief-templates.md](./brief-templates.md) **模板 F**，禁止其新挑刺，专门逐条证伪 Codex 的 findings），再由主会话汇总终审。
   - **过 5 关证伪核验**：① 核查脚本 `pre_audit` 标旗与真实代码行 → ② 核查事实与同文件控制流 → ③ 击穿 `assumptions` 并追踪全局调用链/Schema/中间件 → ④ 核对真实运行环境与威胁模型 → ⑤ 高危项优先实跑最小复现命令验证（`evidence_type == "inference"` 且查不到可达路径的严禁判 `✅`）。
   - **四档双向举证裁决**：
     - **✅ 采纳并解决**：扛住证伪的真实问题（必须写明真实可达路径或实跑复现结果）。
     - **⚠️ 需用户拍板**：真实成立但涉及产品语义、兼容性或架构取舍。
     - **⏭️ 延后 / 仅记录**：影响极微或无关存量债，不扩大本次改动面。
     - **❌ 驳回（不是问题）**：命中 6 类伪问题（事实误读 / 上游已拦截 / 环境错配 / 存量蔓延与风格洁癖 / 过度工程化 / 过度防御违背 Fail-Fast），**必须写明分类 + 具体反证 `file:line`**。
   - **举证倒置 1 轮反诘**：仅对二审倾向驳回但仍有疑虑的 `critical`/`high` 分歧，套用**模板 E** 用 `resume` 贴回上游源码反证，要求 Codex 二选一（撤回 OR 给出绕过该保护的具体输入），**严格限 1 轮**；拿不出绕过路径的直接驳回。
2. **写入结果（Worktree / In-place Diff）裁决**：
   - 读完 `git_changes.patch_file` 与 `untracked_files` 的每一个 hunk。
   - 拦截早停 stub/TODO、静默降级、越界重构与过度抽象；只挑选并合入有价值、干净的改动（必要时由主会话精简或 `resume` 打回一次）。
   - 合入完成后按需清理临时 worktree（`git worktree remove <worktree_path>`），避免残留脏工作树。

### Step 5：精准落地、主会话实测与透明汇报

- **只解决 Step 4 判定为 ✅ 的真问题**；若用户只要求审查未授权改代码，则只交付二审裁决表并等待用户确认修复范围。
- 所有实际落地到主工作区的修改，必须由**主会话运行真实测试/类型检查/验证命令**确认通过后才汇报完成。
- 最终汇报必须包含：
  1. 本次调用的模型、档位、模式、`session_id`、二审轨道（主会话直审 / 独立只读二审子代理）及脚本 `pre_audit` 摘要（若涉及 worktree，写明处理状态与 `qa_gate` 情况）。
  2. **双向举证二审裁决表**（逐条列出采纳项、驳回项、待拍板项、预审标旗及实码依据/反证 `file:line`，并附 `unverified_concerns` 一句话处置说明）。
  3. 实际已解决项与主会话验证结果。
