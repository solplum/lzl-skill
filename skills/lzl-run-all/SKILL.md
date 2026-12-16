---
name: lzl-run-all
description: 全流程测试框架（静态审查 + API/UI/CLI 动态测试，支持单选细节审查、只测UI或跑全流程，覆盖 Web/移动App/桌面/CLI）。触发：lzl-run-all、run-all、全流程/端到端/全链路测试、把X全流程测一遍。不含单测批跑与压测。
---

# Skill: lzl-run-all — 清单驱动的业务全链路测试框架

对任意项目（Web / Android / Flutter / 桌面 / CLI），按一份「流程清单」（`manifest.yaml`）跑三道门：门0 静态审查（全量代码+逻辑审查，调 `lzl-logic-review`）→ 门1 API/CLI 层跑通修绿 → 门2 界面层复测，覆盖问答题分叉全组合与异常探针。分工铁律：**脚本取证据、保可重复；AI 下判断**。

## 触发与模式选择（可单选可多选；缺省时问一次）

- 触发词：「全流程测试」「跑全流程」「E2E 全流程」「端到端测试」「全链路测试」「完整流程测试」「把 X 全流程测一遍」；模式词：「细节审查/细节问题查一遍」→ `detail`、「只测 UI/UI 审查」→ `ui`、「跑全流程」→ `full`。未带模式词 → `AskUserQuestion` 问一次（可多选）。

| 模式 | 跑什么 | 前置 | 结论口径 |
|------|--------|------|---------|
| `detail` 细节 | 门0 全量静态审查 + 重点深审面（竞态时序/记账状态机/配置矩阵/幂等），只审不修（修复走 logic-review `--fix` 授权） | 无，不起环境 | 只代表门0 |
| `ui` 界面 | 门2 体验审计（`experience-audit.md`）+ 回归基线对照 + 设备层级抽验 | 起环境；不要求门1 全绿 | 只代表门2 审计面 |
| `full` 全程 | 门0 + 门1 + 门2 业务流全组合与探针（完整 run-all） | 全前置 | 三门口径 |

- 多选按 `detail → ui → full` 顺序跑；**未选中的门记 NOT-RUN 披露，总结论不得写「全绿」**（「全绿」仅属于三门全跑的轮）。`ui` 独立跑时 API 层缺陷不在判定面，须披露。
- ZCode 端可用 saved workflow `run-all`（args：`projectDir`/`manifestPath`/`modes`）；其他端按本文件手工编排，铁律一致。

## 按需参考文档（长细则拆在 `references/`，主文件只留路由与铁律）

| 文件 | 内容 | 何时读取 |
|------|------|---------|
| [references/manifest-spec.md](references/manifest-spec.md) | 清单 `manifest.yaml` 格式规范 | 模式 B 起草或修改清单时 |
| [references/gate2-and-platforms.md](references/gate2-and-platforms.md) | 门2 多平台驱动分流表、AI 驱动通道规则、门2 判定通则（8 条） | 跑 `ui` 模式或进入门2 前必读 |
| [references/pitfalls-and-commands.md](references/pitfalls-and-commands.md) | 命令速查、demo_server 回归、失败定位分工与归因纪律、实战已知坑 | 跑脚本、排查失败、写清单或做根因分析时 |
| [references/regression-baselines.md](references/regression-baselines.md) | 回归基线黑名单（已废弃形态）与登记格式 | 铁律 10 登记、启动对账与门2 收尾对照时 |
| [references/device-matrix.md](references/device-matrix.md) | 设备层级判据、真机抽验与人耳终验披露（唯一详述出处） | 门2 设备选型/真机抽验/音视频终验时 |
| [references/experience-audit.md](references/experience-audit.md) | 门2 体验/安全审计清单（含执行分级与流式完成度 C 节） | 门2 收尾审计轮 |

## 铁律表（违反即失败）

