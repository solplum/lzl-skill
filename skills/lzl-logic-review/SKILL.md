---
name: lzl-logic-review
description: 统一逻辑审查入口（双层视图 + 影响域聚类，含代码 11 维与内容 7 维审查），默认只审不修、报告先行，自动修复需 --fix 授权。触发：lzl-logic-review、/logic-review、逻辑审查、审查一下、审查代码/设计。
---

# 逻辑审查 / Logic Review (`lzl-logic-review`)

统一的逻辑审查入口，完全自包含。**默认只审不修、报告先行**——自动修复必须显式授权（`--fix` 或报告后用户确认）。核心原则：① **双层视图**（第一层业务人话决策摘要 + 第二层精确技术修复方案）；② **影响域聚类**（🔴 阻断 / 🟡 隐患 / ⚪ 债务，拒绝扁平列表爆炸）；③ **证据优先**（确证带 `path:line` 与后果链，待核实不定级）。

## 按需参考文档（长细则拆在 `references/`，按阶段读取）

| 文件 | 内容 | 何时读取 |
|------|------|---------|
| [references/code-checklist.md](references/code-checklist.md) | 代码审查 11 维详细检查项 | 执行 `--code` 或 `--full` 代码审查时必读 |
| [references/content-checklist.md](references/content-checklist.md) | 内容审查 7 维检查项（含 Web 视觉判定与 skill/配置专用项） | 执行 `--content` 或 `--full` 内容审查时必读 |
| [references/report-templates.md](references/report-templates.md) | 报告 6 条纪律、后果链三问、反模式清单与三类完整输出模板 | 输出最终报告前必读 |
| [references/fix-and-loop.md](references/fix-and-loop.md) | 缺陷定级树、自动修复白名单、标准 3 轮 / 目标驱动 5 轮闭环 | 触发 `--fix`、确认修复或目标驱动模式时必读 |

## 触发命令

| 命令 | 做什么 |
|------|--------|
| `/lzl-logic-review` / `/logic-review` / `/逻辑审查` | 自动检测上下文，选审查子集，出双层视图报告 |
| `--code` / `--代码` | 只跑代码审查（11 维） |
| `--content` / `--内容` | 只跑内容审查（7 维） |
| `--full` / `--全部` | 代码 + 内容全开（全量扫描自动启用影响域聚类） |
| `--report` / `--报告` | 只出报告（默认行为，显式声明用） |
| `--fix` / `--修复` | 授权自动修复闭环（读 `references/fix-and-loop.md`） |

## 第一步：上下文检测与验证纪律前置

指定参数时直接执行；无参数时先采集信号并按优先级自动选模式：
- **信号**：未提交变更（`git status --porcelain` / `git diff --stat`）、指定审查区间（fixed point / 分支 / PR）、spec/plan 变更（`docs/superpowers/{specs,plans}/`）、UI 文件变更（`html/tsx/jsx/vue/css`）、明确目标指标（数字+单位）、刚宣称“做完了/完成了”。
- **优先级**：① 明确目标指标 → 目标驱动模式（读 `references/fix-and-loop.md`）；② 宣称完成/提交前 → `--full`（先过下方验证纪律）；③ 代码+页面变更 → `--full`；④ 仅代码变更 → `--code`；⑤ 仅计划/spec 变更 → `--content`；⑥ 无明确信号 → **不要全开**，一句话反问审代码 / 内容 / 全部。

**验证纪律前置（宣称完成/提交前启用）**：没有本轮实跑证据，任何“通过/完成”主张均不成立——测试通过须本轮输出 0 失败、构建成功须构建命令 exit 0（lint ≠ 编译）、bug 修复须复现原症状验证通过、需求完成须逐条对照清单。出现“应该/大概/看起来没问题”即停下跑命令取证。

## 第二步：代码审查子系统（读 `references/code-checklist.md`）

- **路径 A（工作区未提交变更，默认）**：对象为 `git diff HEAD` + 未跟踪新文件；需求对齐（维 8）对照本会话任务或最近 plan/spec（无则标注“无 spec 可对照”）。
- **路径 B（已提交区间，给了 fixed point）**：① `git rev-parse <fixed-point>` 与 `git diff <fixed-point>...HEAD` 非空校验（留 `git log --oneline`）；② 按序找 spec 源（issue 引用 → 指定路径 → `docs/`/`specs/` 匹配文件，无则降级任务描述不猜）；③ **两轴分审且分开报告、不合并排序**：**Standards 轴**（对照仓库成文规范逐处报硬违反与判断题，不报 lint 已查项）+ **Spec 轴**（报缺失/范围蔓延/疑似做错，引 spec 原句）；④ 其余维度对照 `code-checklist.md` 补齐。
- **11 维执行与子集**：
  - 维度：1 功能正确性、2 安全红线（触及敏感代码跑深扫）、3 性能、4 代码质量、5 可维护性、6 架构对齐、7 变更风险、8 需求对齐、9 测试覆盖、10 技术选型（自带联网核验）、11 结构与冗余（**范围例外**：触及文件 + 未跟踪新文件做全文结构扫；项目级扫仅在模块完成/重构/提交前或显式要求时做，最高 🟡 不升 🔴）。
  - 子集：刚写完小段 → `1,2,4,8,9 + 11 快扫`；模块完成 → `1–11`（安全 warning，11 全文+项目级）；重构既有代码 → `4,6,7,11` + 条件触发 `1,3,9`；提交/PR 前 → `1–11`（安全 blocking，11 全文+项目级）。

## 第三步：内容审查子系统（读 `references/content-checklist.md`）

- **7 维子集**：计划/spec 刚写完 → `①④⑤⑦`；页面/UI 刚做完 → `③⑤⑥⑦` + 条件触发 `②`；宣称做完/提交前 → `①–⑦`；brainstorming 嵌入 → `①④⑤⑦`。
- **条件规则**：维 ③（视觉质量）仅 Web 前端启用，其他栈跳过并在“未执行维度”说明；审查 skill/配置文件（`SKILL.md`/`AGENTS.md`/规则文件）按 `--content` 跑并加跑维 ⑦ 专用附加项，只报结构问题并给最小改写方案、不动手。
- **证据纪律**：逐项判 PASS/FAIL。FAIL 先定态再定级——**确证**须带 `path:line`（或段落定位）+ 完整后果链；**待核实**（缺 diff 外决定性事实）只写“现象 + 缺哪个事实 + 核实方法”，**永远不定级**；两态都够不上则不进报告。每执行维度至少抽 1 项关键 PASS 附一行证据。

## 第四步与第五步：修复闭环与最终输出

- 输出报告前必读 [references/report-templates.md](references/report-templates.md)，严格按双层视图、影响域聚类与反模式清单生成 `REQUEST_CHANGES` / `APPROVE` / `NEEDS_DISCUSSION`。
- 收到 `--fix` 或修复确认后必读 [references/fix-and-loop.md](references/fix-and-loop.md)，仅白名单小缺陷可自动修（修完必跑测试，失败回滚），大缺陷停下请用户决策。

## 可选加速（全部可缺席，缺失自动跳过并注明）

| skill | 有它时的增益 |
|-------|------------|
| `review` | 区间审查两轴可委托并行子代理跑 |
| `validate-agent` | 维 10 选型核验可委托执行 |
| `security` | 深扫发现系统性安全问题时升级专项审计 |
| `verification-before-completion` | 组合执行全局验证纪律 |
| `skill-optimizer` | 审 skill 文件发现结构问题时移交重写/瘦身 |
