<div align="center">

# 🌟 lzl-skill

### 精选实用 AI Agent 技能库 · 赋能日常开发、创意生产与工作复盘
**A curated collection of battle-tested skills for AI Agents (Claude Code, Codex, ZCode & more).**

<p align="center">
  <img src="https://img.shields.io/badge/Author-sol-blue?style=flat-square" alt="Author" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="License" />
  <img src="https://img.shields.io/badge/PRs-Welcome-brightgreen?style=flat-square" alt="PRs Welcome" />
</p>

[快速开始](#-快速开始) • [创意与媒体](#-1-创意与多媒体生产) • [工程与效率](#-2-工程质量与工作流) • [端侧与系统](#-3-端侧智能与系统管理) • [认知与文化](#-4-认知哲学与传统文化)

</div>

---

## 📖 项目简介

`lzl-skill` 是一个面向现实场景的高质量 Agent 技能合集。旨在将繁复的手工调试、多步重复劳动与代码审查工作沉淀为确定性、自包含、可移植的工程工具，全面兼容支持 `SKILL.md` 规范的 Agent 环境。

---

## 🧭 技能目录

### 🎨 1. 创意与多媒体生产
* **[lzl-canvas](skills/lzl-canvas/SKILL.md)** — **跨宿主织光表现主义艺术作图 Skill**
  将任意题材或参考图转译为「惊艳但又基于现实」的馆藏级表现主义画作：全画布（含天空、云雾、水面与光晕）采用密集流动的织光厚涂笔触与高反差纯色并置，严格禁用蓝黄漩涡等《星空》贴图套路；支持厚涂油画、刮刀油画、表现主义厚水粉与肌理粉彩，并自动路由调用 Antigravity / Codex / Claude Code 等宿主原生生图能力（详见 [使用说明与样图](skills/lzl-canvas/README.md)）。
* **[lzl-google-flow](skills/lzl-google-flow/SKILL.md)** — **Google Flow 与 Flow Music 全模态创作指南（Ego 直操追新 + gflow-cli 辅助）**
  以 `ego-browser` 直操官网为主通道，第一时间覆盖最新模型与完整网页交互：Nano Banana 3（生图、局部改图、拆层、分层可编辑 SVG）、Omni 1.2 Flash / Veo 3.1 Lite（视频生成与编辑、360p 抽卡 + 1080p 零积分放大）、60 秒新版 Flow Agent（Deep Thinking 两段式审批防烧积分）及 Lyria 4（`flowmusic.google` Song Plan / Stem 分轨 / 段落重绘），辅以 `gflow-cli` 做 0 浏览器查余额与静默批产，交付后默认关闭标签页（详见 [使用说明](skills/lzl-google-flow/README.md)）。
* **[anything2video](https://github.com/solplum/anything2video)** — **把主题、资料或故事变成定制动画与漫剧视频**
  升级为「科普讲解 + 故事/小说漫剧双引擎」：给一个主题、小说梗概、网页、PDF 或代码仓库，可从 8 个视觉世界的 21 种风格（含旗舰「策展展廊」`epoch-gallery` 全屏视觉叙事、Three.js 3D 手工立体书 `popup-book` 与叙事漫剧，支持 `a2v cast` 自动选角）中匹配画风，AI Agent 会查资料写稿并用 Remotion 编写专属镜头代码，导出带旁白、拟音、配乐和字幕的 16:9 或 9:16 30 fps MP4 视频。内置声明式 `StyleContract`（按风格媒介特性声明全屏无底部字幕带 `subtitleMode: 'none'`、无旁白视觉节奏与跨画框门户变装 `PortalWindow`）、9 项成品自动验收门禁、免 API Key 的 Remotion Studio 试看、免费 Edge TTS、静默/按节拍 `beat-segments` 分时代配乐交叉淡化、分镜确认和局部段落重渲。
* **[glassify](https://github.com/solplum/glassify)** — **前端界面毛玻璃化改造 Skill**
  对已有前端项目（原生 CSS / Tailwind / Flutter）执行样式嗅探与安全重构，实现高透、优雅的现代毛玻璃拟态视觉。

---

### 💼 2. 工程质量与工作流
* **[lzl-codex](skills/lzl-codex/SKILL.md)** — **GPT-6.3 Astra 调度与二审裁决手册**
  仅在显式调用时，将本机 `codex-cli` 统一路由至 **`gpt-6.3-astra`**（1.05M 窗口、原生音视频理解、用 `--effort` 档位调节成本与深度，轻量执行走 `low`/`medium`，顾问/质检/审查走 `high`/`xhigh`，且不静默继承 `ultra`）作为主会话（Gemini 4 Neon / Carbon）的跨家族特种子代理：胜任 1-Shot 架构顾问（`advise`）、代码/后端对抗审查与 `anything2video` 成片/游戏录屏原生音视频质检（`review`）、3D 建模/游戏空间与后端隔离编码（`write` 默认 `--worktree`）及疑难根因深挖（`diagnose`）；通过结构化自证 Schema、脚本确定性预审（`pre_audit`）及控辩分离二审证伪门禁去噪筛错，并由主会话亲自落地修复（严格限 1 轮 `resume`，详见 [使用说明](skills/lzl-codex/README.md)）。
* **[lzl-advisor](skills/lzl-advisor/SKILL.md)** — **项目决策与职责边界顾问**
  按公司／个人项目、阶段与实际使用情况，权衡交付要求、后续风险、总成本和责任边界，给出明确的处理建议。仅做评估，不编写实现代码。
* **[lzl-refactor](skills/lzl-refactor/SKILL.md)** — **结构诊断与架构方案**
  面向组织、产品体系、软件项目和局部模块，先确认目标，再研究现状、验证关键判断，交付一套包含架构图的推荐方案；允许保留现有结构，不默认实施或修改真实系统。
* **[lzl-testplan](skills/lzl-testplan/SKILL.md)** — **公司项目改动测试方案设计**
  面向普通开发人员，结合本次改动、真实使用、授权与环境，生成可执行、不过度测试的交付验证方案；支持少量已授权探测，不代替整套测试执行或发布审批。
* **[logic-review](https://github.com/solplum/logic-review)** — **代码与内容逻辑审查 Skill**
  代码 11 维 + 内容 7 维清单化逻辑审查。贯彻双态证据纪律，默认只审不修，有效拦截模型幻觉与架构缺陷。
* **[run-all](https://github.com/solplum/run-all)** — **清单驱动全流程测试框架**
  三门测试：门0 静态审查（logic-review）+ 门1 API 层 + 门2 界面层。分叉路径全组合、异常探针内建，报告与 results.json 证据落盘——只报结论不落盘 = 没完成。
* **[log-skill](https://github.com/solplum/log-skill)** — **周报整理、履历素材挖掘与交接汇报工具组**
  包含 `worklog`（周报叙事）、`alllog`（履历素材挖掘）、`change-report`（Git变更备忘）与 `changelog`（交接审查表）四合一工作流套件。
* **[agent-git-workflow-skills](https://github.com/solplum/agent-git-workflow-skills)** — **严谨型 Git 工作流套件**
  包含本地留痕（`git-record`）、防冲突安全推送（`git-push`）、主干对齐（`git-sync`）、本地合并与语义整合（[lzl-merge](https://github.com/solplum/agent-git-workflow-skills/tree/codex/publish-skills/lzl-merge)）与变更报告（`change-report`），内置凭据防泄漏规则。`lzl-merge` 的完整技能目录统一维护在该套件内，按套件说明独立引入。

---

### 📱 3. 端侧智能与系统管理
* **[lzl-private](skills/lzl-private/README.md)** — **个人重要资料与凭据管家**
  按需登记、查找和更新重要资料，使用系统凭据库保存 API Key、Token；首次引导展示实际绝对路径，仅在检测到有效资料库时提供复用选项，资料与技能代码独立保存。
* **[yunkai](https://github.com/solplum/yunkai)** — **本地端侧手机 AI Agent**
  Android 11+ 与 HarmonyOS NEXT 双端原生实现。具备屏幕理解、写操作确认卡审批、手势执行与全本地长期记忆。
* **[weaver-evolve](https://github.com/solplum/weaver-evolve)** — **Agent 自进化与知识维护 Skill 集群**
  Codex 与 Claude Code 双平台一等支持的四合一技能集群：以 `weaver-自我迭代` 为主协调器，协同调度 `memory-keeper`（即时记忆处理）、`file-tidy`（目录智能归位）与 `debug-architect`（根因复盘与防错规约），驱动 Agent 系统长期自进化。
* **[setup-tool](https://github.com/solplum/setup-tool)** — **Agent 工具安装与验证管家**
  支持 Skill / Plugin / MCP / CLI / Binary / 桌面应用的自动化路由安装、环境核验与 Word 使用说明书生成。
* **[web-search-mcp](https://github.com/solplum/web-search-mcp)** — **多后端联网搜索 MCP**
  支持 DuckDuckGo、Brave、Google 等主流引擎，动态探测可用后端，为 Agent 提供稳定联网检索能力。

---

### 🔮 4. 认知哲学与传统文化
* **[lzl-dream](skills/lzl-dream/SKILL.md)** — **纯传统中国占梦分析 Skill**
  基于《梦林玄解》《断梦秘书》《周公解梦》《古今图书集成·梦部》与先秦两汉医家道藏（共 3,505 条清洗古籍入库），采用“先辨梦源与病梦、再审梦变与四时五行、后查原辞互证”的纯传统占梦流程，支持零依赖确定性检索引擎与简明追问/直解双态切换。
* **[high-confidence-mingli-skill](https://github.com/solplum/high-confidence-mingli-skill)** — **高置信度命理分析伴侣**
  八字 / 紫微斗数 / 七政四余三盘确定性排盘，配合 1,351 条清洗验证三体系古典原典库与零依赖 `mingli_query.py` 按盘检索，提供有据可查的命理推演。
* **[fortune-observatory](https://github.com/solplum/fortune-observatory)** — **高精度排盘观测网站**
  采用标准天文星历算法，集成三体系古典原典按盘检索、纯传统占梦（3,505 条古籍）、奇门遁甲与流式 AI 解读的命理观测平台。
* **[Reflection](https://github.com/solplum/Reflection)** — **桌面端内省与复盘应用**
  专注心境梳理与底层决策念头复盘，倡导工具为人服务的工程哲学。

---

## ⚡ 快速开始

项目内技能适配遵循通用 `SKILL.md` 规范的 Agent 环境（如 Claude Code、Codex、ZCode 等）。

### 单技能引入
本仓库内的 `lzl-canvas`、`lzl-google-flow`、`lzl-codex`、`lzl-advisor`、`lzl-refactor`、`lzl-testplan`、`lzl-private` 和 `lzl-dream` 可独立使用：将 `skills/` 下对应的完整技能文件夹（含脚本和引用文档，如有）放入所用 Agent 支持的技能目录，不要只复制 `SKILL.md`。详情可参阅 [lzl-canvas 使用说明](skills/lzl-canvas/README.md)、[lzl-google-flow 使用说明](skills/lzl-google-flow/README.md)、[lzl-codex 使用说明](skills/lzl-codex/README.md) 或 [lzl-dream 使用说明](skills/lzl-dream/README.md)。

使用 `lzl-private` 时告诉 Agent：

> 使用 lzl-private 保存和按需查找我的重要资料。先检查已有配置；首次使用时，给我包含完整绝对路径的存储选项，只有检测到已有资料库时才展示复用选项。

普通资料需要 Python 3.10+；密钥功能额外使用 `keyring` 和系统凭据库。安装、密钥录入及安全边界见 [lzl-private 使用说明](skills/lzl-private/README.md)。用户的真实资料与密钥均不放在本仓库。

使用 `lzl-refactor` 时告诉 Agent：

> 使用 lzl-refactor，帮我重构这个组织、产品体系、软件项目或局部模块。先确认是梳理混乱、建议方向还是按我给定的目标研究，再给出一套包含架构图的推荐方案；这次不直接实施。

也可用 `$lzl-refactor` 调用。选择“建议方向”时，技能会先研究并提出方向，待你确认目标后再完成架构方案。完整交付分为“新架构、精简原因与架构图”和“详细内容”两部分，不默认附分步实施路线，也不会为了重构而强行改变有效结构。安装时请保留整个 `skills/lzl-refactor/` 目录；Codex 默认安装到 `~/.codex/skills/lzl-refactor/`（设置了 `CODEX_HOME` 时使用其下的 `skills/`）。

使用 `lzl-testplan` 时，在待测项目中告诉 Agent：

> 使用 lzl-testplan，针对本次改动设计贴近真实使用的测试方案。先查看需求、diff、相关代码和环境，说明具体怎么测、预期结果、必要权限、数据清理和完成标准。能查清的先查，影响方案的缺口及时问我；这次先出方案，不执行整套测试。

已知的交付目标、比较基线和授权可以一并提供，不清楚的无需先填技术权限表。该技能生成方案，不把方案就绪当作测试通过，也不会自动合并或发布。

其他链接到独立仓库的技能，按各自仓库说明引入。例如：
```bash
# 引入代码审查 Skill
git clone https://github.com/solplum/logic-review.git
```

### 工具管家自动化配置
亦可加载 **[setup-tool](https://github.com/solplum/setup-tool)**，通过交互式指令一站式完成依赖检测与路由装载。

---

## 🤝 贡献与交流

* **Star 支持**：若本项目对你的工作流有所启发，欢迎点亮右上角 ⭐ **Star**。
* **问题反馈**：若在使用中发现任何边界漏洞或有优化建议，欢迎提交 [Issues](https://github.com/solplum/lzl-skill/issues)。

---

<div align="center">
  <sub>Created with precision by <a href="https://github.com/solplum">sol</a></sub>
</div>
