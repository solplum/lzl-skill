---
name: lzl-codex
description: >-
  仅在用户显式调用或明确点名要使用 Codex CLI 作为子代理时触发，不要在日常任务中擅自启用。
  将本机 Codex CLI（统一路由至 gpt-6.3-astra，按任务切分推理档位）调度为主会话（Gemini 4 Neon / Carbon）的特种子代理：
  胜任 1-Shot 架构顾问（advise）、代码/后端对抗审核（review）、anything2video 成片与游戏录屏原生音视频质检、3D 建模/游戏空间执行与轻量后端编码（write），
  并通过「脚本确定性预审 + 控辩分离二审证伪门禁」由主会话去噪消化、验证并亲自落地修复（不让 Astra 原地多轮返工）。
  触发词："lzl-codex"、"/lzl-codex"、"让 codex 审一下"、"让 codex 当顾问"、"派 codex 去做"、"调 codex 子代理"、"用 astra 审"、"让 astra 看视频"。
---

# LZL Codex (`lzl-codex`) — GPT-6.3 Astra 调度与二审裁决手册

本 Skill 是**给主会话（Gemini 4 Neon / Carbon）看的调度与消化协议**。全面切换至 **`gpt-6.3-astra`**（1.05M 窗口、+25% 速度、3x 额度、原生音视频理解），通过**调节 `--effort` 档位替代切换模型**，让双模型各守绝对优势区：
- **Codex (`gpt-6.3-astra`)**：1-Shot 方案顾问、后端/并发/架构对抗审查、原生音视频/录屏质检、3D/游戏空间与硬核后端实现、轻量执行（`low`/`medium`）。
- **主会话（Gemini 4）**：定方向与海拔、网页前端 UI 审美与视觉改稿、对 Codex 输出去噪拍板、控辩分离二审证伪，以及**亲自落地修复**。

## 触发红线与领域边界

- **仅显式调用**：只在用户明确点名调用本 Skill 或明确要求派 Codex / Astra 协助时启动；日常任务严禁擅自外包。
- **网页前端 UI 审美禁区**：常规网页视觉、排版美感与 OpenDesign 闭环由主会话独占；仅在用户明确要求时，才派 Codex 审前端**纯工程逻辑**（状态竞态、内存泄漏、数据契约），绝不让它定视觉风格或做多轮 UI 改稿。
- **视频/视觉返工边界（如 `anything2video`）**：让 Astra 用原生音视频能力直接看/听 MP4 报带时间戳的毛病（`review` + 模板 H），**视觉样式、字幕排版与 `Film.tsx` 修改必须由主会话完成**，严禁让它连续多轮修改视频设计（极易失忆崩坏）。

## 核心协作原则

1. **按任务动态定权限与档位（全路由统一 `gpt-6.3-astra`）**：
   - 顾问、审核、音视频质检、诊断 → **只读**（`advise`/`review`/`diagnose`，`-s read-only`）。
   - 后端实现、3D/游戏原型、单测/脚本 → **可写**（`write`，`-s workspace-write`，Git 仓库默认 `--worktree` 隔离；仅在必须基于未提交改动续写且无并发冲突时用 `--in-place`）。
   - **用 `--effort` 控成本与深度，绝不裸继承全局 `ultra` / `persistent`**：`gpt-6.3-astra` 共支持 7 档推理强度（`low` / `medium` / `high` / `xhigh` / `max` / `ultra` / `persistent`）。封装脚本默认：`write` 为 `medium`（小脚本降 `low`，复杂逻辑/3D 物理升 `high`）；`advise` / 常规 `review` / 音视频质检为 `high`；硬核后端对抗审查与 `diagnose` 为 `xhigh`。`ultra` 与 `persistent` 仅用户明确要求时显式传入（`resume` 不静默继承）；**`Pro` 与 `Ultrafast` 已下线，禁止使用**。
   - **`--effort persistent`（Persistent Mode）默认关闭**：它是 `gpt-6.3-astra` 的第 7 档持续自治模式，仅在用户显式点名要求，且任务具备完全确定性的自动化测试/编译验收闭环时才允许通过 `--effort persistent`（并调大 `--timeout`，如 `--timeout 3600`）启用（绝不用于审美、写作或需求模糊任务）。
   - **需要联网的 Codex 插件 / MCP 任务（如 `sites`、外部连接器）**：离线 Git worktree 封装器无法承载联网与无 Git 根目录时，可直调 `codex exec`，但必须保留：
     - 显式传入 `-m gpt-6.3-astra` 与 `-c model_reasoning_effort=...`；
     - 启用 `-c sandbox_workspace_write.network_access=true` 与 `--approve-for-me`，非 Git 目录加 `--skip-git-repo-check`；
     - **严禁同时传入 `-s`/`--sandbox` 与 `--approve-for-me`**（二者互斥）；
     - **Windows 宿主机兼容**：若默认 `WindowsApps\pwsh.exe` 触发 `CreateProcessAsUserW failed: 5`，在 Brief 中要求 Codex 对所有 `exec_command` 传入 `shell: "C:\\Windows\\System32\\cmd.exe"` 与 `login: false`。
