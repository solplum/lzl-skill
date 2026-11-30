# lzl-canvas

> **Breathtaking Woven Impasto × Grounded Reality — Never Pastiche.**
> 跨宿主表现主义艺术作图 Skill，支持 **Antigravity**、**Codex**、**Claude Code** 等 Agent 环境自动路由调用对应生图能力。

## Showcase / 实测样图

所有样图均由 `lzl-canvas` 美学引擎直接驱动生成（零 `"Van Gogh"` / `"Starry Night"` 提示词、零蓝黄漩涡抄袭）：

| 烈焰落日峡湾与小渔村（崇高现实 × 全画布织光厚涂） | 深夜峡谷公路孤灯（夜景反套路压力测试） |
| :---: | :---: |
| ![Blazing Twilight Fjord](./assets/examples/fjord-twilight-impasto.jpg) | ![Luminous Mountain Pass Night](./assets/examples/canyon-nocturne-impasto.jpg) |

---

## Philosophy / 设计理念

**「类似梵高《星空》的那种艺术感」，而不是「像《星空》」。**

AI 生图一旦写入 `Van Gogh` / `Starry Night`，往往会沦为千篇一律的蓝黄漩涡滤镜；但如果过度追求克制写实，画面又会变得平滑、灰暗、平淡。`lzl-canvas` 提炼了《星空》真正令人屏息的灵魂技法，并将其迁移到**任意题材与任意色系**：

1. **全画布织光厚涂（Woven Impasto Everywhere）**：不止前景物体，连天空、云层、薄雾、水面与光晕都由成百上千道清晰、密集、有方向韵律的厚涂笔触与纯色并置交织而成，拒绝平滑数码晕染。
2. **惊艳但基于现实（Sublime Radiance Grounded in Reality）**：保留真实的三维空间纵深、自然光影衰减与山体/建筑体量，绝不扁平化、不画成装饰彩带或卡通星芒。
3. **严格反贴图护栏（Strict Anti-Pastiche）**：在最终生图 Prompt 中禁用画家名、名画名与蓝黄漩涡关键词，配色完全随题材与情绪生长。
4. **四种同源物理媒介**：按题材自动匹配（或由用户指定）**织光厚涂油画**、**雕塑刮刀油画**、**高饱和表现主义厚水粉/蛋彩**、**肌理油画棒与粉彩**。

---

## Cross-Harness Routing / 跨宿主生图适配

| 宿主环境 | 自动调用后端 | 说明 |
|---|---|---|
| **Antigravity** | 内置 `image-generator` | 自动调用原生生图子代理（支持按需切 `gemini-api` CLI） |
| **Codex** | 内置 `image_gen` | 直接遵循当前工具 Schema 生图或参考图重绘 |
| **Claude Code / 其他宿主** | Native Tool / Image MCP / 已鉴权 CLI | 无可用生图后端时 **Fail-Fast 显性提示**并输出完整艺术导演 Prompt，绝不静默降级为 SVG 假图 |

---

## Installation / 安装

从 `solplum/lzl-skill` 仓库引入完整的 `skills/lzl-canvas/` 目录（含 `references/`，不要只复制 `SKILL.md`）：

```bash
git clone https://github.com/solplum/lzl-skill.git /tmp/lzl-skill
mkdir -p ~/.agents/skills
cp -R /tmp/lzl-skill/skills/lzl-canvas ~/.agents/skills/lzl-canvas

# Antigravity
mkdir -p ~/.gemini/config/skills && ln -sfn ~/.agents/skills/lzl-canvas ~/.gemini/config/skills/lzl-canvas

# Codex
mkdir -p ~/.codex/skills && ln -sfn ~/.agents/skills/lzl-canvas ~/.codex/skills/lzl-canvas

# Claude Code
mkdir -p ~/.claude/skills && ln -sfn ~/.agents/skills/lzl-canvas ~/.claude/skills/lzl-canvas
```

---

## Usage / 使用方式

默认采用**直出模式**（直接转译为艺术导演 Prompt 并调用当前宿主生图）；需要提前讨论构图与色调时可显式说「先给方案」：

- *"用 lzl-canvas 画落日余晖下的北欧峡湾和小渔村，要惊艳但基于现实"*
- *"帮我画深夜空旷山谷公路和远处一盏孤灯，浓烈流动的织光厚涂油画感"*
- *"用表现主义厚水粉画一个午后耀眼阳光洒满的玻璃花房书桌，桌边趴着一只橘猫"*
- *"把这张照片重绘成刮刀油画艺术感，先给我一版构图和色彩方案再出图"*

---

## Directory Structure / 目录结构

```text
skills/lzl-canvas/
├── SKILL.md                        # 核心流程、织光美学铁律、5 轴转译与成图自检
├── README.md                       # 项目说明与样图画廊
├── assets/
│   └── examples/                   # 实测样图展示
└── references/
    ├── aesthetic-engine.md         # 4 种媒介配方、高反差配色表、笔触编排与反套路表
    ├── harness-routing.md          # Antigravity / Codex / Claude Code 跨宿主路由与重绘规范
    └── prompt-examples.md          # 5 组端到端高张力校准示例
```
