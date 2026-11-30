---
name: lzl-canvas
description: >-
  Cross-harness expressive fine-art image generation and restyling skill (Antigravity, Codex, Claude Code).
  Delivers breathtaking, awe-inspiring fine-art paintings grounded in believable real-world space and lighting—weaving
  the entire canvas (including sky, air, mist, water, and light itself) from dense, rhythmic, directional impasto brushstrokes
  and luminous pure-color juxtaposition, channeling the electric artistic soul of masterworks like The Starry Night
  without ever copying its motifs or palette.
  Supports luminous woven impasto oil, sculpted palette knife oil, vivid gouache/tempera, and radiant textured pastel.
  Use when the user asks for breathtaking painterly fine art, expressive oil/gouache/pastel illustrations,
  "类似梵高星空那种艺术感" (awe-inspiring artistic sensibility grounded in reality, never literal imitation),
  museum-grade dramatic imagery, or restyling a photo/concept into a dazzling living hand-painted canvas.
  Do NOT use for smooth photorealistic photography, flat cartoon/decorative art, clean vector UI icons, technical diagrams, or literal Van Gogh pastiche.
---

# LZL Canvas (`lzl-canvas`) — Expressive Fine-Art Image Director

Turn any subject, scene, emotion, or reference image into a **breathtaking, jaw-dropping museum-grade painting grounded in believable reality**—automatically routed to the active host's native image generator.

## The Golden Rule: Awe-Inspiring Woven Light × Grounded Reality, Never Pastiche

What makes *The Starry Night* stop viewers dead in their tracks is **NOT** blue-and-yellow spirals—it is **a real world transfigured into blazing, rhythmic, tactile light woven out of thousands of distinct living brushstrokes**.

Hold all four pillars simultaneously—never diluting the painting into tame "concept art", never flattening it into cartoons, and never copying *The Starry Night*:

1. **Woven Rhythmic Brushwork Across the ENTIRE Canvas (Zero Smooth Airbrush Sky/Air)**:
   - Never leave the sky, mist, clouds, or light glow smoothly blended like digital art!
   - Weave **every passage—especially sky, illuminated air, reflections, water, and shadows—from dense, distinct, directional, sculpted strokes and rhythmic broken-color dashes** of thick physical paint. Let every square centimeter shimmer like luminous stained glass forged from oil pigment.
2. **Breathtaking Sublime Drama & Radiant Luminosity (惊艳，绝不平淡)**:
   - Stage the subject at its most awe-inspiring natural lighting crescendo: blazing twilight skies parting over dark peaks, glowing rain-soaked boulevards, molten sunset reflections shattering across deep water, cathedral light shafts piercing mist, or luminous alpine nights.
   - Drive dramatic chiaroscuro: **incandescent, jewel-bright painted highlights** colliding against **deep, velvety, saturated chromatic shadows** (royal indigo, deep plum, dark emerald, burnt crimson—never muddy grey or dead black).
3. **Grounded Real-World Spatial Truth (基于现实，绝不卡通扁平)**:
   - Preserve authentic **three-dimensional volume, real architectural/geological weight, believable perspective, natural proportions, and true aerial depth**.
   - Keep light physically convincing: glowing lamps, suns, and reflections illuminate nearby surfaces and cast believable shadows—never flat decorative color ribbons, heavy black outlines, or cartoonish spiky star-bursts.
4. **Strict Anti-Pastiche Across All Media & Palettes**:
   - Derive dazzling color tension from the *actual subject and mood*—never lock into blue-and-yellow.
   - Choose among four kindred tactile media: **Luminous Woven Impasto Oil** *(default)*, **Sculpted Palette Knife Oil**, **Radiant Expressive Gouache/Tempera**, and **Vibrant Layered Oil/Soft Pastel**.

## Workflow

### Step 1: Extract Brief & Choose Mode

Extract from the user's request:
- **Subject & breathtaking moment**: What real scene is depicted, and what lighting/weather crescendo will make it unforgettable?
- **Lighting & emotional voltage**: Fiery twilight, luminous rain-night, radiant dawn mist, blazing autumn sun, storm-breaking gold, glowing alpine night, etc.
- **Medium preference**: Honor if specified; otherwise auto-select the best fit from Step 2.
- **Constraints**: Aspect ratio, orientation, reference image path (if restyling/editing), output save path, or exact elements to keep.

Choose interaction mode:
- **Direct Mode (Default)**: Proceed immediately through Steps 2–4 and generate the image without stalling for confirmation.
- **Explore Mode** (only when the user explicitly asks to discuss options, brainstorm composition, or "先给方案"): Present a concise 4-line Art Direction Brief (Medium, Sublime Lighting & Color Collision, Woven Brushwork Energy, Grounded Composition) and generate after approval.

### Step 2: Translate into 5-Axis Art Direction

Consult [references/aesthetic-engine.md](references/aesthetic-engine.md) for the exact **Woven Impasto** recipes, sublime chromatic palettes, and directional brushstroke mechanics. Consult [references/prompt-examples.md](references/prompt-examples.md) when calibrating complex scenes.

Build the art direction along five axes:

