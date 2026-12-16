# 命令速查、失败归因纪律与实战已知坑（lzl-run-all）

> 本文件由 [SKILL.md](../SKILL.md) 按需拆分，在运行 `run.py` / `report.py` / `diag.py`、编写或排障清单、做失败根因分析或回归测试本 skill 自身时读取。

## 命令速查

```bash
# 只看路径表与账单，不执行（铁律 1 硬闸口的前半步）
uv run --with pyyaml python <skill>/executor/run.py --manifest <清单> --plan-only
# 门1
uv run --with pyyaml python <skill>/executor/run.py --manifest <清单> --gate api
# 门2（门1 全绿后）
uv run --with pyyaml python <skill>/executor/run.py --manifest <清单> --gate ui [--only-gate-failed]
# 只重跑某些路径
uv run --with pyyaml python <skill>/executor/run.py --manifest <清单> --gate api --only <路径ID> [<路径ID>...]
# 封顶防爆
uv run --with pyyaml python <skill>/executor/run.py --manifest <清单> --gate api --max-paths 6
# 报告 + 失败定位（run.py 结束后）
uv run --with pyyaml python <skill>/executor/report.py --report-dir <reports/<时间戳>>
uv run --with pyyaml python <skill>/executor/diag.py  --report-dir <reports/<时间戳>>
```

## 验证本 skill 自身

`templates/demo_server.py` 是零依赖的 3 步 2 叉演示服务：
1. `uv run python <skill目录>/templates/demo_server.py --port 8765` 起服务；
2. `FULLFLOW_ALLOW_PRIVATE_TARGET=1 uv run --with pyyaml python <skill目录>/executor/run.py --manifest <skill目录>/templates/demo.manifest.yaml`（先加 `--plan-only` 看路径表，去掉后加 `--gate api` 跑门1；首次改动 `run.py` 后必跑）。
3. demo 清单含 cli 步骤（`env_cli_check`），一并回归 cli 执行路径。

## 失败自动定位的分工与归因纪律

- `diag.py` 只取证不下结论：失败时间窗内的日志错误行（清单 `diagnosis.logs`）、与同批次 PASS run 的响应结构 diff、变量快照 + 建议核查语句（配置化 SQL 被安全闸口禁止，数据库取证由你按快照手工执行）。
- **AI 在报告末尾补「根因分析」节**：综合线索给假设与修复建议，用人话写。
- **归因纪律**：「偶发/网络抖动/环境问题」不允许单独作结论——必须附可证伪的复现手段（复现步骤/复跑次数/预期观察信号），给不出的归因视为未定位，路径按挂账处理（铁律 9）。同一输入时好时坏 = 概率性功能缺陷，不是环境噪声，别用「偶发」解释掉。

## 已知坑（来自实战首战与既有教训）

- **内容级断言盲区实证**（2026-09 云开/eli5 鸿蒙 app 首战）：整句提问直接丢搜索引擎召回垃圾，门2 以「渲染成功+解析器单测锁定」计 PASS，模型自述「搜索系统弄错了」漏网；失败轮又被归因偶发网络挂账——必须执行判定通则与归因纪律。
- **MiniMax-M3 响应带 `<think>` 段**：`llm_match` 已剥离，换模型后读题异常先查这里。
- **fuzzy 读题输入源按门切换**：API 门用响应文本，UI 门读页面文本（`fork.read: "$page"`）。
- **目标有登录态时**：清单的 ui 段以 login 步骤开头，框架不内置登录魔法。
- **cli 步骤 argv 直传（`shell=False`）**：复合命令拆步骤；字符串命令经 shlex 切词，带反斜杠的 Windows 路径参数改用列表写法（见 `manifest-spec.md`）。
- **cli 步骤没有 `env` 字段**：环境变量只能由编排层在**父 shell export**（子进程继承），或命令/路径写全路径——实测门1 首跑 RED 源于 `JAVA_HOME` 指着缺 `jlink.exe` 的 IntelliJ JBR。
- **`health` 段只认 HTTP dict**（`method`/`url`/`expect`），写成列表 `run.py` 直接崩 `AttributeError`——CLI 型目标要么省掉 health，要么把就绪检查做成可执行 cli 步骤（`assert text_contains`）。
- **`platform=cli` 时 ui 步骤不被 `run.py` 执行**：它们只是给 AI 驱动层读的规格，逐条驱动后按铁律 8 手写 `agent_results.json`，并在报告里写明「本平台门2=AI 驱动」。
- **断言锚点别选输入框占位符或列表文案**：占位符恒在屏上（「问我任何问题…」命中即假绿）、列表标题常出现多处——选该状态下唯一且语义独立的标志（如引导页 chips），且**先 dump 确认再断言**。
- **AI 驱动门2 的取数口径**：uiautomator / ArkUI `dumpLayout` **会漏长文本节点**、只含屏上节点，Toast 也不在树里 → 内容级断言以截图为准，机制证据看应用逐步日志（Android `logcat -s <tag>`、鸿蒙 hilog）。
- **门0 全量审查可按项目分派子代理并行通读**（一项目一代理），主代理只读其报告复核关键发现并定级——3–4k 行规模项目更省主上下文；但 blocking 结论必须主代理回读 `文件:行号` 自证后再改代码。
- **Flutter 应用 `android_ui_describe` 依赖语义树**：模拟器上先激活辅助功能（点一次无障碍），否则 UI 树只有少量节点。
- **慢源站/跨海目标 `goto` 超时**（2026-09-23 destiny 实战）：步骤写 `timeout_s: 秒` 已参数化；`networkidle` 尽力而为（长轮询/慢字体永不空闲），`load` 事件即视就绪，勿拿 `networkidle` 超时判死步骤。
- **`{rand4}` 每 run 一值**（2026-09-23 修正）：所有变量共享同一随机码——内容级探针「写入时嵌 `{rand4}`、断言时引用同 run 变量」才能对上；且 `{rand4}` 只能写在 `variables:` 值里间接引用，直接写步骤 cfg 会报「引用未声明变量」。
- **回归已废弃交互形态**（2026-09 destiny 实证）：奇门/中医 AI 解读在流式既定后回退成百分比进度条，三门全绿无人报警——修复后按铁律 10 登记反向锚点进 [regression-baselines.md](regression-baselines.md)，门2 收尾逐条断言；轮外修复靠下轮「启动对账」补录。
- **流式断流与首字延迟漏网**（语音/流式项目实证）：SSE 正常关闭 + 半截内容 = status200 + contains 全过——按「流式完成度」在门2 收尾做 API 全文对照与首字时间断言。
- **模拟器过 ≠ 真机过**（云开实证）：MIUI 无障碍高频闪断丢悬浮球仅真机可见；抽屉 ⚙✕ 与 ☰ 撞位模拟器肉眼可见却漏网——按 [device-matrix.md](device-matrix.md) 抽验真机并披露。
- **重连重放 + 多通道落库**（IM 项目实证）：WS 重连整批重推 + AI 回复按通道各写一次——DB 一条、显示层翻倍，规则见 [regression-baselines.md](regression-baselines.md) R4。
- **静默不响应也是失败**（IM 项目实证）：配置矩阵三根因（零绑定技能、触发者扣分不足、上传包毒过滤器误杀）让 AI 不说话且无报错——按「配置矩阵覆盖」覆盖。
- **口头挂账无人收口**（云开实证）：口头挂账只写记忆不进 ledger——按「启动对账」grep 待验收关键词补录后收口；模拟器/离线验不了的面不得以「已过」记收口。
