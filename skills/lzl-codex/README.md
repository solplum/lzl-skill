# lzl-codex

在 Antigravity 里按需调用 Codex CLI，获取独立的技术意见、排查故障，或在单独的 Git 工作目录中完成指定改动。只有明确要求 Codex 参与才会启动它。

例如，用户报告提交订单后偶尔扣了两次库存。Antigravity 保留复现步骤和运行日志，Codex 独立检查重试与数据库事务的先后顺序。最后重放同一请求，同时核对订单数量和库存变化。

## 什么时候用哪个模型

| 任务 | 建议选择 | 具体例子 |
| --- | --- | --- |
| 日常开发与迭代 | Gemini Neon | 修改搜索界面，联调接口，并在浏览器中验证不同状态 |
| 复杂设计与长程推理 | Gemini Carbon | 设计多个服务之间的数据迁移顺序和失败恢复方案 |
| 边界清楚、重复性高的工作 | Gemini Helium | 批量更新调用点、补充单元测试、运行构建 |
| 需要独立判断，或有可单独验收的实现任务 | GPT-6.3 Astra | 构造并发反例、定位跨文件故障、实现并验证一个渲染模块 |

技能沿用当前 Antigravity 会话的模型。Codex 端固定使用 `gpt-6.3-astra`，按任务调整推理强度。详见[模型分工与示例](references/model-routing.md)。

## 安装

需要 Python 3.10 或更高版本、Git，以及已登录且可使用 GPT-6.3 Astra 的 Codex CLI。可写任务默认使用 Git 的独立工作目录（worktree），需要当前 CLI 支持 `codex exec --worktree`。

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

## 第一次使用

在项目目录执行下面的命令，检查将要调用的模型、权限和命令参数。`--dry-run` 不向模型发送请求，也不验证账号权限。

```bash
python3 "$HOME/.gemini/config/skills/lzl-codex/scripts/run_codex_subagent.py" \
  --cwd . --mode review --dry-run \
  --prompt "检查尚未提交的改动是否改变了接口返回格式，只读，不修改文件。"
```

预期输出包含 `"model": "gpt-6.3-astra"`、`"effort": "high"` 和 `"sandbox": "read-only"`。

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
