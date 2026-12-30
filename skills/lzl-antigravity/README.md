# lzl-antigravity

在 Codex 中按需调用 Antigravity CLI（`agy`），让 Gemini 独立检查代码和截图、比较方案、排查故障，或在独立 Git 工作目录中完成指定修改。Codex 保留用户需求和最终验收职责。脚本不会自动合并、提交或推送代码。

## 什么时候用

| 任务 | 推荐模型 | 例子 |
| --- | --- | --- |
| 日常开发与视觉检查 | Neon | 对照两张截图找出窄屏下被截断的文字 |
| 设计取舍与故障分析 | Carbon | 根据请求时间线解释为什么旧结果覆盖了新结果 |
| 范围明确的执行 | Helium | 为一个解析函数补充边界测试 |

[分工与档位](references/model-routing.md) · [任务示例](references/tasks.md) · [技能说明](SKILL.md)

## 安装

需要 Python 3.10 以上、Git，以及已登录的 Antigravity CLI。已在 macOS 和 `agy 1.6.5` 上测试。执行 `agy models` 检查账号可用型号。脚本依赖 [CLI 的非交互模式](https://antigravity.google/docs/cli/headless/)、结构化输出、会话级权限和 `--no-server`，本机参数以 `agy --help` 为准。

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

## 先预览，再执行

在项目根目录运行。下面的预览不会启动模型，也不会写入项目。

```bash
runner="$HOME/.agents/skills/lzl-antigravity/scripts/run_antigravity_subagent.py"
python3 "$runner" --mode advise --cwd . --dry-run \
  --prompt "比较两种兼容旧客户端的接口迁移方案。"
```

预期 `model` 为 `gemini-4-carbon-high`。实际调用时去掉 `--dry-run`。以下命令相互独立，按需要选用并替换示例路径。也可以用 `--prompt-file` 读取说明，或用 `--prompt -` 从标准输入读取。

```bash
python3 "$runner" --mode review --cwd . --file src/search.py --file tests/test_search.py \
  --prompt "检查空结果和重复请求的处理是否符合测试约定。"

python3 "$runner" --mode diagnose --cwd . --file logs/example.txt --file src/search.py \
  --prompt "根据脱敏的时序日志区分缓存与响应乱序，给出验证办法。"

python3 "$runner" --mode write --model helium --cwd . --allow tests/test_search.py \
  --prompt "只给搜索组件补充空结果测试，不修改实现。"

python3 "$runner" --mode resume --cwd . --resume-from "$summary_file" \
  --prompt "请核对上次结论依赖的输入条件，并给出已有材料中的证据。"
```

最后一条命令中的 `summary_file` 是首次调用输出的本地报告路径。只续接可信的成功记录，最多追问一次。不会继承临时测试授权。

## 数据、权限和验证

- **只读模式**使用单独的临时目录。用 `--file` 明确选择文件，或用 `--diff` 提供 `--cwd` 内相对 HEAD 的已跟踪变更。`--diff-base main...HEAD` 用于比较分支。差异不包含未跟踪文件。先检查是否含敏感内容。脚本要求禁止文件写入、终端命令和外部工具，结束时比较输入文件的校验值。
- **写入模式**创建基于当前提交的 Git worktree，模型可读取该提交的项目文件。运行前确认可以共享这些内容。未提交改动不随工作目录复制，任务独立时可显式用 `--from-head`。每个允许修改的文件传一次 `--allow`。脚本事后检查 Git 可见的改动，不能阻止编辑动作，也不能检查全部被 Git 忽略的文件。仅在可信项目中运行。
- **工具授权**沿用客户端的[权限规则](https://antigravity.google/docs/permissions/)，启用终端沙箱。需要子会话运行已授权的测试时，`write` 可选 `--permit-check "python3 -B -m unittest -q"`。这是本轮命令前缀授权，可能匹配附加参数。不要对不可信代码使用。脚本要看到指定命令的成功退出记录才会接受该检查。被拒绝时报告错误，不修改全局配置。
- **交付**查看 `ok`、`result`、`directory` 和 `summary_file`。审查返回 `request_changes` 表示发现问题，不能因为 `ok` 为真就通过。写入另有 `changes.patch_file`，包含 Git 可见的新增文件。主会话审阅后先执行 `git apply --check`，取得授权后再合入并复测。
- **本地文件**保存在系统临时目录，含输入副本、事件日志和可能的补丁。它们可能包含敏感信息，不要直接发布。需要保留的结果先另行保存。确认修改已安全保留后再清理临时工作目录。脚本不自动删除或覆盖用户改动。

在技能目录中运行 `python3 -B -m unittest discover -s tests -v` 可执行离线验证，不消耗模型额度。
