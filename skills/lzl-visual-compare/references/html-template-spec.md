# HTML 对比报告 Schema 与模板规范

使用 [../scripts/build_compare_html.py](../scripts/build_compare_html.py) 生成离线单文件 HTML，保证深绿双列排版、`<dialog>` 点击放大与 Base64 内联结构在每次任务中一致。

## 1. `manifest.json` 字段定义

| 字段路径 | 必填 | 类型 | 说明（支持行内 `` `code` `` 语法） |
| :--- | :--- | :--- | :--- |
| `title` | 是 | string | 页头主标题，如 `集群大盘 · 线上与本地实拍对比` |
| `pageTitle` | 否 | string | HTML `<title>`，默认复用 `title` |
| `capturedAt` | 否 | string | 拍摄时间窗说明，如 `2026-11-23 10:00–10:12（北京时间）` |
| `summary` | 否 | string | 页头导语；省略时按组数、张数与 `capturedAt` 自动生成 |
| `beforeSource` | 是 | object | `{ "label": "线上正式版", "lines": ["domain", "基线 ..."] }` |
| `afterSource` | 是 | object | `{ "label": "本地改后", "lines": ["Web · ...", "Server · ..."] }` |
| `scopeNote` | 否 | string | 真实数据源连接范围、登录方式与样本说明 |
| `highlights` | 否 | string[] | 可选关键改动要点列表（渲染在页头摘要卡内） |
| `sections` | 是 | object[] | 至少 1 组对比区块 |
| `sections[i].id` | 是 | string | 唯一锚点 ID，匹配 `^[A-Za-z0-9][A-Za-z0-9_-]*$` |
| `sections[i].navLabel` | 否 | string | 顶部锚点导航文案，默认复用 `sections[i].title` |
| `sections[i].title` | 是 | string | 该对比区块的 `<h2>` 标题 |
| `sections[i].description` | 否 | string | 该组对比的行为说明与差异要点 |
| `sections[i].before` | 是 | object | `{ "image": "...", "caption": "...", "subcaption": "...", "alt": "..." }` |
| `sections[i].after` | 是 | object | 同上（`caption` 默认复用 `afterSource.label`） |
| `sections[i].footnote` | 否 | string | 该组底部补充说明（如受控样例、边界备注） |

说明：
- 图片路径支持绝对路径或相对 `manifest.json` 所在目录的相对路径；目前支持 PNG、JPEG、WebP。
- 文本字段统一由脚本先做 `html.escape` 再将 `` `...` `` 渲染为 `<code>...</code>`，请勿手写未转义 HTML 标签。

## 2. 最小 `manifest.json` 示例

```json
{
  "title": "功能上线前 · 线上与本地实拍对比",
  "capturedAt": "2026-11-23 10:05–10:15（北京时间）",
  "beforeSource": {
    "label": "线上正式版",
    "lines": ["https://example.internal", "线上版本 `release_v2026.11.20`"]
  },
  "afterSource": {
    "label": "本地改后",
    "lines": ["http://localhost:3000", "Web `402c9a1` · Server `a441c30`"]
  },
  "scopeNote": "经 SSO 登录后由本机后端只读连接真实数据源，测试样本：`ta-demoyzjq-510`。",
  "highlights": [
    "License 模块完整展示 `DATE` / `INPUT` / `LIST` 配置与补充详情字段",
    "版本差异查阅比较方式新增 `等于`（`equal`）"
  ],
  "sections": [
    {
      "id": "license",
      "navLabel": "License 授权配置",
      "title": "License 字段完整解析展示",
      "description": "同一测试集群下，左侧线上缺失部分配置分组与详情字段，右侧本地完整呈现。",
      "before": { "image": "shots/01-before-license.png", "subcaption": "当前线上部署" },
      "after": { "image": "shots/01-after-license.png", "subcaption": "本地 real-db (`a441c30`)" }
    }
  ]
}
```

## 3. 校验与构建命令

```bash
python3 ~/.agents/skills/lzl-visual-compare/scripts/build_compare_html.py \
  --manifest /path/to/manifest.json \
  --validate-only

python3 ~/.agents/skills/lzl-visual-compare/scripts/build_compare_html.py \
  --manifest /path/to/manifest.json \
  --out /path/to/改前改后对比.html
```

## 4. 文案克制与受众口吻规范

