# gflow-cli 辅助通道速查手册（MCP 优先 / CLI 兜底）

> 本手册仅用于辅助场景：**0 浏览器秒查余额/模型退役状态、静默无头大批量生图、`movie.toml` 多镜头批产**，或用户明确要求使用 CLI/MCP 时。日常创作与追新模型（NB3 深度交互、Flow Agent、Lyria 4）一律走主通道 `ego-browser`。

---

## 1. 铁律：MCP 工具优先，仅 4 种情况用 CLI

在已挂载 `gflow-cli` MCP 的宿主中，**优先调 MCP 工具**（共享本地 `gflow.db` 且返回强结构 RFC 9457 错误信封）。仅以下场景在终端调用 `gflow ... --json`：
1. **交互式登录 / 过人机验证**：`gflow auth login --profile default --browser chrome`
2. **本地 JSON 批量跑图 / 同步项目名 / 改配置**：`gflow run`、`gflow data sync --names`、`gflow config`
3. **仅上传图片获取 UUID**：`gflow image upload`
4. **纯终端或未挂载 MCP 的宿主**（可先通过 `gflow update --check` 检查版本，当前已装 `0.118.0`，PyPI `0.119.0`）

> **Profile 安全隔离**：`gflow-cli` 使用独立 Profile `%LOCALAPPDATA%\ffroliva\gflow-cli\profile_default`。**严禁清理该目录，严禁与 `chrome-auto` Profile 混用。**

---

## 2. 常用 MCP 工具速查

| 分组 | 核心 MCP 工具 | 说明 |
|---|---|---|
| **只读体检（0 浏览器 / 0 积分）** | `gflow_auth_status`、`gflow_get_credits`、`gflow_list_models`、`gflow_image_usage`、`gflow_list_projects`、`gflow_doctor_composer` | 查登录、Veo 余额、模型实时 `retires_on`、NB 日配额计数；Resources 可读 `capabilities://self` 与 `gflow://docs/{topic}` |
| **图片 / 拆层 / SVG（0 Veo 积分）** | `gflow_generate_image`、`gflow_upscale_image`、`gflow_decompose_image_layers`、`gflow_generate_svg_layers` | `provider="flow"` 走本地 Ultra；`provider="gemini"` 走付费 API Key（禁用 `@Name`/`thinking_level`/项目参数） |
| **视频（扣 Veo 积分，必传 `max_credits`）** | `gflow_generate_video`、`gflow_edit_video`、`gflow_extend_video`、`gflow_upscale_video` | **720p/1080p/270p GIF 免费**，仅 `4k` 扣约 50 积分（Ultra） |
| **角色与长片** | `gflow_character_create` / `list` / `show`、`gflow_movie_run` | `movie.toml` 编排多镜头长片 |
| **恢复与本地工具** | `gflow_download_media`、`gflow_video_assemble`、`gflow_video_transcribe`、`gflow_video_captions`、`gflow_voice_tts` | `gflow_download_media` **仅支持恢复视频**，不支持恢复图片 |

---

## 3. 高频踩坑与硬性参数约束

1. **必传 `max_credits` 预算闸门**：所有付费视频 MCP 调用均传入 `max_credits`（CLI 传 `--max-credits N`）。提交前会读取 Flow 报价，读不到或超限直接 `exit 45` 中止且 **0 扣费**。
2. **模式与参数互斥**：
   - `initial_frame`/`end_frame`（`i2v`）与 `reference_images`/`reference_entities`（`r2v`）**绝对互斥**，混传直接报错；
   - **拿已有视频 + 参考图改片**必须调 `gflow_edit_video`（不能把视频塞进 `gflow_generate_video(mode="r2v")`）；
   - 视频仅支持 `9:16` 与 `16:9`（无 `1:1`）。
3. **角色一致性参数配对**：
   - 角色必须**至少有 1 张参考图**才能用 `@Name`；
   - `flow.google.com` 上视频用角色**只能走 `r2v`**（`t2v`/`i2v` 会被拒）；
   - 传 `reference_entities`（ID 列表）时，必须按顺序 1 对 1 配对 `reference_entity_names`（或在 prompt 里写匹配 `@Name`）。
4. **同项目复用与 UUID 限制（`exit 36`）**：
   - 同批次始终复用同一个 `project` ID（别每条新建项目，既防风控也保资产可复用）；
   - 跨项目引用或本地改用直接传**本地文件绝对路径**，避免踩跨项目 UUID 与无 caption 的 `exit 36` 限制。
5. **长视频防超时**：`wait=true` 会阻塞至生成完成（易超 MCP 客户端超时）；长视频/批量传 `wait=false` 拿 `task_id` 后轮询 `tasks/get`。`tasks/cancel` 仅在提交到 Flow 前能撤回不扣费，已提交到 Flow 的无法服务端取消。
6. **路径安全（`exit 13`）**：MCP 的 `out_file` / `out_dir` 必须落在 `GFLOW_CLI_OUTPUT_DIR` 内，优先传**相对文件名**。
7. **手机竖拍 JPEG 的 EXIF 暗坑**：带 90° EXIF 旋转标记的 JPEG 做 `i2v` 首帧会强制退回有头 UI 驱动，批产前先将像素物理转正。
8. **错误自检遵循 `error.docs`**：遇到报错时，按返回的 `docs` 字段读取对应文档（如 `gflow://docs/<topic>`），不要盲猜参数。

---

## 4. `charged` + `next_action` 防重扣费决策表

| `next_action` | `retryable` | AI 必须执行的操作 |
|---|---|---|
| `retry` | `true` | `charged: "no"` 或提交前失败，可安全重跑 |
| `retry_after` | `true` | 至少等待 `retry_after` 秒后再重试 |
| `reconcile` | `false` | **严禁重发！** 先查 `gflow_list_projects` / `gflow data list` / Flow 网页，若已生成用 `gflow_download_media` 拉回 |
| `reauth` | `false` | 停下请用户在终端运行 `gflow auth login --profile default --browser chrome` |
| `fix_input` | `false` | 修正参数、模式互斥、输出路径或上调 `max_credits` |
| `consent` | `false` | 停下请账号主人在 Flow 网页确认一次性上传条款（`exit 46`），绝不代点 |
| `wait` | `false` | 等待外部条件（配额重置、Profile 锁释放、WAF 冷却） |
| `none` | `false` | 当前能力/账号等级/主机形态不可用（如 `exit 36`），切换 `ego-browser` 或调整方案 |

**高频 Exit Code 速查**：
* `10`：WAF / `PUBLIC_ERROR_UNUSUAL_ACTIVITY`（未扣费，拉大 `--jitter 10-30` 并冷却等待，勿连刷）
* `13`：输出路径越界 `GFLOW_CLI_OUTPUT_DIR`
* `22`：账号等级或当前片段不支持该放大/续写档位（如 Pro 账号调 4K）
* `32` / `36`：引用缺失 / `flow.google.com` 驱动边界不支持（切回 `ego-browser` 或补传本地文件与 `project`）
* `45`：报价读取失败或超出 `max_credits`（未扣费）
* `46`：需账号主人在网页点选一次上传条款
* `47`：命中模型日配额池上限（Nano Banana 2.1 与 2 Lite 共池；NB3 1K 与 2K 分池），等待重置或切另一可用模型
* `80`：批量多图/多镜头部分成功（`missing_media_ids`）；视频可用 `gflow_download_media` 补下，**图片缺页只能去 Flow 网页手动下载**
