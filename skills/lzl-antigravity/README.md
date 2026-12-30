# lzl-antigravity

在 Codex 中按需调用 Antigravity CLI（`agy`）。Gemini 可以主做一项可独立验收的工作，也可以复核 Astra 的方案或实现。Codex 保留最终验收职责。脚本不会自动合并、提交或推送代码。

## 什么时候用哪个模型

| 当前最需要的结果 | 优先考虑 | 何时重新选择 |
| --- | --- | --- |
| 把故障复现、修复并验证，或按设计稿实现复杂界面 | GPT-6.3 Astra | 缺少可运行的环境时，先由保留现场的一方取证 |
| 比较相互制约的方案，推演迁移或并发失败的条件 | Gemini Carbon | 已有稳定复现且需要改代码时，考虑 Astra |
| 快速调试已有功能，反复对照页面和接口 | Gemini Neon | 遇到跨模块、需要长期追踪的故障时，考虑 Astra |
| 按已有样例补测试、批量调整调用点 | Gemini Helium | 如果各调用点语义不同，先让 Neon 核对差异 |

从哪边发起请求，都先判断谁能完成并验证这一步。小任务能在当前会话直接完成时，通常不需要再调用另一个模型。

本技能的单模型入口只调用所选的 Gemini 模型。Astra 适合直接完成任务时，留在 Codex 即可。详见[两系模型分工与档位](references/model-routing.md)、[任务示例](references/tasks.md)和[技能说明](SKILL.md)。

Astra 写入默认 `high`，业务逻辑从这一档起步。按清单执行或照样例补测试可显式用 `medium`，这是最低档。Neon 日常开发用 `high`，大型功能的核心实现、复杂重构和疑难排障优先 Extra High（`xhigh`）。Helium 默认且最低 `high`，可升到 `xhigh`。

已允许额外用量时，交互开发、排障、审查和阻塞后续工作的 Astra 任务优先用 Fast，保持原推理强度。短小任务、非紧急后台工作或主要在等构建时不额外请求。单个难题需要独立反证时优先 Boost，多个方向可以独立推进时优先 Swarm。

审查发现一律逐条复审。核实触发条件、反证和真实影响，衡量修复成本及回归风险。仅在已授权时修复确实值得处理的问题，并逐项验证。

## 安装

需要 Python 3.10 以上、Git，以及已登录的 Antigravity CLI。已在 macOS 和 `agy 1.6.5` 上测试。执行 `agy models` 检查账号可用型号。单模型脚本依赖 [CLI 的非交互模式](https://antigravity.google/docs/cli/headless/)、结构化输出、会话级权限和 `--no-server`，本机参数以 `agy --help` 为准。

从包含 `skills/lzl-antigravity/` 的仓库根目录运行以下命令。若使用独立压缩包，请在解压目录将第一行改为 `src=lzl-antigravity`。

```bash
src=skills/lzl-antigravity
dest="$HOME/.agents/skills/lzl-antigravity"
mkdir -p "$(dirname "$dest")"
if [ -e "$dest" ] || [ -L "$dest" ]; then
  printf '已存在安装目录，请先检查内容或链接目标。\n'
else
  cp -R "$src" "$dest"
fi
```

安装后可以在 Codex 的新会话中这样说。

> 用 $lzl-antigravity 让 Neon 只读审查我指定的搜索组件和测试。重点检查连续搜索时是否会显示旧结果。由 Codex 复核，先不改代码。

## 原生多代理协作

授权后可从 Codex 发起和跟踪 Antigravity 的 Boost、Swarm 和 Teamwork。使用单独的 `coordination.py` 入口，需要 tmux。支持查看进度、切换 Swarm 面板、处理 Teamwork 访谈和结束会话。Boost 沿用主模型。Swarm 通常由 Neon High 协调，复杂成员默认请求 Neon Extra High，支持在面板逐项核对。详见[协作任务指南](references/coordination.md)。

## 单模型调用预览

在项目根目录运行。下面的预览不会启动模型，也不会写入项目。

```bash
runner="$HOME/.agents/skills/lzl-antigravity/scripts/run_antigravity_subagent.py"
python3 "$runner" --mode advise --model carbon --effort high --cwd . --dry-run \
  --prompt "比较两种兼容旧客户端的接口迁移方案。"
```

预期 `model` 为 `gemini-4-carbon-high`。实际调用时去掉 `--dry-run`。以下命令相互独立，按需要选用并替换示例路径。也可以用 `--prompt-file` 读取说明，或用 `--prompt -` 从标准输入读取。

```bash
python3 "$runner" --mode review --model neon --effort high --cwd . --file src/search.py --file tests/test_search.py \
  --prompt "检查空结果和重复请求的处理是否符合测试约定。"

python3 "$runner" --mode diagnose --model carbon --effort high --cwd . --file logs/example.txt --file src/search.py \
  --prompt "根据脱敏的时序日志区分缓存与响应乱序，给出验证办法。"

python3 "$runner" --mode write --model neon --effort xhigh --cwd . --allow src/search.py --allow tests/test_search.py \
  --prompt "重构搜索请求的并发控制，保留取消语义，补充乱序响应测试。"

python3 "$runner" --mode write --model helium --effort high --cwd . --allow tests/test_search.py \
  --prompt "只给搜索组件补充空结果测试，不修改实现。"

python3 "$runner" --mode resume --cwd . --resume-from "$summary_file" \
  --prompt "请核对上次结论依赖的输入条件，并给出已有材料中的证据。"
```

最后一条命令中的 `summary_file` 是首次调用输出的本地报告路径。只续接可信的成功记录，最多追问一次。不会继承临时测试授权。

## 单模型调用的数据、权限和验证

- **只读模式**使用单独的临时目录。用 `--file` 明确选择文件，或用 `--diff` 提供 `--cwd` 内相对 HEAD 的已跟踪变更。`--diff-base main...HEAD` 用于比较分支。差异不包含未跟踪文件。先检查是否含敏感内容。脚本要求禁止文件写入、终端命令和外部工具，结束时比较输入文件的校验值。
- **写入模式**创建基于当前提交的 Git worktree，模型可读取该提交的项目文件。运行前确认可以共享这些内容。未提交改动不随工作目录复制，任务独立时可显式用 `--from-head`。每个允许修改的文件传一次 `--allow`。脚本事后检查 Git 可见的改动，不能阻止编辑动作，也不能检查全部被 Git 忽略的文件。仅在可信项目中运行。
- **工具授权**沿用客户端的[权限规则](https://antigravity.google/docs/permissions/)，启用终端沙箱。需要子会话运行已授权的测试时，`write` 可选 `--permit-check "python3 -B -m unittest -q"`。这是本轮命令前缀授权，可能匹配附加参数。不要对不可信代码使用。脚本要看到指定命令的成功退出记录才会接受该检查。被拒绝时报告错误，不修改全局配置。
- **交付**查看 `ok`、`result`、`directory` 和 `summary_file`。审查结果中的 `pre_audit.items` 按顺序标记待复审项。`request_changes` 和 `ok` 都不能作为直接修复的依据。写入另有 `changes.patch_file`，包含 Git 可见的新增文件。主会话审阅后先执行 `git apply --check`，取得授权后再合入并复测。
- **本地文件**保存在系统临时目录，含输入副本、事件日志和可能的补丁。它们可能包含敏感信息，不要直接发布。需要保留的结果先另行保存。确认修改已安全保留后再清理临时工作目录。脚本不自动删除或覆盖用户改动。

在技能目录中运行 `python3 -B -m unittest discover -s tests -v` 可执行离线验证，不消耗模型额度。
