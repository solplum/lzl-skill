<p align="center">
  <a href="./README.md">简体中文</a> · <strong>English</strong>
</p>

<div align="center">

# lzl-skill · Practical AI Agent Skills Collection

<img src="./assets/hero.jpg" alt="lzl-skill Artisan Cabinet of Curiosities" width="880" />

**A curated collection of practical skills for everyday AI assistants—covering fine-art image direction, code review, weekly reporting, Git safety, memory maintenance, and classical cultural tools. Clone one repo for all 24 lightweight skills, or explore the flagship standalone projects.**

</div>

---

## Directory at a Glance

### 1. Creative &amp; Visual Expression

| Skill / Project | What It Helps You Do | Location |
| :--- | :--- | :--- |
| **lzl-canvas** | Directs 10 physical fine-art & analog style packs (impasto, classical/surrealist oil, Eastern ink/mineral, watercolor, woodblock/Riso, anime/storybook, charcoal/copperplate, 35mm/darkroom film, felt/papercut diorama, stained glass/urushi lacquer) with fearless original aesthetic direction | [Folder](./skills/lzl-canvas/SKILL.md) · [Standalone Repo](https://github.com/solplum/lzl-canvas) |
| **lzl-google-flow** | Navigate Google Flow's latest image, short-film, and music workflows without wasting credits | [Folder](./skills/lzl-google-flow/SKILL.md) |
| **anything2video** | Turn a topic, webpage, PDF, or story into voiced animated videos across 23 visual styles | [Flagship Repo](https://github.com/solplum/anything2video) |
| **glassify** | Retrofit existing CSS, Tailwind, or Flutter interfaces into readable frosted glass | [Flagship Repo](https://github.com/solplum/glassify) |

### 2. Engineering Quality, Reporting &amp; Collaboration

| Suite | Included Helpers | Location |
| :--- | :--- | :--- |
| **QA &amp; Verification (4-in-1)** | `lzl-logic-review`, `lzl-testplan`, `lzl-run-all`, `lzl-visual-compare` | [dev-qa-skills](https://github.com/solplum/dev-qa-skills) · Mirrored here |
| **Reporting &amp; Handoffs (5-in-1)** | `lzl-worklog`, `lzl-alllog`, `change-report`, `lzl-changelog`, `lzl-excel` | [log-skill](https://github.com/solplum/log-skill) · Mirrored here |
| **Git Branch Integration** | `lzl-merge` (coverage-aware local branch &amp; feature integration) | [agent-git-workflow-skills](https://github.com/solplum/agent-git-workflow-skills) · Mirrored here |
| **Memory &amp; Maintenance (4+1)** | `weaver-自我迭代`, `memory-keeper`, `file-tidy`, `debug-architect`, `skill-optimizer` | [weaver-evolve](https://github.com/solplum/weaver-evolve) · Mirrored here |

### 3. Decision Advisors, Vault &amp; Cross-Agent Helpers

| Skill | When to Call It | Location |
| :--- | :--- | :--- |
| **lzl-advisor** | Weigh project trade-offs, risks, costs, and ownership boundaries before writing code | [Folder](./skills/lzl-advisor/SKILL.md) |
| **lzl-antigravity** | Call Antigravity from Codex to review code or screenshots, compare designs, diagnose bugs, or edit in a separate Git worktree | [Guide](./skills/lzl-antigravity/README.md) |
| **lzl-refactor** | Study messy architecture and deliver one clear, diagrammed restructuring recommendation | [Folder](./skills/lzl-refactor/SKILL.md) |
| **lzl-codex** | Bring in a second-opinion reviewer/advisor for backend logic or audio/video QA when requested | [Folder](./skills/lzl-codex/SKILL.md) |
| **lzl-private** | Store personal notes and API credentials locally in your OS keychain—completely outside repositories | [Folder](./skills/lzl-private/SKILL.md) |
| **setup-tool** | Inspect your environment, install tools/skills cleanly, and generate plain-language manuals | [Folder](./skills/setup-tool/SKILL.md) |

### 4. Classical Culture &amp; Inner Reflection

| Skill / Project | What It Helps You Do | Location |
| :--- | :--- | :--- |
| **lzl-dream** | Pure classical Chinese dream interpretation backed by 3,505 verified historical passages | [Folder](./skills/lzl-dream/SKILL.md) · [Standalone Repo](https://github.com/solplum/lzl-dream) |
| **high-confidence-mingli-skill** | Cross-checked BaZi, Ziwei Doushu, and Qizheng Siyu readings grounded in classical texts | [Flagship Repo](https://github.com/solplum/high-confidence-mingli-skill) |
| **fortune-observatory** | Open-source astronomical ephemeris and classical reading web platform | [App Repo](https://github.com/solplum/fortune-observatory) |
| **Reflection** | Local-first desktop reflection space for noticing thought patterns without judgment | [App Repo](https://github.com/solplum/Reflection) |

---

## Try Saying

- *"Use `lzl-canvas` to paint a rainy twilight harbor alley with a palette knife."*
- *"Use `lzl-dream` to interpret this dream using classical Chinese sources."*
- *"Use `lzl-advisor` to help me decide whether this legacy module is worth rewriting right now."*
- *"Use `lzl-private` to set up a local vault for my project notes."*

---

<details>
<summary>Installation &amp; Sync Tools (click to expand)</summary>

### Install All 24 Skills at Once

All 24 skills in `skills/` follow the open `SKILL.md` standard (Claude Code, Codex, Antigravity, ZCode, and compatible tools):

```bash
git clone https://github.com/solplum/lzl-skill.git
mkdir -p ~/.agents/skills
cp -R lzl-skill/skills/* ~/.agents/skills/
```

### Upstream Sync Verification

Mirrored entries are tracked in `skills-manifest.json` and kept aligned via `scripts/sync_skills.py`:

```bash
python3 scripts/sync_skills.py --check
python3 scripts/sync_skills.py --sync
```

### License

[MIT License](./LICENSE)

</details>