| # | 铁律 |
|---|------|
| 1 | 跑真实测试前必须先 `--plan-only` 展示路径表+账单，**等用户明确确认才开跑**；无确认零执行 |
| 2 | 密钥只经清单的 `api_key_env`/`dsn_env` 环境变量名引用，永不写明文进清单或报告 |
| 3 | 环境启动（`environment.start`）由 AI 编排层执行；`run.py` 只做 health 复验，不就绪即快停，不静默重试启动 |
| 4 | 写操作请求永不自动重试（防重复副作用）；GET 才自动重试 2 次 |
| 5 | 报告与 `results.json` 必落盘到 `<项目>/tests/fullflow/reports/<时间戳>/`，只报结论不落盘 = 没完成 |
| 6 | 用户终审清单后才可跑真实测试；demo/模板跑不受此限 |
| 7 | 门0 静态审查不可静默跳过：默认必跑；清单写 `review: off` 或用户明示跳过时，报告记 `review=SKIPPED` 并披露原因 |
| 8 | AI 驱动的门2（非 web 平台）：每个动作须落证据（截图/UI 树/日志）到 `artifacts/agent-ui/<runID>/`，无证据不得计 PASS |
| 9 | 门2 存在「部分完成/挂账」路径 = 本轮**未收口**：交付必须带挂账清单（路径+卡点+已排除项），总结论不得记全绿；下轮先收口挂账再跑其余 |
| 10 | 回归基线黑名单：每修复一个用户可见缺陷，必须把「已废弃形态」登记进 `references/regression-baselines.md`（轮内当轮登记，轮外由下轮启动对账补录）；门2 收尾逐条断言旧形态未回潮，命中即 FAIL。能进 API 响应的反向锚点用 `json.not_contains` 落笔 |
| 11 | 门0 覆盖以文件计不以维度计：审查报告必须附「已审文件清单」，清单外源文件 = 未审，未清零不得记门0 全绿；清单 `# external-assets:` 声明的运行期外部资产（上传包/词表/配置文件）一并计入覆盖面 |

## 工作流

### 模式 A：项目已有清单（`<项目>/tests/fullflow/manifest.yaml`）

0. **启动对账（预检前必做，未做不得开跑）**：以 `<项目>/tests/fullflow/ledger.md` 为挂账唯一权威载体（每行：路径ID+卡点+收口判据+来源轮；交付挂账清单与 `# pending:` 注释均从它派生）。① grep 口头挂账关键词（`待真网/待联测/待真机/待人耳/待复测/待验收`——唯一出处）扫项目文档、交付摘要与项目记忆目录补录进 `ledger.md`；② 扫上轮以来修复记录（`git log` + 记忆 + 交付摘要）把新废弃形态补录进 `references/regression-baselines.md`；③ 对台账逐条收口或确认仍挂。
1. **预检（铁律 1 硬闸口）**：运行 `run.py --manifest <清单> --plan-only`（命令见 [references/pitfalls-and-commands.md](references/pitfalls-and-commands.md)），展示路径总数、分叉选择、探针实例数、预计调用量与时长后**停轮等用户明确确认**。
2. **门0（静态审查）**：调 `lzl-logic-review --full` 全量扫整个项目代码库 + `# external-assets:` 声明（及从启动脚本/README 反查补齐）的运行期外部资产，报告落 `<项目>/tests/fullflow/reports/<时间戳>-review/review.md`。重点深审竞态时序/记账状态机；blocking 先修再进环境，warning 披露后继续；跳过须按铁律 7 披露。
3. **环境启动**：按 `environment.start` 启动（`skill://<name>` / 命令 / `manual` 等待确认；Android/Flutter 用模拟器装启；桌面启动程序）。
4. **门1（API / CLI 层）**：跑 `run.py --gate api` + `report.py` + `diag.py`，AI 读报告按 [references/pitfalls-and-commands.md](references/pitfalls-and-commands.md) 的归因纪律补人话根因分析。
5. **修复循环**：有 RED → 定位 → 修 → `--only` 重跑失败路径 → 门1 全绿。
6. **门2（界面层）**：先读 [references/gate2-and-platforms.md](references/gate2-and-platforms.md)。Web 跑 `--gate ui`（缺 `ui:` 记 `UI-UNCOVERED` 并披露），AI 生成内容类的 PASS run 需用浏览器复核页面内容语义；非 Web 走 AI 驱动通道并落证据；`cli` 平台无门2 记 N/A。收尾对照 `regression-baselines.md` 与 `experience-audit.md`。
7. **交付（写给不读代码的人，三段式规范）**：合并三门结论 + 报告路径（有挂账则顶部列挂账清单并标「未收口」）。摘要固定三段：① 一句话总结论（过/没过/带条件过）；② 问题逐条写「问题是什么（用户可感知现象）→ 放着不管会怎样（用户/线上影响）→ 需要用户决策什么（修/不修/建议顺序）」；③ 不需要决策的归并一小节交代。禁止 R3/L1 等内部编号裸奔（仅可跟在人话名后作检索锚点）。

### 模式 B：项目还没有清单（清单编写助手）

1. 分析目标项目：确定 `target.platform`（`web`/`android`/`flutter`/`desktop`/`cli`），摸清接口层、界面入口与业务流程文档。
2. 识别**问答题分叉点**及各选项后续差异，确定需注入异常探针的步骤（取消/非法输入/重复提交）。
3. 读 [references/manifest-spec.md](references/manifest-spec.md) 并参照 `templates/demo.manifest.yaml` 起草 `<项目>/tests/fullflow/manifest.yaml`。头部维护 `# pending:`（由 `ledger.md` 派生）与 `# external-assets:`，`error_probes` 处注明前后端幂等语义。
4. **铁律 6：清单交用户终审**，通过后进入模式 A。