2. **顺应 6.3“少即是多”，不做语气说教**：
   - 不在 Brief 里堆砌宽泛的代码格式、命名风格或“禁止车轱辘话/必须讲人话”之类的话术限制——**去噪、过滤防御性废话、替用户拍板说人话是主会话（我）的事**，不把约束预算浪费在给子代理套语气紧箍咒上。
3. **★ 短脉冲 1-Shot 铁律（对冲多轮退化）+ 发现归它、修复归我**：
   - Astra 第 1 轮表现最佳，第 10~20 轮显著退化；且它**极善找错、不善原地修错**。
   - **`--mode resume` 严格限 1 轮**：审查发现的真问题优先由**主会话自己修**；可写任务返工 1 轮后若仍跑偏或丢失既有设计，立刻止损终止会话，由主会话接管或提炼干净上下文新开单轮会话。
4. **★ 控辩分离 + 先证伪再立项（review 强制门禁）**：
   - 全部 `review` findings 默认 `PENDING_SECOND_REVIEW`（默认假阳性推定）：先看脚本 `pre_audit` 预审标旗，再由主会话（或 findings ≥ 5 / 刚自写代码时派独立只读 `research` 子代理）逐条核验调用链并尝试证伪；**双向举证**（采纳必证可达或实跑复现，驳回必给反证 `file:line`）。
5. **绝不绕过本机门禁，显性失败（Fail-Fast）**：
   - 严禁传 `--dangerously-bypass-approvals-and-sandbox`、`--dangerously-bypass-hook-trust` 或 `--ignore-rules`。
   - 封装脚本透传 `~/.codex/hooks/qa_gate.py` 信号与 worktree diff；若本机 `codex-cli` 尚未升级出 `gpt-6.3-astra`（报错提示模型不存在/不支持），直接向用户报告并提示运行 `codex update`，**绝不静默退回旧模型**。

---

## 执行工作流（5 步闭环）

### Step 1：按路由表定模式与 `--effort`

详细画像与分领域边界见 [references/model-routing.md](./references/model-routing.md)。默认全部使用 `gpt-6.3-astra`：

| 任务 | `--mode` | 默认 `--effort` | 升 / 降档建议 | 沙箱 / 隔离 |
| :--- | :--- | :--- | :--- | :--- |
| L1/L2 技术方案 / 架构顾问 | `advise` | `high` | 重大架构可升 `xhigh`（忌开 `max`） | `read-only` |
| 核心后端 / 并发 / 架构对抗审查 | `review` | `xhigh` | 极难并发/资损可升 `max` | `read-only` |
| 常规 Diff 审查 / `anything2video` 成片 & 游戏录屏质检 | `review` | `high` | 轻量 diff 可降 `medium` | `read-only` |
| 疑难单点 Bug 根因排查 / 数学算法推导 | `diagnose` | `xhigh` | 极难推导/仿真可升 `max` | `read-only` |
| 后端模块 / 3D 建模（Blender MCP/WebGL）/ 游戏原型 | `write` | `medium` | 复杂逻辑或 3D 物理升 `high`；硬核算法升 `xhigh` | `workspace-write` + `--worktree` |
| 边界清晰的轻量脚本 / 单测 / 样板执行 | `write` | `medium` | 简单杂活显式传 `low` | `workspace-write` + `--worktree` |
| 高危分歧举证倒置反诘 / 写入返工（**限 1 轮**） | `resume` | 继承原会话（不静默继承 `ultra` / `persistent`） | — | 继承原会话 |

> **窗口与投喂提示**：`gpt-6.3-astra` 已支持 **1.05M** 窗口，但仍必须把上下文缩窄到直接相关的文件、diff 与问题域，防止失焦跑偏。

### Step 2：构造精炼 Brief（定范围、定海拔、定验收）

按 [references/brief-templates.md](./references/brief-templates.md) 组织派单 Brief，聚焦高杠杆要素（不堆砌风格教条）：
1. **目标、海拔与禁止蔓延区**：顾问类写清讨论海拔（如 L1 只聊架构取舍，不下钻到代码行）；编码/审查类写明精确文件路径/diff 区间与严禁触碰的无关存量代码。
2. **运行环境、信任边界与已知不变量**（单机 CLI vs 公网 API、上游已做校验/锁、Fail-Fast 禁静默降级）。
3. **审查类自证纪律（`review` 必填）**：显式允许 `verdict: "approve"` + `findings: []`；要求如实填写 `assumptions`、`disproof_attempted`、`evidence_type` 与 `introduced_by_change`，拿不准的疑点分流至 `unverified_concerns`。
4. **可执行验收命令（`write` / `diagnose` 必填）**：注明必须实跑的测试/检查命令，防止早停或做错方向。

