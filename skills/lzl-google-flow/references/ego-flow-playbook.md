# Ego-Browser 直操 Google Flow 实战手册

## 1. Windows PowerShell 5.1 执行铁律

1. **禁止内联多行/中文脚本**：Windows PowerShell 5.1 会剥离双引号并损坏非 ASCII 字符。**不要**把多行脚本或含中文的 JS 塞进 `ego-browser nodejs -e '...'`。
2. **禁止用 PowerShell 重定向写脚本**：`Set-Content`、`Out-File`、`>` 在 PS 5.1 下可能写出 UTF-16/ANSI。**必须**用工具（如 `write_file`）写入 UTF-8 `.mjs` 文件。
3. **按轮次新建文件 + 单行导入执行**：
   - 在临时目录建任务子目录（例如 `C:/Users/<user>/ego/flow-<timestamp>/`），每轮写独立完整文件：`round-01.mjs`、`round-02.mjs`……（修改旧文件只会导致重放旧步骤）。
   - 用绝对路径 + 正斜杠 `/` 执行：
     ```powershell
     ego-browser nodejs -e "await import('file:///C:/Users/<user>/ego/flow-demo/round-01.mjs')"
     ```
4. **环境隔离常识**：
   - `.mjs` 跑在 Node.js ESM 中，`window`/`document` 必须放 `page.evaluate()` 里；
   - 不继承 shell 环境变量（`process.env` 为空）且不依赖工作目录，所有输入参数与读写路径直接写死为**绝对路径（正斜杠 `/`）**；
   - **不要把 Ego 当 Playwright 盲猜 API**：只使用 `ego-browser skill` 列出的 API（`taskSpace`、`page.snapshot`、`click`、`fill`、`keyboard.*`、`waitForFileChooser`、`waitForEvent`、`page.fetch`、`handOff`、`finish` 等），**不存在** `locator()`、`getByRole()`、`context()`、`expect()`、`route()`。

---

## 2. TaskSpace 生命周期模板（开局 / 续接 / 交棒 / 默认关闭）

### A. 开局或跨轮续接（`round-01.mjs`）
```js
const SPACE_ID = null; // 首轮填 null；后续轮次填入上一轮打印的 taskSpaceId
const TARGET_URL = "https://flow.google.com/"; // 或 "https://flowmusic.google/"

const entry =
  SPACE_ID === null
    ? undefined
    : (await listTaskSpaces()).find((s) => s.id === SPACE_ID);

const task = !entry
  ? await taskSpace("google-flow-session")
  : entry.ownership === "user"
    ? await claimTaskSpace(SPACE_ID)
    : entry.ownership === "agentDelegatedToUser"
      ? await takeOverTaskSpace(SPACE_ID)
      : await taskSpace(SPACE_ID);

const page =
  (await task.pages())[0] ?? (await task.adopt((await task.tabs())[0].page));

if (SPACE_ID === null) {
  await page.goto(TARGET_URL, { waitUntil: "domcontentloaded", timeout: 30_000 });
  await page.waitForTimeout(2000);
}

console.log({
  taskSpaceId: task.spaceId,
  page: page.label,
  url: await page.url(),
  snapshot: await page.snapshot(),
});
```

### B. 遇登录 / 2FA / reCAPTCHA / 上传版权条款弹窗时交棒
```js
const task = await taskSpace(SPACE_ID);
await task.handOff();
console.log({ handedOff: true, taskSpaceId: task.spaceId });
// 立即结束本轮并请用户在 Ego 浏览器完成操作；用户确认后下一轮用 takeOverTaskSpace(SPACE_ID) 接管
```

### C. 交付验收后默认关闭（独立收尾脚本 `round-final.mjs`）
```js
const task = await taskSpace(SPACE_ID);
// 默认关闭全部本轮页面与空间；仅当用户明确要求留页面继续手调时改为 { keep: ["p1"] }
await task.finish({ keep: [] });
console.log({ finished: true, taskSpaceId: SPACE_ID });
```
> 调用 `finish()` 后不得在同一脚本里继续操作任何 `Page`。

---

## 3. Google Flow 网页控件实战技巧

### 1. 实时探测最新模型与参数
* 切入项目后，先点击模型选择器再调用 `await page.snapshot()`，读取当前菜单中**实际可见**的模型名称、Thinking 开关、画幅选项、时长与分辨率。
* 若出现本手册未列出但更高级的新一代模型，按「最新非退役优先」选用，并在汇报中注明实测看到的菜单名称。

### 2. 提示词与 `@Character` 提及
* Flow 的输入框多为受控富文本区：普通长提示词先点击输入框获取焦点，再用 `await page.keyboard.paste(promptText)` 稳妥写入（避免 `fill()` 丢输入事件）。
* 若要在提示词中关联项目内角色，用 `await page.keyboard.type("@角色名")` 触发下拉候选，再 `snapshot()` 点击对应候选项。
* **注意**：只有 `click()`、`dblclick()`、`hover()`、`dragAndDrop()`、`mouse.click()`、`mouse.move()`、`mouse.wheel()` 接受 `{ label: "3-6 word action" }`；`fill()`、`press()`、`focus()`、`selectOption()`、`waitForSelector()` 等**不可传 `label`**。