1. **篇幅与分组预算**：
   - `sections` 控制在 **`3–5` 组**互不重叠的核心对照，禁止用「总览图 + 局部放大图」重复车轮战；
   - `summary` 控制在 `1–2` 句大白话，点出改前痛点、改后变化与是否实测通过；
   - `highlights` 控制在 `3–4` 条核心结论，每条不超过 `1–2` 行；
   - `sections[i].description` 控制在 `1–2` 句，讲清「改前问题 -> 改后效果」，与图内已显示的数值/代码互补，不复读图面文字。
2. **三类目标受众口吻对照**：

| 受众类型 | 叙事视角与重点 | `scopeNote` 与边界要求 |
| :--- | :--- | :--- |
| **协作者 / 原作者评审合入** | 直接面向合作者客观说明改动，不在正文中以第三人称评价原作者；写清「改前行为」「改后行为」与「未改动部分」 | 必须交代受控样本范围，以及合入上游时建议核对或清理的配置/边界项 |
| **上级 / 团队汇报** | 结论先行，突出影响面、问题收敛与上线可信度，用白话替代底层术语堆砌 | 说明验证覆盖面、采样样本与仍存在的客观条件限制 |
| **内部自查留档** | 完整记录版本差异、环境前提、实测样本与边界异常，便于后续回溯 | 标注测试集群、本地构建参数与已知待办 |

3. **中性工程措辞对照（尤其适用于协作者评审合入）**：

| 应避免的指责性 / 情绪化措辞 | 推荐的中性客观工程表述 |
| :--- | :--- |
| 偷偷写盘、私自落地、污染环境 | 自动补写、默认写入用户配置目录、按需初始化 |
| 强行塞入、硬编码死、夹带私货 | 历史内置凭据/预设配置、默认合并附加条目 |
| 篡改原文件、破坏原有逻辑 | 覆盖写回配置、调整默认行为、新增校验兜底 |

## 5. 模式 B 纯净证据图渲染规范

> 仅用于确实无独立前端的 Skill/CLI/脚本/落盘场景；有前端页面时一律优先实拍真实页面，不默认放源码对比。

1. **紧凑视口与版式**：默认使用 `960×440` CSS 视口配合 `--force-device-scale-factor=2`（产出 `1920×880` Retina 高清图），单图只包含三层：
   - **顶部状态条（约 `36px`）**：改前/改后标识 + 本图验证点短标题；
   - **核心证据主体**：默认放**脱敏实测对照表、落盘文件差异或真实运行输出**；仅在用户明确要求「源码改动对比」时才放带准确行号的源码/配置代码段；
   - **底部一句话结论**：点明本图证明的结果或边界。
2. **严禁塞入图内的杂音清单**：
   - 禁止在证据图内再嵌套页头大 Banner、KPI 总结大卡片或深灰诊断页脚（这些由外层 `build_compare_html.py` 统一承载）；
   - 禁止出现本地临时目录路径（`/tmp/...`、`/var/folders/...`、`~/Library/Caches/...`）或 Python 字节码缓存文件（`*.pyc`、`__pycache__`）；
   - 禁止直接截图未清洗的 `stdout={...}`、`stderr=...` 或调试包装文本。
3. **源码切片准确红线（仅用户明确要求源码对比时适用）**：默认不放源码片段；当按用户明确要求截取源码对照时，必须先实际读取并核对目标文件的准确起止行号与函数体，确保左图与右图一一对应同一函数或配置段落，严禁凭记忆估算行号。

## 6. 视觉复核与隐私自检清单

交付 HTML 前必须逐项确认：
- [ ] **模式 A 完备性**：每对截图左右均已完成数据加载，无骨架屏、空白区域或 401/403/500 错误遮罩，两边入口/条件/样本一致；
- [ ] **模式 B 纯净与准确**：默认体现真实运行结果或落盘产物差异，未在用户未要求时擅自用源码截图替代效果对比；仅按要求附源码时核对行号与原文件逐行一致；文字无截断、无滚动条遮挡，图内无多余 Banner/KPI 卡/临时路径/`.pyc` 缓存/原始 `stdout={...}` 壳；
- [ ] **文案与受众匹配**：`3–5` 组不重复，白话短句与图面互补；发给协作者/原作者时保持中性客观工程口吻、明示未改动边界与合入提醒；
- [ ] **隐私与工作区红线**：截图中未泄露真实凭据、Token 前缀/明文、Session Cookie、`application.yml` 原文、个人宿主路径或未授权客户数据；
- [ ] **产物归位**：HTML 输出位于产物目录或用户指定位置，未在 Git 跟踪源码目录留下未跟踪图片或临时文件；模式 B 无残留浏览器进程。