### Step 3：通过封装脚本调用 Codex CLI

始终使用 [scripts/run_codex_subagent.py](./scripts/run_codex_subagent.py) 发起调用（通过 `--prompt-file` 或 stdin 传入 Brief，Windows 下用 `python`）：

**示例 1：派 Astra 做 1-Shot 只读架构顾问（`--mode advise`，默认 `high`）**
```bash
python ~/.agents/skills/lzl-codex/scripts/run_codex_subagent.py \
  --mode advise \
  --cwd /path/to/repo \
  --prompt-file /tmp/codex_advise.txt
```

**示例 2：派 Astra (`xhigh`) 做只读对抗式审查（自动启用结构化 Schema + 确定性 `pre_audit`）**
```bash
python ~/.agents/skills/lzl-codex/scripts/run_codex_subagent.py \
  --mode review \
  --cwd /path/to/repo \
  --diff-base main...HEAD \
  --effort xhigh \
  --prompt-file /tmp/codex_review.txt
```
> 音视频/3D 录屏质检同样走 `--mode review`（默认 `high`）+ 模板 H，在 Brief 中直接给出目标 MP4 的相对路径，由 Astra 原生看/听媒体并输出带时间戳的 `findings`。

**示例 3：轻量执行（`--mode write`，默认 `medium`，简单脚本可显式 `--effort low`）**
```bash
python ~/.agents/skills/lzl-codex/scripts/run_codex_subagent.py \
  --mode write \
  --cwd /path/to/repo \
  --effort medium \
  --prompt-file /tmp/codex_write.txt
```
> 若当前主仓库存在未提交改动、且明确要求 Codex 基于这些未提交改动继续写代码（主会话此时不会并发改同一目录），传 `--in-place` 替代默认的 `--worktree`。

**示例 4：严格限 1 轮的反诘 / 返工（`--mode resume`）**
```bash
python ~/.agents/skills/lzl-codex/scripts/run_codex_subagent.py \
  --mode resume \
  --cwd /path/to/repo \
  --session-id <session_id> \
  --prompt-file /tmp/followup.txt
```

> **联网插件 / MCP 直调 `codex exec` 示例**（仅当封装脚本不适用时，仍严禁 `--dangerously-bypass-approvals-and-sandbox`）：
> ```powershell
> Get-Content -Raw -Encoding UTF8 brief.txt | codex exec -C <workdir> -m gpt-6.3-astra -c 'model_reasoning_effort="medium"' -c 'sandbox_workspace_write.network_access=true' --approve-for-me --skip-git-repo-check -o last.md -
> ```

### Step 4：★ 去噪消化与控辩对抗式二审（强制门禁）

完整 5 关证伪流水线与 6 类伪问题拦截清单见 [references/review-triage-rubric.md](./references/review-triage-rubric.md)。

1. **顾问 / 质检输出去噪（`advise` / 媒体质检）**：
   - 主会话自行剥离 Codex 回复里的防御性免责话术与车轱辘平衡句，核查核心前提后，提炼出明确判断与可落地的建议。
2. **代码审查结果二审（默认假阳性推定：先证伪，再立项）**：
   - **选二审轨道**（参考 `pre_audit.recommended_second_review_track`）：`0` 条扫检 `unverified_concerns`；`1~4` 条主会话过 5 关证伪核验；`≥5` 条或代码由主会话刚亲自编写时，派生独立只读 `research` 子代理（套用模板 F）专门证伪后再终审。
   - **四档双向举证裁决**：`✅ 采纳并解决`（必证可达或实跑复现） / `⚠️ 需用户拍板` / `⏭️ 延后仅记录` / `❌ 驳回`（必给分类 + 反证 `file:line`）。
   - **高危分歧最多 1 轮 `resume` 举证倒置反诘**（模板 E）。
3. **写入结果（Worktree / In-place Diff）裁决**：
   - 逐 hunk 读完 `git_changes.patch_file` 与 `untracked_files`，拦截早停 stub/TODO、静默降级、越界重构与“长时间做错东西”。
   - 返工最多 `resume` 1 轮，仍偏直接由主会话接手；合入后按需清理临时 worktree（`git worktree remove <worktree_path>`）。

### Step 5：主会话亲自修复、实测与人话汇报

- **发现归 Codex，修复归我**：Step 4 确认为 `✅` 的问题（以及 `anything2video` 视频样式/排版问题），优先由**主会话直接做最窄修复**，不要让 Astra 多轮原地补丁。
- 所有落地到主工作区的修改，必须由**主会话实跑真实测试/检查命令**确认通过后再汇报。
- 最终汇报给用户时**只输出主会话消化后的精炼人话**：
  1. 本次调用的模式、`model`/`effort`、`session_id`、二审轨道（若涉及 worktree，写明处理状态与 `qa_gate` 情况）。
  2. 核心结论 / **双向举证二审裁决表**（若为 `review`）。
  3. 实际已解决项与主会话验证结果。
