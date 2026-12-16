# Google Flow 最新模型能力矩阵与高价值配方（2026-12）

> 提示：Flow 网页端迭代极快，使用前始终以 `page.snapshot()` 实测下拉菜单为准，本表作为基线选型与配方指南。

---

## 1. 图片模型矩阵（0 视频积分，走模型独立日配额池）

| 模型名称 | gflow 别名 / ID | 参考图上限 | 核心特性与适用场景 | 状态 |
|---|---|---|---|---|
| **Nano Banana 3** | `nano3` / `nano-3`<br>(`BELUGA_THINKING_MED`) | **14** | **当前旗舰**：支持 Thinking 推理档位（`low`/`medium`/`high`）；原生透明通道（RGBA）；支持精确 HEX 配色与字体控制；解锁 **拆层（Image Layers）** 与 **分层可编辑 SVG（SVG Layers）**；1K/2K 独立配额池，支持最高 **8K** 放大（网页端）。 | ✅ 现役首选 |
| **Nano Banana 2.1** | `nano2` / `nano2.1`<br>(`NARWHAL`) | **10** | **日常主力**：速度与一致性均衡；在 `gflow-cli` 中直连（无头不弹窗）覆盖最全（5 大经典画幅 + 批量出图）。当 NB3 日配额用尽时最佳替代。 | ✅ 现役主力 |
| **Nano Banana 2 Lite** | `nano2-lite`<br>(`HARBOR_SEAL`) | **3** | 极速轻量版，适合低成本试构图。注意：**与 Nano Banana 2.1 共用同一日配额池**。 | ✅ 现役备选 |
| **Nano Banana Pro** | `nano-pro` (`GEM_PIX_2`) | 10 | **2026-12-22 退役**，部分账号已隐藏 | ⚠️ 禁止新用 |
| **Imagen 4** | `imagen4` (`IMAGEN_3_5`) | 3 | 已从 `flow.google.com` 菜单移除 | ❌ 已禁用 |

**支持画幅（14 种）**：
* **5 种经典画幅**（支持 `gflow-cli` Direct HTTP + 网页全支持）：`1:1`、`9:16`、`16:9`、`4:3`、`3:4`
* **9 种扩展画幅**（网页端 / Ego 优先）：`8:1`、`4:1`、`21:9`、`3:2`、`5:4`、`1:8`、`1:4`、`2:3`、`4:5`

---

## 2. 视频模型矩阵（消耗 Veo 视频积分，Ultra 月度 25,000）

| 模型名称 | gflow 别名 / ID | 参考上限 | 时长与分辨率 | 核心特性与适用场景 | 状态 |
|---|---|---|---|---|---|
| **Omni 1.2 Flash** | `omni-1.2-flash` / `omni-1.2`<br>(`omni_1_2_flash`) | **7**（图+角色） | **3–15s** 逐秒可选<br>*(带尾帧上限 10s)*<br>支持 **360p / 720p** | **全能主力**：原生同步音频（对白口型/音效/环境音）；极强角色与服装一致性；**唯一支持视频重绘/编辑（Video Edit）**；支持首尾帧与续写。 | ✅ 现役首选 |
| **Veo 3.1 Lite** | `veo-lite`<br>(`veo_3_1_lite`) | **3** | **4 / 6 / 8s**<br>高清直出 | **稳健性价比**：`i2v`（首帧/首尾帧生视频）默认主力，无 360p 草稿档，不支持 Video Edit，适合固定镜头稳健批产。 | ✅ 现役主力 |
| **Veo 3.1 Lite LP** | `veo-lite-lp` | 3 | 4 / 6 / 8s | 低优先级队列版，适合不赶时间的批量任务。 | ✅ 现役备选 |
| **Omni Flash / Veo 3.1 Fast / Quality** | `omni-flash` / `veo-fast` / `veo-quality` | - | - | **已于 2026-12-07 退役** | ❌ 严禁选用 |

> **视频画幅硬限制**：Classic 视频仅支持 **`16:9`（横屏）** 与 **`9:16`（竖屏）**（Flow Agent 导出可额外支持 `1:1`）。

---

## 3. 智能体与音乐模型矩阵（2026-12-15 上新 · Ego 独占）