### 3. 本地参考图 / 首尾帧 / 音频上传
```js
const chooserPromise = page.waitForFileChooser({ timeout: 10_000 });
await page.click("@上传按钮ref", { label: "open asset file chooser" });
const chooser = await chooserPromise;
const uploadResult = await chooser.setFiles("D:/path/to/assets/ref.png");
if (uploadResult?.dialog) {
  await page.acceptDialog();
}
```
> 若页面弹出首次上传条款/版权确认弹窗，**不要擅自勾选/同意**，先用 `snapshot()` 确认或 `task.handOff()` 交给账号本人确认。

### 4. 提交前核价 + 防重复扣费轮询
* **点击 Generate 前**：`snapshot()` 核对当前所选模型、画幅、数量（Count）以及提交按钮旁显示的积分消耗；视频/4K/批量前向用户确认或核对授权预算。
* **点击 Generate 后**：用 `waitForFunction()` 或分段 `waitForTimeout` + `snapshot()` 观察项目网格中新建卡片的生成进度。
* **绝不盲点第二次**：若脚本超时或页面刷新，重跑观察脚本先看网格是否已有任务在跑或已完成；只有确认网格无新增任务且按钮已复位，才允许再次提交。

### 5. 下载原文件（禁止保存缩略图）
```js
const downloadPromise = page.waitForEvent("download", { timeout: 60_000 });
// 先展开对应作品卡片的 Download 菜单并点击 Original / 2K / 1080p / Audio 下载项
await page.click("@下载原文件菜单项ref", { label: "download original asset" });
const download = await downloadPromise;
await download.saveAs("D:/path/to/output/result.mp4");
console.log({
  suggestedFilename: download.suggestedFilename(),
  savedTo: "D:/path/to/output/result.mp4",
});
```
> 临时下载目录会在该轮 `.mjs` 进程结束时清理，因此 **`download.saveAs()` 必须在触发下载的同一轮脚本内执行完成**。

---

## 4. 新版 Flow Agent（60 秒全能导演）标准操作剧本

* **入口**：`https://flow.google.com/`（Ultra 桌面端抢先版；若项目默认在 Classic 面板，先在顶部/模式切换区切入 **Agent** 模式，并视复杂度开启 **Deep Thinking**）。
* **上传素材**：先将参考图、品牌 Logo（Agent 可保真动效不变形）、参考音频拖入/上传到当前对话上下文。
* **两段式 Prompt 模板（防失控烧积分核心）**：
  * **Stage 1（免费规划闸门）**：
    > 请作为本次短片的导演，先开启 Deep Thinking 规划一份不超过 [目标秒数，如 45s] 的多镜头脚本（包含：镜头编号、画面描述、台词/旁白、BGM 情绪、以及预计需要渲染的镜头数量与素材清单）。**重要：本轮只输出完整文字方案与预估镜头数，先不要开始生成/渲染画面或视频，等我确认后再执行。**
  * **Stage 2（确认后渲染）**：将 Stage 1 的分镜表与预计耗费汇报给用户，获准后再回复 Flow Agent「确认以上方案，请开始生成并按旁白节奏剪辑配乐」。
  * **Stage 3（手术级局部返工）**：发现第 N 镜或某张标题卡有瑕疵时，**禁止说“重做一遍”**，必须精确指定：「仅替换第 N 镜为…… / 仅把第 N 秒标题卡文字改为…… / 仅微调第 N 句旁白时间轴，其余镜头与配乐保持不变」。

---

## 5. Google Flow Music（`flowmusic.google` · Lyria 4）操作剧本

* **核对域名**：只访问 **`https://flowmusic.google/`**（或从 `https://labs.google/fx` 进入）。
* **标准共创 4 步**：
  1. **输入需求/参考**：填入曲风、BPM、情绪、结构、歌词，或通过 `waitForFileChooser` 上传 5–20 秒哼唱/清唱/乐器 Riff 作为音频锚点。
  2. **审阅 Song Plan**：Lyria 4 会先生成带时间戳的曲式蓝图（Intro / Verse / Chorus / Bridge / Outro、BPM、配器）。先核对或通过对话微调该蓝图，满意后再生成音频。
  3. **局部精修（不整首重抽）**：
     - 某段不好听 → 使用 **Targeted Inpainting（段落局部重绘）** 指定时间戳改写该段；
     - 某个乐器或人声违和 → 使用 **Stem Editing（分轨编辑）** 单独抽离或替换 Vocals / Drums / Bass / Instruments；
     - 需要多语种版本 → 下达 **Melody-preserving Lyric Translation** 指令（支持英/西/法/意/葡/日等），锁定原旋律与唱腔翻译重写歌词。
  4. **导出成曲**：生成 48kHz 立体声成品（45 秒 ~ 5 分钟）后，通过 `waitForEvent("download")` + `saveAs()` 保存到本地并确认文件完整。
