# Logic Review · 逻辑审查 (`lzl-logic-review`)

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Checklist](https://img.shields.io/badge/checklist-11%2B7_dimensions-blue)
![Dual-view](https://img.shields.io/badge/view-dual--layer_human--first-brightgreen)
![Self-contained](https://img.shields.io/badge/dependencies-none-brightgreen)
![Agent CLIs](https://img.shields.io/badge/works_with-Claude_Code%20%7C%20Codex%20%7C%20Kimi-orange)
![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)

**简体中文** | [English](#english)

---

## 简体中文

> AI 把活干完，跟你说"做完了"。
> 装修队说干完了，你会找个验收员再入住——
> 这个 skill 就是给 AI 配的验收员：不轻信、按清单查、每个问题都拿证据说话。

一句话：给所有用 AI 干活的人（**不要求你会写代码**）一个"审查按钮"——AI 交活之前，先按 18 张检查单过一遍；**采用人话双层视图**（第一层业务决策人话版，第二层技术排查实现版），全量扫描按影响域场景聚类，说清楚普通人会遭遇什么事；没有证据或推不出业务后果的，不许写进报告。

### 它解决什么问题

用 AI 写代码、写方案，最常见的三种翻车：

| 翻车 | 你遇到的 | 本 skill 替你查 |
|------|---------|----------------|
| **说做完就做完了** | AI 自信满满宣布完成，其实测试没跑、页面根本打不开 | 提交前强制核验证据：没有本轮跑出来的命令输出，"完成"两个字不成立 |
| **问题藏在细节里** | 密钥写死在代码里、数据量一大接口就卡死、你没要的功能被偷偷做了一堆 | 代码 11 维 + 内容 7 维逐项过单：边界条件、安全红线、性能、需求对齐全在单子上 |
| **报告看不懂、全是技术黑话** | 满屏 `path:line`、N+1 查询、TLS 终结、状态机未收敛，非技术人员完全抓瞎 | **双层视图 + 人话翻译**：第一层讲清业务体感（卡死几秒、手机号泄露、金额算错），第二层给开发看技术改法 |

### 它是怎么做到的

| | 机制 | 一句话 |
|---|------|--------|
| 📢 | **双层视图（人话优先）** | 第一层是所有人都能看懂的业务影响与决策摘要（杜绝纯代码黑话），第二层是给开发者的技术排查与修复方案 |
| 🗂️ | **全量扫描场景聚类** | 全量扫描告别扁平列表轰炸，自动聚类为三大影响域：🔴 核心体验与安全阻断、🟡 潜在隐患与规模风险、⚪ 技术债务 |
| 📋 | **18 维双清单** | 代码 11 维（功能正确性/安全/性能/需求对齐/测试覆盖/结构与冗余……）+ 内容 7 维（设计合理性/可运行性/一致性/残留物……），按场景自动裁剪 |
| 🔍 | **两态证据纪律** | 每条问题必须带具体位置与人话后果链（谁会踩到、怎么坏、修好变成什么）；推不出真实坏结果的，不许进报告 |
| 🚦 | **分级 + 只审不修** | 🔴 阻断 / 🟡 警告 / ⚪ 待核实；默认只出报告不改代码，输入 `--fix` 才授权白名单安全修复并跑测试验证 |
| 🧩 | **自包含** | 区间审查两轴、技术选型联网核验、安全深扫、验证纪律全部内置——克隆即用，不依赖任何其他 skill |

### 真实报告长什么样

以下为浓缩样例，采用全新**双层视图**呈现：

```markdown
## ⚠️ 逻辑审查报告 — 存在核心体验卡顿与隐私泄露风险，建议先修再发

审查范围：工作区 3 文件 +120/−45 ｜ 模式：code ｜ 修复轮 0/3

---

### 📢 第一层：业务与决策摘要（所有人可读）

- **当前定调**：发现 1 个严重性能卡顿问题（列表白屏）+ 1 个隐私泄露风险
- **决策建议**：建议先修复卡顿与隐私项（可自动或快速修复），无阻断后再合并

#### 影响汇总（按影响域分类）
| 影响域 | 严重度 | 涉及场景/功能 | 普通人/业务能感受到的影响（人话） |
|--------|--------|--------------|----------------------------------|
| 🔴 核心体验 | Blocking | 用户列表查询 | 列表数据过千后，前端页面卡顿 3 秒以上甚至白屏超时 |
| 🔴 安全隐私 | Blocking | 日志输出 | 用户的手机号等隐私信息会被明文打印到公开日志中 |

---

### 🛠️ 第二层：技术排查与修复方案（供技术人员/自动修复执行）

#### 🔴 B1 · 性能卡顿 · `src/list.ts:42`
- **代码现象**：循环内执行 `db.query`，50 个用户产生 51 次数据库网络往返。
- **业务体感**：当前本地数据少（80ms），生产环境列表过千时拖慢到 3 秒以上，前端直接白屏超时。
- **技术解法**：改为单次 `IN` 批量查询。
- **守住不变量**：保持出参结构 `UserInfo[]` 完全不变，无额外字段缺失。
- **可验证终态**：任意数据量稳定在两次往返以内。

#### 🔴 B2 · 隐私泄露 · `src/x.ts:12`
- **代码现象**：`console.log` 直接输出完整 `user` 对象。
- **业务体感**：测试/生产日志中暴露用户手机号明文。
- **技术解法**：清理调试输出，仅保留必要脱敏字段或 traceId。

---
处理选项（回复编号或命令）：
1. 🛠️ **一键自动修复**：清理隐私日志与小缺陷，并自动跑测试验证（回复 `1` 或 `修`）
2. 🔍 **详查某项**：展开具体技术改动方案（回复 `2 B1` 或 `详谈 B1`）
3. 🚀 **暂缓放行**：确认已知风险，跳过本次审查（回复 `3` 或 `过`）
```

注意：非技术决策者看第一层即可拍板；负责修复的开发人员看第二层即拿即改。

### 30 秒上手

```bash
# 克隆到 agent CLI 的 skills 目录（以 Claude Code / Codex 为例）
git clone https://github.com/solplum/logic-review.git ~/.claude/skills/lzl-logic-review
```

然后在对话里直接开口：

| 你说 | 发生什么 |
|------|---------|
| "帮我审查一下" | 自动判断场景、选审查范围，出报告 |
| "审查一下代码" / `--code` | 只查代码（11 维） |
| "审查一下方案" / `--content` | 只查方案/文档/页面（7 维） |
| "全部审查" / `--full` | 代码 + 内容全查（宣称完成、上线前用这个） |
| "修吧" / `--fix` | 授权自动修复：安全类小问题直接修并跑测试验证，大问题仍停下来等你拍板 |

支持 Claude Code / Codex CLI / Kimi Code 等任何读 `SKILL.md` 的 agent 环境。
审查过程数据全在本地，不上传你的代码。

### 什么时候用

- ✅ AI 说"我做完了 / 修好了"——先审查再验收
- ✅ 提交代码、发 PR 之前
- ✅ 方案、计划、需求文档刚写完，想找人挑刺
- ✅ 做了个页面，想查有没有占位符残留、有没有打不开的坑
- ❌ 它不替你写代码——是验收员，不是施工队

### 工作原理（给想深究的人）

1. **上下文检测**——看 git 状态和对话信号自动选模式（刚写完小功能 / 模块完成 / 宣称完成 / 提交前），判断不了就一句话反问，不瞎猜。
2. **按时机裁剪维度**——小改动只查高相关几维；模块完成、提交前才全量 18 维 + 项目级扫描，控制每次审查的成本。
3. **两态证据纪律**——问题分「确证」（触发条件、受害者、坏结果全部可指证，必须带位置）和「待核实」（缺一个外部事实：只告诉你缺什么、去哪核实，不定级不吓唬人）。
4. **修复闭环**——只有"纯安全类"修复（清理调试输出、替换占位符、修对比度数值）会自动动手，修完必跑测试，测试挂了就回滚并如实报告；动结构、动行为的修复一律列为建议等拍板；3 轮修不好就停下来升级给人，禁止无限循环。
5. **报告纪律**——位置格式可点击、后果按真实严重度写、禁止"提升代码质量"式空话、禁止无证据打勾、级别说不出具体坏结果就降档。

### 常见问题

**Q：它会不会乱改我的代码？**
默认完全不动。`--fix` 之后也只有白名单内的纯安全修复会自动执行且必跑测试验证；大改动永远先问。

**Q：不懂代码能用吗？**
能。报告是给人看的：一行"一句话后果" + 通俗解释，你只需要决定修不修。

**Q：和直接让 AI"帮我看看代码有什么问题"有什么区别？**
随口一问得到随口的答案："看起来没问题"。区别在于三件事全部定死：**查什么**（清单定死）、**什么算问题**（证据纪律定死）、**多严重**（级别锚点定死）——不随 AI 心情波动。

---

## English

> The AI finishes the job and tells you "done".
> When a renovation crew says they're done, you bring in an inspector before moving in —
> this skill is the inspector for your AI: no blind trust, checklist-driven, every finding backed by evidence.

One line: a "review button" for everyone who gets work done with AI (**no coding required**) — before the AI hands over, it runs the work through 18 checklist dimensions; every finding points to the exact file and line and explains what will go wrong; findings without evidence are not allowed in the report.

### The problems it solves

| Failure mode | What you experience | What this skill checks for you |
|--------------|--------------------|------------------------------|
| **"Done" means nothing** | AI confidently declares completion — but tests never ran, the page doesn't even open | Mandatory evidence gate before commit: without fresh command output from this round, "done" doesn't count |
| **Trouble hides in details** | Hardcoded API keys, an API that times out once data grows, features you never asked for | Code 11 dimensions + content 7 dimensions, item by item: edge cases, security red lines, performance, requirement alignment |
| **Reports you can't understand** | Jargon overload (`path:line`, N+1 queries, TLS termination, un-converged state machines) leaves non-technical users lost | **Dual-layer view + plain translation**: Layer 1 explains real business/user impacts (freeze for 3s, privacy leak, calc errors); Layer 2 gives developers exact fixes |

### How it works

| | Mechanism | In one line |
|---|-----------|-------------|
| 📢 | **Dual-layer view (human-first)** | Layer 1 gives non-technical leaders a plain-language verdict and impact summary; Layer 2 provides developers deep technical fixes |
| 🗂️ | **Impact-domain clustering** | Replaces flat list explosions with 3 clusters: 🔴 Core user experience & security blockers, 🟡 Latent risks & scale traps, ⚪ Tech debt |
| 📋 | **Dual checklists, 18 dimensions** | Code: 11 dimensions (correctness / security / performance / requirement alignment / test coverage / structure & redundancy…). Content: 7 dimensions (design soundness / runnability / consistency / leftovers…). Auto-trimmed to the occasion |
| 🔍 | **Two-state evidence discipline** | Every finding must carry concrete location and plain-language consequence; if you can't name the real-world impact, it doesn't enter the report |
| 🚦 | **Severity + review-first** | 🔴 blocker / 🟡 warning / ⚪ needs-verification; by default changes nothing — `--fix` authorizes whitelist auto-repair verified by tests |
| 🧩 | **Self-contained** | Two-axis diff-range review, web-validated tech choices, deep security sweep, verification discipline — all built in. Clone and use; no other skills required |

### What a real report looks like

Condensed sample, rendered in the new **Dual-Layer View**:

```markdown
## ⚠️ Logic review report — Core UX freeze & privacy risks detected, fix recommended before release

Scope: working tree, 3 files +120/−45 ｜ Mode: code ｜ Fix round 0/3

---

### 📢 Layer 1: Business & Decision Summary (readable by anyone)

- **Verdict**: 1 severe performance freeze (white screen) + 1 privacy leak detected.
- **Recommendation**: Fix severe UX and privacy issues first (auto/quick fix available) before merge.

#### Impact Summary (grouped by domain)
| Domain | Severity | Scene / Feature | Real-world impact in plain language |
|--------|----------|-----------------|--------------------------------------|
| 🔴 Core UX | Blocking | User list query | Once rows exceed 1k, the UI freezes for 3s+ or times out to a white screen |
| 🔴 Security/Privacy | Blocking | Logging output | User phone numbers and personal data are logged in plaintext |

---

### 🛠️ Layer 2: Technical Deep-Dive & Remediation (for developers / auto-fix)

#### 🔴 B1 · Performance Freeze · `src/list.ts:42`
- **Code Phenomenon**: `db.query` inside a loop; 50 users generate 51 round trips.
- **User Sensation**: Currently fast on small test sets (80ms), but past 1,000 rows in production it takes 3s+ causing frontend white screens.
- **Technical Fix**: Batch into a single `IN` query.
- **Invariant**: Retain `UserInfo[]` return structure identically without dropping fields.
- **Verifiable End State**: Stable at ≤2 round trips at any dataset scale.

#### 🔴 B2 · Privacy Leak · `src/x.ts:12`
- **Code Phenomenon**: `console.log` dumps complete `user` object.
- **User Sensation**: Plaintext user phone numbers exposed in production logs.
- **Technical Fix**: Remove debug log, retain only sanitized IDs/traceId.

---
Options (reply with number or command):
1. 🛠️ **Auto-fix safe items**: Clean up privacy logs and minor issues with test verification (reply `1` or `fix`)
2. 🔍 **Details on an item**: Expand technical implementation details (reply `2 B1` or `discuss B1`)
3. 🚀 **Defer & proceed**: Acknowledge known debt and approve (reply `3` or `pass`)
```

Note: Leaders can make decisions from Layer 1; developers can pick up and fix code directly from Layer 2.

### 30-second setup

```bash
# Clone into your agent CLI's skills directory (Claude Code / Codex shown)
git clone https://github.com/solplum/logic-review.git ~/.claude/skills/lzl-logic-review
```

Then just talk to your agent:

| You say | What happens |
|---------|-------------|
| "review it" | Auto-detects the context, picks a scope, produces the report |
| `--code` | Code only (11 dimensions) |
| `--content` | Plans / docs / pages only (7 dimensions) |
| `--full` | Both (use before claiming done, before shipping) |
| `--fix` | Authorizes auto-repair: safe small fixes get applied and verified by tests; big decisions still stop and ask you |

Works with any agent that reads `SKILL.md` — Claude Code, Codex CLI, Kimi Code, and friends.
Everything stays local; your code is never uploaded.

### When to use it

- ✅ The AI says "done / fixed" — review before you accept
- ✅ Before committing code or opening a PR
- ✅ A plan / spec / PRD is freshly written and you want it stress-tested
- ✅ A page was just built — check for leftover placeholders and broken flows
- ❌ It does not write code for you — it's the inspector, not the crew

### Under the hood (for the curious)

1. **Context detection** — reads git state and conversation signals to pick a mode (small feature just written / module complete / claiming done / pre-commit); when signals are unclear it asks one question instead of guessing.
2. **Dimension trimming by occasion** — small changes review only the relevant dimensions; full 18 + project-level scans run at module completion and pre-commit, keeping review cost proportional.
3. **Two-state evidence discipline** — findings are either **confirmed** (trigger, victim, and consequence all demonstrable, location mandatory) or **needs-verification** (one external fact missing: the report tells you which fact and how to check it — never graded, never dramatized).
4. **Repair loop** — only "purely safe" fixes (debug output cleanup, placeholder replacement, contrast values) run automatically and must pass tests afterward — a failing test rolls the fix back and reports honestly. Structural and behavioral fixes are always suggestions awaiting your call. A hard cap of 3 rounds escalates to a human instead of looping forever.
5. **Report discipline** — clickable locations, consequences written at true severity, no "improve code quality" filler, no checkmarks without evidence, severity downgrades when no concrete failure can be named.

### FAQ

**Q: Will it mess with my code?**
Not by default. Even with `--fix`, only whitelist-safe repairs run automatically and each must pass tests; big changes always ask first.

**Q: Can I use it without knowing how to code?**
Yes. Reports are written for humans: one-line consequence + plain explanation — your only job is deciding what gets fixed.

**Q: How is this different from just asking the AI "any issues in my code?"**
A casual question gets a casual answer: "looks fine." The difference is that three things are fixed by design: **what gets checked** (the checklist), **what counts as a problem** (evidence discipline), and **how severe it is** (severity anchors) — none of it subject to the AI's mood.

---

## License

[MIT](LICENSE) © sol (solplum)