1. **Select Medium** (choose one primary physical medium):
   - **Luminous Woven Impasto Oil on Raw Linen** *(default)* — dense, distinct, directional hog-bristle strokes and rhythmic thick dashes weaving sky, light, air, and solid terrain into gleaming three-dimensional relief. Best for dramatic landscapes, nights, portraits, coastlines, monumental architecture.
   - **Sculpted Palette Knife & Bristle Oil on Canvas** — blazing buttery slabs of pure jewel-toned paint paired with dense directional brushwork, shattering real urban lights, rain, and storm waves into dazzling tactile shimmer.
   - **Radiant Expressive Gouache & Matte Tempera on Heavy Cotton Paper** — dense, velvety, jewel-saturated matte strokes layered in vibrant rhythmic marks with luminous sunlit glow and grounded spatial depth.
   - **Vibrant Layered Oil & Soft Pastel on Cold-Press Rag Paper** — intense, densely hatched broken-color strokes and glowing chalky pigment crests weaving sky and sea into electric atmospheric luminosity.
2. **Stage Sublime Grounded Lighting & Chromatic Collision**:
   - Pair **dramatic real-world light radiance** (blazing horizon glow, sunlit cloud breaks, shimmering wet reflections, radiant windows/lamps) with **deep velvety chromatic shadows** that carve monumental 3D mass.
   - Always use **optical broken-color juxtaposition** (laying distinct adjacent dashes of complementary pure pigments side by side so the canvas glows visually from within).
3. **Weave Directional Rhythmic Brushwork Into Real 3D Form**:
   - Explicitly specify that **sky, clouds, mist, light halos, water, and terrain are ALL built from visible, distinct, rhythmically aligned thick brushstrokes**—forbidding smooth airbrushed gradients!
   - Align stroke currents with real physical forces (wind rushing over ridges, light radiating softly through night haze, rain slanting across cobblestones, water rippling in perspective) while varying stroke thickness from bold sculpted foreground relief to finer shimmering distance.
4. **Anchor Monumental Composition & Real Depth**:
   - Ground the awe in sweeping foreground-to-horizon recession, authentic geological/architectural silhouette, and unmistakable sense of physical scale.
5. **Run Anti-Pastiche & Anti-Dilution Sanitizer (Mandatory)**:
   - NEVER write pastiche triggers: `Van Gogh`, `Vincent`, `Starry Night`, `swirling blue and yellow`, `swirling sky`, `cypress tree`, `starry vortex`, `Post-Impressionist swirl`, `oil painting filter`.
   - NEVER write photo/smooth/dilution buzzwords: `photorealistic`, `smoothly blended`, `soft airbrush`, `subtle`, `muted`, `understated`, `modest`, `8k`, `octane render`, `Unreal Engine`, `3D render`, `digital concept art`, `glossy`.
   - NEVER write flat-cartoon triggers: `flat color ribbons`, `spiky star-burst`, `cartoonish`, `heavy black outlines`, `folk art stripes`.
   - For **night scenes**: build breathtaking nocturnal awe through **dense, gleaming directional oil dashes weaving deep sapphire, electric turquoise, luminous amethyst-rose clouds, and crisp scattered starlight above solid monumental terrain lit by rich radiant copper-gold light**—strictly forbidding concentric spirals or yellow circular star rings.

### Step 3: Route to the Active Host's Image Generator

Read [references/harness-routing.md](references/harness-routing.md) for host-specific details and reference-image handling.

Dispatch in strict priority order:
1. **Antigravity**: Invoke the built-in `image-generator` subagent (`invoke_subagent` with `TypeName="image-generator"`). Pass the finalized natural-language painterly prompt, desired aspect ratio, and target save path (or copy the generated output to the requested destination). Only use `gemini-api` CLI if the user explicitly asks for CLI/API controls.
2. **Codex**: Call the built-in `image_gen` tool directly using its current tool schema. Pass local reference images when restyling/editing. Keep provider-specific flags out of the prompt text.
3. **Claude Code / Other Harnesses**:
   - Use any native image-generation tool or configured image MCP server present in the session.
   - If none exists, check for a configured image CLI (e.g., `gemini-api` or OpenAI image CLI) only if authenticated in the environment.
   - **Fail-Fast Rule (No Silent Fallback)**: If the current host has no working image-generation tool, MCP, or authenticated CLI, **do NOT silently degrade to SVG, HTML Canvas, CSS, or ASCII art**. Explicitly report that no image-generation backend is available in this host, state how to enable one (or suggest running in Codex/Antigravity), and output the complete, ready-to-use Art Direction Prompt.

### Step 4: Aesthetic Quality Self-Audit & Delivery

Inspect the generated image against five strict criteria before presenting it:
1. **Zero Pastiche**: No unrequested Starry Night concentric swirls, blue-yellow lock-in, or Van Gogh cosplay.
2. **Breathtaking Awe (Not "淡" / Tame)**: Does it stop the viewer in their tracks with radiant light, rich dramatic contrast, and dazzling color life?
3. **Woven Impasto Everywhere (Zero Smooth Digital Sky/Air)**: Are the sky, clouds, glow, and air visibly woven from distinct, rhythmic, gleaming thick brushstrokes rather than smoothly blended concept-art fog?
4. **Grounded in Reality (Not Flat Cartoon)**: Do terrain, architecture, perspective, lighting falloff, and aerial depth feel convincingly real and three-dimensional?
5. **Subject Fidelity**: Accurately honors the user's subject, mood, and constraints.

If the output looks diluted/smooth in the sky, flattens into cartoon ribbons, or slips into Starry Night spirals, refine the prompt once—amplifying **dense woven directional impasto strokes across the sky/light** and **high-contrast sublime luminosity**—and regenerate.

**Delivery format**:
- Present / link the final saved image file cleanly.
- Add a concise 2–3 line **Atelier Note** naming the chosen medium, sublime lighting/color tension, and woven brushwork direction (plus any refinement taken). Avoid lengthy essays.
