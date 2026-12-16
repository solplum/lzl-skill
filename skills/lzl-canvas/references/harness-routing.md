# Cross-Harness Image Generation Routing

`lzl-canvas` is host-agnostic: its art-direction logic stays identical across harnesses, while execution routes cleanly to the active host's native image backend.

---

## 1. Host Detection & Dispatch Matrix

| Host / Target Backend | Primary Image Backend | How to Invoke |
|---|---|---|
| **Google Flow (Explicit Request)** | `lzl-google-flow` via `ego-browser` on `https://flow.google.com/` | Open/reuse a single `TaskSpace`, verify login (call `await task.handOff()` if login/2FA/CAPTCHA is needed), inspect the live model menu to select **Nano Banana 3** (fallback to **Nano Banana 2.1** only if NB3 daily quota is exhausted), set exact aspect ratio, submit once, and download the genuine **Original** file via `waitForEvent("download")` + `download.saveAs()` inside the same round. Never scrape preview thumbnails (`lh3.googleusercontent.com`). Close the tab with `await task.finish({ keep: [] })` after QA passes. |
| **Antigravity** | Built-in `image-generator` subagent | Call `invoke_subagent` with `TypeName: "image-generator"`, a descriptive `Role` (e.g. `"Fine-Art Painter"`, `"Printmaker"`, `"Analog Darkroom Printer"`), and a `Prompt` containing the finalized art-direction prompt, requested aspect ratio, and target output file path (if needed). |
| **Codex** | Built-in `image_gen` tool | Call `image_gen` directly following its active tool schema. Pass aspect ratio / size via tool parameters, NOT as text flags inside the prompt. |
| **Claude Code / Other Harnesses** | Native image tool or configured MCP tool | Inspect the session's available tools for any image generation tool (e.g., MCP `generate_image`, `image_gen`, etc.) and invoke it directly. |
| **Explicit CLI / API Fallback** *(Only when user explicitly asks, or in CLI-only hosts with verified credentials)* | `gemini-api` CLI or configured OpenAI image CLI | Verify the CLI binary and credentials exist first; execute cleanly and save the resulting PNG/JPG to the workspace. |

---

## 2. Fail-Fast Policy (No Premature or Silent Fallbacks)

If the active host has **no built-in image tool, no image MCP server, and no authenticated image CLI**:
- **NEVER** silently substitute SVG, HTML/CSS Canvas art, Pillow procedural drawings, or ASCII art and pretend the artwork was generated.
- **DO** report clearly and concisely:
  1. That the active host currently has no image-generation backend available.
  2. How to run it with real image generation (e.g., switch to Codex with `image_gen`, Antigravity with `image-generator`, Google Flow via `lzl-google-flow`, or configure an image MCP / CLI credential).
  3. Provide the complete, finalized **lzl-canvas Art Direction Prompt** so the user can immediately run it or paste it into any image generator.

---

## 3. Reference-Image Restyling & Editing

When the user provides a local photo, sketch, or existing artwork to transform into any of the 8 `lzl-canvas` physical style packs:

1. **Inspect the reference first** (respecting host rules on image reading) to preserve key subject identity, spatial layout, key lighting anchors, and any invariant elements the user asked to keep.
2. **Pass the reference through the host's supported mechanism**:
   - **Codex (`image_gen`)**: Pass the local reference image path via the tool's reference/input image parameter.
   - **Antigravity (`image-generator`)**: Include the absolute path of the reference image in the subagent prompt and clearly instruct which identity/composition anchors to preserve while completely re-rendering every surface in the selected style pack's physical medium.
   - **Google Flow (`ego-browser`)**: Upload the local reference via `waitForFileChooser()` + `chooser.setFiles(absPath)` (hand off via `task.handOff()` if a first-time copyright/terms confirmation modal appears).
3. **Explicitly prohibit digital-filter shortcuts**: Instruct the model to *recreate the scene from scratch in the chosen physical medium* (e.g., raw Xuan ink, transparent watercolor on cotton paper, carved woodblock, or 35mm cinema negative) rather than pasting a cheap filter overlay onto a photograph.

---

## 4. File Saving & Hygiene

- If the user specifies a destination path, save/copy the finished image there.
- Otherwise, save to a clean, descriptive filename in the user's workspace (or current working directory / requested output folder), e.g., `outputs/misty-canal_transparent-watercolor.png`, avoiding silent overwrite of existing deliverables unless the user explicitly asks to replace them.
- Always surface a clickable file link to the saved image in the final response.