### A. 新版 Google Flow Agent（`flow.google.com`，Ultra 桌面抢先）
* **能力定位**：单条对话完成 **15–60 秒** 多镜头成片（剧本 → 分镜 → 生成 → 旁白 → 卡点剪辑 → Lyria 配乐 → 导出 16:9 / 9:16 / 1:1）。
* **核心模式**：**Standard** 与 **Deep Thinking**（多步叙事推理）。
* **独有强项**：Web + Google Maps 真实世界信息对齐；品牌 Logo 上传动效不变形；动态排版文字/图表解说；**手术级局部返工**（单独替换某镜、改某张标题卡或微调旁白时机）。

### B. Lyria 4（`flowmusic.google` · Google Flow Music）
* **规格**：**48kHz 立体声**，单曲 **45 秒 ~ 5 分钟**（内嵌 SynthID 水印）。
* **核心能力**：
  1. **Pre-Generation Song Plan**：先出带时间戳的段落/BPM/配器蓝图再出声；
  2. **Targeted Inpainting**：只重绘指定时间段或段落；
  3. **Stem Editing**：对话式分离/替换 Vocals、Drums、Bass 或其他乐器轨；
  4. **Audio / Humming Reference**：传 5–20s 哼唱或乐器循环生成完整编曲；
  5. **Melody-preserving Lyric Translation**：跨英/西/法/意/葡/日等语言改词并锁住原旋律。

---

## 4. 成本账本（什么花积分，什么 0 积分）

| 0 视频积分（白嫖 / 走各自日配额） | 消耗 Veo 视频积分 |
|---|---|
| 全部文生图 / 图生图 / 局部改图（NB3 / NB2.1 / NB2 Lite） | Classic 视频生成（`t2v` / `i2v` / `r2v`） |
| Nano Banana 3 **拆层（Image Layers）** 与 **分层 SVG** | 视频局部编辑（`Video Edit`）与镜头续写（`Extend`） |
| 图片 **2K 放大**（4K 图片放大限 Ultra，需核对界面提示） | 视频 **4K 放大**（实测约 50 积分/条，仅 Ultra 可用） |
| 视频 **720p / 1080p / 270p GIF** 导出与放大（**1080p 实测 0 积分**） | **Flow Agent 执行镜头渲染与视频合成** |
| Flow Agent 文字规划分镜、角色建档（上传图）、本地剪辑拼接 | *(注：`gflow_generate_audio` 走 ElevenLabs API 另计，与 Flow 无关)* |

---

## 5. 五大高价值实战配方

1. **视频极速省积分配方（Omni 1.2 360p 抽卡 + 1080p 零积分放大）**
   - 第 1 步：用 `Omni 1.2 Flash` + `360p` 生成候选镜头（实测约 **1 积分/秒**，4s 仅约 4 积分）。
   - 第 2 步：选出构图与动作满意的成片，在 Download 菜单直接选 **1080p Upscale（0 积分免费）** 导出高清成片；仅电影级终稿才开 Ultra `4K`。
2. **高精度海报 / UI / 视差素材配方（NB3 Thinking + 拆层/SVG）**
   - 第 1 步：用 **Nano Banana 3** + `Thinking = High`（附精确 HEX 色号与字体风格描述）出定稿母图。
   - 第 2 步：需要前后景做 2.5D 视差动效 → 调 **Image Layers** 拆出自动补全背景 Layer 0 + 透明 RGBA 前景；需要文字/图形可编辑 → 调 **SVG Layers** 导出带 `<g>` 与 `<text>` 的分层矢量。
3. **角色跨镜头一致性配方（Character `@Name` 闭环）**
   - 先在项目内创建 Character 并确保**至少绑定 1 张参考图**（空壳角色无法被 `@` 解析）。
   - 出分镜图用 `@角色名`；图动起来用 **首尾帧 `i2v`**（最稳）；多角色同框交互/说话用 **Omni 1.2 Flash `r2v`** + `@角色名`。
4. **60 秒宣传片/解说片配方（Flow Agent Deep Thinking）**
   - 上传 Logo 与产品图 → 开启 Deep Thinking → 强制“先出分镜清单与预估镜头数，不直接渲染” → 确认后渲染 → 用单镜局部替换打磨瑕疵。
5. **定制主题曲 / BGM 配方（Lyria 4）**
   - 进 `flowmusic.google` → 传 10s 哼唱或写风格+BPM+段落结构 → 审批/修改 Song Plan → 出曲 → 用 Stem Editing 调乐器比例或用 Targeted Inpainting 重做副歌。
