<p align="center">
  <a href="./README.md">简体中文</a> · <strong>English</strong>
</p>

<div align="center">

# lzl-canvas · Luminous Woven Impasto Studio

**Give AI art the electric, tactile brushwork of museum expressionism—grounded in real light and space, without ever falling back on blue-and-yellow *Starry Night* clichés.**

</div>

---

## Gallery

All six artworks below span four physical painting media and radically different moods—generated directly with `lzl-canvas` rules:

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/examples/fjord-twilight-impasto.jpg" alt="Blazing Twilight Fjord" /><br />
      <strong>Woven Impasto Oil · Nordic Fjord Twilight</strong><br />
      <sub>Molten rose-gold clouds meeting turquoise water and deep sapphire cliffs</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/examples/canyon-nocturne-impasto.jpg" alt="Luminous Mountain Pass Night" /><br />
      <strong>Woven Impasto Oil · Canyon Night Lantern</strong><br />
      <sub>Radiant, flowing night atmosphere with zero concentric swirl clichés</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/examples/canvas-rainy-harbor-knife.jpg" alt="Rain-Drenched Old Harbor" /><br />
      <strong>Sculpted Palette Knife · Rainy Harbor Alley</strong><br />
      <sub>Warm lantern glow fractured across wet cobblestones and moored hulls</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/examples/canvas-sunlit-conservatory-gouache.jpg" alt="Sunlit Conservatory Desk" /><br />
      <strong>Expressive Gouache · Afternoon Conservatory</strong><br />
      <sub>Streaming saffron sunbeams, terracotta blooms, and a sleeping ginger cat</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/examples/canvas-coastal-dawn-pastel.jpg" alt="Coastal Dawn Pastel" /><br />
      <strong>Oil &amp; Soft Pastel · Windswept Coastal Dawn</strong><br />
      <sub>Thousands of crisp hatched strokes over coarse cotton paper grain</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/examples/canvas-candlelit-cellist-impasto.jpg" alt="Candlelit Cellist Studio" /><br />
      <strong>Woven Impasto Oil · Candlelit Chamber</strong><br />
      <sub>Molten candlelight meeting deep evening blue outside a tall window</sub>
    </td>
  </tr>
</table>

---

## Why This Exists

Ask a typical AI image tool for *"Van Gogh style"* and you usually get one of two extremes: either a heavy-handed blue-and-yellow spiral filter pasted over everything, or an overly polite digital illustration with flat, smooth gradients.

`lzl-canvas` keeps the tactile, shimmering soul of woven oil paint while handing color, mood, and perspective back to your scene:

- **Every inch is woven, including the sky and air**: Clouds, mist, water ripples, and light halos are built from directional, rhythmic strokes of pure juxtaposed color instead of digital airbrushing.
- **Breathtaking yet grounded in reality**: Real three-dimensional depth, convincing light falloff, and deep chromatic shadows anchor the scene so nothing looks like flat wallpaper.
- **Four expressive physical media**: Choose (or let the skill pick) between luminous impasto oil, sculpted palette knife, vibrant gouache, and textured oil/soft pastel.

---

## Just Ask Naturally

Once installed, describe what you want to see in plain language:

- *"Use `lzl-canvas` to paint a Nordic fjord village at blazing twilight—breathtaking yet grounded in reality."*
- *"Paint a rain-drenched old harbor alley at dusk with a palette knife, lanterns reflecting in wet stones."*
- *"Use expressive gouache to paint a sun-drenched glass conservatory desk with a ginger cat curled in the light."*
- *"Restyle this photo into heavy woven impasto oil—share the composition and color plan with me before rendering."*

Add **"plan first"** anytime you want to review the composition and palette before generating the final image.

---

<details>
<summary>Installation &amp; Technical Details (click to expand)</summary>

### Cross-Harness Routing

Compatible with the open `SKILL.md` standard and routes automatically to your host's image capability:

- **Antigravity**: Invokes the built-in `image-generator` subagent (or `gemini-api` CLI on demand)
- **Codex**: Uses built-in `image_gen` for generation and reference-based restyling
- **Claude Code / Other Hosts**: Uses available native image tools, MCPs, or configured CLIs; if no image backend is available, cleanly fails fast and outputs the complete art-directed prompt

### Installation

Copy or symlink the full folder (`SKILL.md`, `references/`, and `assets/`) into your agent's skills directory:

```bash
git clone https://github.com/solplum/lzl-canvas.git ~/.agents/skills/lzl-canvas

# Link to the agent(s) you use
mkdir -p ~/.gemini/config/skills && ln -sfn ~/.agents/skills/lzl-canvas ~/.gemini/config/skills/lzl-canvas
mkdir -p ~/.codex/skills && ln -sfn ~/.agents/skills/lzl-canvas ~/.codex/skills/lzl-canvas
mkdir -p ~/.claude/skills && ln -sfn ~/.agents/skills/lzl-canvas ~/.claude/skills/lzl-canvas
```

> A mirrored copy is also kept inside [solplum/lzl-skill](https://github.com/solplum/lzl-skill); this repository is the canonical home for `lzl-canvas`.

### Structure

```text
lzl-canvas/
├── SKILL.md                    # Core workflow, five-axis translation & quality checks
├── README.md / README.en.md    # Bilingual showcase gallery & guide
├── assets/examples/            # 6 gallery artworks
└── references/
    ├── aesthetic-engine.md     # 4 media recipes, lighting archetypes & anti-pastiche rules
    ├── harness-routing.md      # Host routing & restyling specs
    └── prompt-examples.md      # 5 calibrated end-to-end examples
```

### License

[MIT License](./LICENSE)

</details>
