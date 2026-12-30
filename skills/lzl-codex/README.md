# lzl-codex

在 Antigravity 里按需调用 Codex CLI。GPT-6.3 Astra 可以主做一项可独立验收的工作，也可以复核 Gemini 的方案或实现。只有用户已授权 Codex 参与时才会启动它。

## 什么时候用哪个模型

| 当前最需要的结果 | 优先考虑 | 何时重新选择 |
| --- | --- | --- |
| 把故障复现、修复并验证，或按设计稿实现复杂界面 | GPT-6.3 Astra | 缺少可运行的环境时，先由保留现场的一方取证 |
| 比较相互制约的方案，推演迁移或并发失败的条件 | Gemini Carbon | 已有稳定复现且需要改代码时，考虑 Astra |
| 快速调试已有功能，反复对照页面和接口 | Gemini Neon | 遇到跨模块、需要长期追踪的故障时，考虑 Astra |
| 按已有样例补测试、批量调整调用点 | Gemini Helium | 如果各调用点语义不同，先让 Neon 核对差异 |

从哪边发起请求，都先判断谁能完成并验证这一步。小任务能在当前会话直接完成时，通常不需要再调用另一个模型。

本技能只调用 `gpt-6.3-astra`，保留当前 Antigravity 会话的模型设置。详见[两系模型分工与示例](references/model-routing.md)。

Astra 写入默认 `high`，业务逻辑从这一档起步。按清单执行或照样例补测试可显式用 `medium`，这是最低档。Neon 日常开发用 `high`，大型功能的核心实现、复杂重构和疑难排障优先 Extra High（`xhigh`）。Helium 默认且最低 `high`，可升到 `xhigh`。

已允许额外用量时，交互开发、排障、审查和阻塞后续工作的 Astra 任务优先用 Fast，保持原推理强度。短小任务、非紧急后台工作或主要在等构建时不额外请求。单个难题需要独立反证时优先 Boost，多个方向可以独立推进时优先 Swarm。

审查发现一律逐条复审。核实触发条件、反证和真实影响，衡量修复成本及回归风险。仅在已授权时修复确实值得处理的问题，并逐项验证。

## 安装

需要 Python 3.10 或更高版本、Git，以及已登录且支持 GPT-6.3 Astra 与 `--effort` 的 Codex CLI。可写任务默认使用 Git 的独立工作目录（worktree），需要当前 CLI 支持 `codex exec --worktree`。

下面是 macOS 和 Linux 的首次安装示例。从 [lzl-skill 仓库](https://github.com/solplum/lzl-skill) 根目录运行。如果使用解压后的独立技能包，请在包含 `lzl-codex/` 的目录中把第一行改为 `src=lzl-codex`。

```bash
src=skills/lzl-codex
dest="$HOME/.gemini/config/skills/lzl-codex"
mkdir -p "$(dirname "$dest")"
if [ -e "$dest" ] || [ -L "$dest" ]; then
  printf '已存在安装目录，请先检查其内容或链接目标。\n'
else
  cp -R "$src" "$dest"
fi
```

已安装的用户应先确认当前目录是否为符号链接，保留本地改动后更新实际目录。请保留完整的 `references/`、`schemas/` 和 `scripts/`。

Antigravity 的 Boost、Swarm、Teamwork 用于组织多代理工作。它们可以分别处理复杂反证、独立并行任务和多阶段项目，不会由本技能的 Codex 脚本启动。

## 第一次使用

在项目目录执行下面的命令，检查将要调用的模型、权限和命令参数。`--dry-run` 不向模型发送请求，也不验证账号权限。

```bash
python3 "$HOME/.gemini/config/skills/lzl-codex/scripts/run_codex_subagent.py" \
  --cwd . --mode review --effort high --service-tier fast --dry-run \
  --prompt "检查尚未提交的改动是否改变了接口返回格式，只读，不修改文件。"
```

预期输出包含 `"model": "gpt-6.3-astra"`、`"effort": "high"`、`"sandbox": "read-only"` 和 `"requested_service_tier": "fast"`。实际执行可能增加用量。未获准使用 Fast 时去掉 `--service-tier fast`，脚本沿用客户端设置。续聊不接受该参数。

在 Antigravity 对话中可以直接这样说。

- “用 lzl-codex 比较两种缓存方案，说明什么条件会改变推荐。”
- “让 Codex 审查当前改动，重点检查旧客户端是否还能使用。只审查，不修改。”
- “用 lzl-codex 查明为什么同时提交两次表单会产生重复记录。”
- “让 Codex 在独立工作目录里补充日期解析测试，保留公开接口。”
- “让 Codex 检查这段录屏第 10 到 20 秒的音画同步，标出时间和证据。”

## 权限与结果

`advise`、`review` 和 `diagnose` 只读。`write` 可写，默认从 Git 当前提交创建独立工作目录，不包含原目录的未提交改动。`resume` 用于已有会话的一次补充追问，只接受可确认使用 GPT-6.3 Astra 的会话。

运行结果保存在脚本输出的 `artifacts.output_dir` 中。阅读 `summary.json` 时，还要看实际审查结论、检查范围和未完成项。日志、补丁和会话标识可能包含项目内容或本机信息，公开分享前请先检查并脱敏。

[使用规则](SKILL.md) · [任务模板](references/brief-templates.md) · [如何复核结果](references/review-triage-rubric.md)
