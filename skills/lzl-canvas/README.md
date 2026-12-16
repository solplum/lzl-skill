<p align="center">
  <strong>简体中文</strong> · <a href="./README.en.md">English</a>
</p>

<div align="center">

# lzl-canvas · 织光表现主义画室

**让 AI 画出像《星空》一样令人屏息的笔触与光影，却不再千篇一律地变成蓝黄漩涡。**

</div>

---

## 作品画廊

下面六幅作品涵盖四种手工绘画媒介与六种截然不同的光影、季节与情绪，全部直接按照本画室的创作规则生成：

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/examples/fjord-twilight-impasto.jpg" alt="烈焰落日峡湾与小渔村" /><br />
      <strong>织光厚涂油画 · 烈焰落日峡湾</strong><br />
      <sub>玫瑰金云火、松石海面与深蓝山崖交织</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/examples/canyon-nocturne-impasto.jpg" alt="深夜峡谷公路孤灯" /><br />
      <strong>织光厚涂油画 · 深夜峡谷孤灯</strong><br />
      <sub>不靠蓝黄漩涡，依然画出流动发光的夜色</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/examples/canvas-rainy-harbor-knife.jpg" alt="雨夜老港石板巷" /><br />
      <strong>雕塑刮刀油画 · 雨夜老港</strong><br />
      <sub>灯笼倒影在湿石板上碎成浓烈色块</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/examples/canvas-sunlit-conservatory-gouache.jpg" alt="午后阳光玻璃花房" /><br />
      <strong>表现主义厚水粉 · 阳光花房</strong><br />
      <sub>藏红花色的午后光束与打盹的橘猫</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/examples/canvas-coastal-dawn-pastel.jpg" alt="破晓海崖野花坡" /><br />
      <strong>肌理粉彩与油画棒 · 海崖拂晓</strong><br />
      <sub>粗纹纸面上层层叠出的海风、晨光与浪花</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/examples/canvas-candlelit-cellist-impasto.jpg" alt="烛光大提琴手" /><br />
      <strong>织光厚涂油画 · 烛光琴室</strong><br />
      <sub>窗外深蓝暮色与室内暖黄烛火的对撞</sub>
    </td>
  </tr>
</table>

---

## 为什么做这个工具？

平时让 AI 画“像梵高那样有艺术感”，往往只有两种结局：要么直接套上满屏蓝黄漩涡的《星空》滤镜，一眼假；要么稍微克制一点，画面就变回平滑、灰暗、像普通插画一样平淡。

`lzl-canvas` 想保留的，是那种**一笔一画织出来的流动生命力**——但把配色和构图真正还给你的主题本身：

- **天空与光晕也是织出来的**：不止前景物体，连云朵、水波、薄雾和灯光，都由成千上万道有方向韵律的厚重笔触交织而成，告别塑料感的数码涂抹。
- **艳丽却站在真实世界里**：光从哪里来、影子往哪里落、远近景怎么虚实递进，依然符合真实空间的透视和体感。
- **四种画材随场景挑**：支持织光厚涂油画、雕塑刮刀油画、高饱和厚水粉、肌理粉彩，无论是画风景、静物、室内还是给照片重绘都能贴合。

---

## 你只需要怎么说

装好之后，像平常跟助手聊天一样描述你想画的画面即可：

- *“用 `lzl-canvas` 画落日余晖下的北欧峡湾和小渔村，要惊艳但基于现实”*
- *“用刮刀油画画一条下过雨的老港石板巷，地面有温暖的灯笼倒影”*
- *“用厚水粉画一个午后阳光洒满的玻璃花房书桌，桌边趴着一只橘猫”*
- *“把这张照片重绘成浓烈流动的油画感，先跟我聊聊构图和配色方案再出图”*

想提前把关构图和色彩时，在句末加一句 **“先给方案”**，助手就会先给出构图和色调设想，等你点头后再真正出图。

---

<details>
<summary>安装方式与技术说明（点击展开）</summary>

### 适用环境与自动路由

遵循通用 `SKILL.md` 规范，自动适配当前所处的 AI 助手环境：

- **Antigravity**：自动调用内置生图子代理（支持按需切换 `gemini-api` CLI）
- **Codex**：自动调用内置 `image_gen` 工具进行生图或参考图重绘
- **Claude Code / 其他宿主**：优先调用可用生图工具或已配置 CLI；若当前环境不具备生图能力，会直接输出完整艺术导演提示词方便你带走使用，不会悄悄退化成低质示意图

### 安装

将整个仓库目录（包含 `SKILL.md`、`references/` 与 `assets/`）放入你的 Agent 技能目录：

```bash
git clone https://github.com/solplum/lzl-canvas.git ~/.agents/skills/lzl-canvas

# 按你使用的工具建立软链接（任选其一或多个）
mkdir -p ~/.gemini/config/skills && ln -sfn ~/.agents/skills/lzl-canvas ~/.gemini/config/skills/lzl-canvas
mkdir -p ~/.codex/skills && ln -sfn ~/.agents/skills/lzl-canvas ~/.codex/skills/lzl-canvas
mkdir -p ~/.claude/skills && ln -sfn ~/.agents/skills/lzl-canvas ~/.claude/skills/lzl-canvas
```

> 本技能同时在合集仓库 [solplum/lzl-skill](https://github.com/solplum/lzl-skill) 中保留同步副本；独立更新以本仓库为准。

### 目录结构

```text
lzl-canvas/
├── SKILL.md                    # 核心创作流程、五轴转译规则与自检标准
├── README.md / README.en.md    # 中英文展示画廊与说明
├── assets/examples/            # 6 幅实测画廊原图
└── references/
    ├── aesthetic-engine.md     # 四种物理媒介配方、高对比色彩原型与防套路词表
    ├── harness-routing.md      # Antigravity / Codex / Claude Code 跨宿主调用规范
    └── prompt-examples.md      # 五组高张力参考示例
```

### 许可协议

[MIT License](./LICENSE)

</details>
