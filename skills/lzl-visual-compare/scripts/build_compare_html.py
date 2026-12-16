#!/usr/bin/env python3
"""Build a self-contained offline before/after screenshot comparison HTML from a JSON manifest."""

from __future__ import annotations

import argparse
import base64
import html
import json
import re
import struct
import sys
from pathlib import Path
from typing import Any

SECTION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
INLINE_CODE_RE = re.compile(r"`([^`]+)`")
JPEG_SOF_MARKERS = {
    0xC0, 0xC1, 0xC2, 0xC3,
    0xC5, 0xC6, 0xC7,
    0xC9, 0xCA, 0xCB,
    0xCD, 0xCE, 0xCF,
}


def detect_image_info(data: bytes, path: Path) -> tuple[str, int, int]:
    """Return (mime_type, width, height) for PNG, JPEG, or WebP bytes."""
    if not data:
        raise ValueError(f"Empty image file: {path}")

    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24 and data[12:16] == b"IHDR":
        width, height = struct.unpack(">II", data[16:24])
        if width > 0 and height > 0:
            return "image/png", width, height

    if data.startswith(b"\xff\xd8"):
        dims = _parse_jpeg_dimensions(data)
        if dims is not None:
            return "image/jpeg", dims[0], dims[1]

    if len(data) >= 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        dims = _parse_webp_dimensions(data)
        if dims is not None:
            return "image/webp", dims[0], dims[1]

    raise ValueError(f"Unsupported or corrupted image file: {path}")


def _parse_jpeg_dimensions(data: bytes) -> tuple[int, int] | None:
    offset = 2
    size = len(data)
    while offset < size:
        while offset < size and data[offset] == 0xFF:
            offset += 1
        if offset >= size:
            return None
        marker = data[offset]
        offset += 1
        if marker in (0xD8, 0x00, 0x01) or (0xD0 <= marker <= 0xD7):
            continue
        if marker in (0xD9, 0xDA):
            return None
        if offset + 2 > size:
            return None
        seg_len = struct.unpack(">H", data[offset : offset + 2])[0]
        if seg_len < 2 or offset + seg_len > size:
            return None
        if marker in JPEG_SOF_MARKERS:
            if seg_len < 7 or offset + 7 > size:
                return None
            height, width = struct.unpack(">HH", data[offset + 3 : offset + 7])
            return (width, height) if width > 0 and height > 0 else None
        offset += seg_len
    return None


def _parse_webp_dimensions(data: bytes) -> tuple[int, int] | None:
    chunk = data[12:16]
    if chunk == b"VP8X" and len(data) >= 30:
        width = 1 + int.from_bytes(data[24:27], "little")
        height = 1 + int.from_bytes(data[27:30], "little")
        return (width, height) if width > 0 and height > 0 else None
    if chunk == b"VP8L" and len(data) >= 25 and data[20] == 0x2F:
        bits = int.from_bytes(data[21:25], "little")
        width = (bits & 0x3FFF) + 1
        height = ((bits >> 14) & 0x3FFF) + 1
        return (width, height) if width > 0 and height > 0 else None
    if chunk == b"VP8 " and len(data) >= 30 and data[23:26] == b"\x9d\x01\x2a":
        raw_w, raw_h = struct.unpack("<HH", data[26:30])
        width = raw_w & 0x3FFF
        height = raw_h & 0x3FFF
        return (width, height) if width > 0 and height > 0 else None
    return None


def render_inline_text(text: str) -> str:
    """Escape HTML special characters and convert backtick spans into <code>."""
    escaped = html.escape(text, quote=True)
    return INLINE_CODE_RE.sub(r"<code>\1</code>", escaped)


def _require_non_empty_str(obj: dict[str, Any], field: str, ctx: str) -> str:
    value = obj.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{ctx}.{field} must be a non-empty string")
    return value.strip()


def _optional_str(obj: dict[str, Any], field: str, ctx: str, default: str = "") -> str:
    if field not in obj or obj[field] is None:
        return default
    value = obj[field]
    if not isinstance(value, str):
        raise ValueError(f"{ctx}.{field} must be a string")
    return value.strip()


def _validate_source(raw: dict[str, Any], field: str) -> dict[str, Any]:
    src = raw.get(field)
    if not isinstance(src, dict):
        raise ValueError(f"manifest.{field} must be an object")
    label = _require_non_empty_str(src, "label", f"manifest.{field}")
    lines = src.get("lines")
    if not isinstance(lines, list) or not lines:
        raise ValueError(f"manifest.{field}.lines must be a non-empty list of strings")
    cleaned_lines: list[str] = []
    for idx, line in enumerate(lines):
        if not isinstance(line, str) or not line.strip():
            raise ValueError(f"manifest.{field}.lines[{idx}] must be a non-empty string")
        cleaned_lines.append(line.strip())
    return {"label": label, "lines": cleaned_lines}


def _resolve_image_path(raw_path: str, base_dir: Path) -> Path:
    candidate = Path(raw_path).expanduser()
    if not candidate.is_absolute():
        candidate = base_dir / candidate
    return candidate.resolve()


def _validate_shot(
    raw_shot: Any,
    ctx: str,
    default_caption: str,
    section_title: str,
    base_dir: Path,
) -> dict[str, Any]:
    if not isinstance(raw_shot, dict):
        raise ValueError(f"{ctx} must be an object")
    image_ref = _require_non_empty_str(raw_shot, "image", ctx)
    image_path = _resolve_image_path(image_ref, base_dir)
    if not image_path.is_file():
        raise ValueError(f"{ctx}.image file not found: {image_path}")
    data = image_path.read_bytes()
    mime, width, height = detect_image_info(data, image_path)
    caption = _optional_str(raw_shot, "caption", ctx, default_caption) or default_caption
    subcaption = _optional_str(raw_shot, "subcaption", ctx)
    alt = _optional_str(raw_shot, "alt", ctx, f"{caption} · {section_title}") or f"{caption} · {section_title}"
    return {
        "caption": caption,
        "subcaption": subcaption,
        "alt": alt,
        "mime": mime,
        "width": width,
        "height": height,
        "b64": base64.b64encode(data).decode("ascii"),
    }


def validate_manifest(raw: Any, base_dir: Path) -> dict[str, Any]:
    """Validate manifest structure and resolve/verify all image assets."""
    if not isinstance(raw, dict):
        raise ValueError("Manifest root must be a JSON object")

    title = _require_non_empty_str(raw, "title", "manifest")
    page_title = _optional_str(raw, "pageTitle", "manifest", title) or title
    captured_at = _optional_str(raw, "capturedAt", "manifest")
    before_source = _validate_source(raw, "beforeSource")
    after_source = _validate_source(raw, "afterSource")
    scope_note = _optional_str(raw, "scopeNote", "manifest")

    highlights_raw = raw.get("highlights")
    highlights: list[str] = []
    if highlights_raw is not None:
        if not isinstance(highlights_raw, list):
            raise ValueError("manifest.highlights must be a list of strings")
        for idx, item in enumerate(highlights_raw):
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"manifest.highlights[{idx}] must be a non-empty string")
            highlights.append(item.strip())

    sections_raw = raw.get("sections")
    if not isinstance(sections_raw, list) or not sections_raw:
        raise ValueError("manifest.sections must be a non-empty list")

    seen_ids: set[str] = set()
    sections: list[dict[str, Any]] = []
    for idx, item in enumerate(sections_raw):
        ctx = f"manifest.sections[{idx}]"
        if not isinstance(item, dict):
            raise ValueError(f"{ctx} must be an object")
        sec_id = _require_non_empty_str(item, "id", ctx)
        if not SECTION_ID_RE.match(sec_id):
            raise ValueError(f"{ctx}.id '{sec_id}' must match {SECTION_ID_RE.pattern}")
        if sec_id in seen_ids:
            raise ValueError(f"Duplicate section id: '{sec_id}'")
        seen_ids.add(sec_id)

        sec_title = _require_non_empty_str(item, "title", ctx)
        nav_label = _optional_str(item, "navLabel", ctx, sec_title) or sec_title
        description = _optional_str(item, "description", ctx)
        footnote = _optional_str(item, "footnote", ctx)
        before_shot = _validate_shot(
            item.get("before"), f"{ctx}.before", before_source["label"], sec_title, base_dir
        )
        after_shot = _validate_shot(
            item.get("after"), f"{ctx}.after", after_source["label"], sec_title, base_dir
        )
        sections.append({
            "id": sec_id,
            "title": sec_title,
            "navLabel": nav_label,
            "description": description,
            "footnote": footnote,
            "before": before_shot,
            "after": after_shot,
        })

    summary = _optional_str(raw, "summary", "manifest")
    if not summary:
        pair_count = len(sections)
        shot_count = pair_count * 2
        when_part = f"拍摄于 {captured_at}。" if captured_at else ""
        summary = (
            f"{pair_count} 组、{shot_count} 张真实截图对比。{when_part}"
            f"左侧为{before_source['label']}，右侧为{after_source['label']}。点击截图可放大查看。"
        )

    return {
        "title": title,
        "pageTitle": page_title,
        "capturedAt": captured_at,
        "summary": summary,
        "beforeSource": before_source,
        "afterSource": after_source,
        "scopeNote": scope_note,
        "highlights": highlights,
        "sections": sections,
    }


def _render_figure(shot: dict[str, Any]) -> str:
    sub = f" <small>{render_inline_text(shot['subcaption'])}</small>" if shot["subcaption"] else ""
    alt_esc = html.escape(shot["alt"], quote=True)
    aria_esc = html.escape(f"放大查看：{shot['alt']}", quote=True)
    return (
        f"<figure>"
        f"<figcaption>{render_inline_text(shot['caption'])}{sub}</figcaption>"
        f'<button class="shot" type="button" aria-label="{aria_esc}">'
        f'<img src="data:{shot["mime"]};base64,{shot["b64"]}" '
        f'alt="{alt_esc}" width="{shot["width"]}" height="{shot["height"]}" loading="lazy">'
        f"</button></figure>"
    )


def _render_source_card(source: dict[str, Any]) -> str:
    body = "<br>".join(render_inline_text(line) for line in source["lines"])
    return f"<div><dt>{render_inline_text(source['label'])}</dt><dd>{body}</dd></div>"


def build_html(raw_manifest: Any, base_dir: Path) -> tuple[str, dict[str, int]]:
    """Build complete HTML document and return (html_text, stats)."""
    manifest = validate_manifest(raw_manifest, base_dir)

    nav_links = "".join(
        f'<a href="#{html.escape(sec["id"], quote=True)}">{render_inline_text(sec["navLabel"])}</a>'
        for sec in manifest["sections"]
    )
    scope_html = (
        f'<p class="scope-note">{render_inline_text(manifest["scopeNote"])}</p>'
        if manifest["scopeNote"]
        else ""
    )
    highlights_html = ""
    if manifest["highlights"]:
        items = "".join(f"<li>{render_inline_text(item)}</li>" for item in manifest["highlights"])
        highlights_html = f'<ul class="highlights" aria-label="关键差异要点">{items}</ul>'

    section_blocks: list[str] = []
    for sec in manifest["sections"]:
        sec_id = html.escape(sec["id"], quote=True)
        title_id = html.escape(f"{sec['id']}-title", quote=True)
        desc_html = f"<p>{render_inline_text(sec['description'])}</p>" if sec["description"] else ""
        foot_html = (
            f'<p class="scope-note">{render_inline_text(sec["footnote"])}</p>'
            if sec["footnote"]
            else ""
        )
        section_blocks.append(
            f'<section id="{sec_id}" aria-labelledby="{title_id}">'
            f'<h2 id="{title_id}">{render_inline_text(sec["title"])}</h2>'
            f"{desc_html}"
            f'<div class="pair">{_render_figure(sec["before"])}{_render_figure(sec["after"])}</div>'
            f"{foot_html}</section>"
        )

    html_text = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(manifest["pageTitle"], quote=True)}</title>
<style>
:root {{ color-scheme: light; --ink:#162823; --muted:#51655c; --brand:#0e5f55; --line:#d5e1d9; --paper:#fff; --ground:#edf3ef; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; color:var(--ink); background:var(--ground); font:16px/1.6 Inter, "PingFang SC", "Microsoft YaHei", system-ui, sans-serif; }}
header {{ background:#142d26; color:#f6faf7; }}
.container {{ width:min(1540px,calc(100% - 64px)); margin-inline:auto; }}
.hero {{ padding:42px 0 28px; }}
h1 {{ margin:0; font-size:clamp(28px,3.6vw,46px); line-height:1.15; letter-spacing:-.03em; }}
.hero p {{ margin:12px 0 0; color:#d2e7da; max-width:96ch; }}
.hero code {{ background:rgb(255 255 255 / .12); padding:1px 6px; border-radius:4px; font-size:.9em; }}
.source-grid {{ display:grid; gap:12px; grid-template-columns:repeat(2,minmax(0,1fr)); margin:20px 0 0; }}
.source-grid div {{ border:1px solid #527366; border-radius:12px; padding:12px 16px; }}
.source-grid dt {{ color:#d4eade; font-size:.86rem; font-weight:700; }}
.source-grid dd {{ margin:4px 0 0; overflow-wrap:anywhere; font-size:.94rem; }}
.highlights {{ margin:14px 0 0; padding:12px 18px 12px 32px; border:1px solid #43665a; border-radius:10px; background:rgb(255 255 255 / .05); color:#e6f7eb; font-size:.92rem; }}
.highlights li + li {{ margin-top:4px; }}
nav {{ display:flex; flex-wrap:wrap; gap:6px 22px; border-top:1px solid #43665a; margin-top:22px; padding-top:14px; }}
nav a {{ color:#e6f7eb; font-size:.88rem; text-decoration:none; text-underline-offset:.25em; }}
nav a:hover {{ text-decoration:underline; }}
main {{ padding:28px 0 42px; }}
section {{ background:var(--paper); border:1px solid var(--line); border-radius:18px; margin-bottom:22px; padding:22px; scroll-margin-top:20px; }}
h2 {{ margin:0; font-size:clamp(19px,2vw,25px); line-height:1.25; }}
section p {{ color:var(--muted); margin:8px 0 16px; max-width:96ch; }}
section code {{ background:#edf3ef; color:#1f3b32; padding:1px 5px; border-radius:4px; font-size:.9em; }}
.pair {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; align-items:start; }}
figure {{ margin:0; }}
figcaption {{ display:flex; gap:.6em; align-items:baseline; flex-wrap:wrap; font-weight:650; padding:8px 0; font-size:.88rem; }}
figcaption small {{ color:var(--muted); font-weight:500; }}
.shot {{ display:block; width:100%; padding:0; cursor:zoom-in; border:1px solid var(--line); border-radius:9px; background:#f6f8f6; overflow:hidden; }}
.shot img, dialog img {{ display:block; width:100%; height:auto; }}
button:focus-visible, a:focus-visible {{ outline:3px solid #2b8a70; outline-offset:3px; }}
.scope-note {{ font-size:.88rem; margin-bottom:0; }}
dialog {{ max-width:min(1550px,calc(100vw - 24px)); width:100%; max-height:calc(100dvh - 24px); border:1px solid var(--line); border-radius:12px; padding:0; color:var(--ink); background:#fff; }}
dialog::backdrop {{ background:rgb(15 28 24 / .78); }}
.dialog-bar {{ display:flex; align-items:center; justify-content:space-between; gap:12px; padding:10px 16px; border-bottom:1px solid var(--line); position:sticky; top:0; background:#fff; }}
.dialog-bar button {{ border:1px solid var(--line); border-radius:6px; background:#f5faf7; color:var(--ink); cursor:pointer; font:inherit; padding:4px 13px; }}
@media (max-width:900px) {{
  .container {{ width:calc(100% - 30px); }}
  .hero {{ padding-top:28px; }}
  .source-grid, .pair {{ grid-template-columns:1fr; }}
  section {{ padding:14px; }}
}}
</style>
</head>
<body>
<header>
  <div class="container hero">
    <h1>{render_inline_text(manifest["title"])}</h1>
    <p>{render_inline_text(manifest["summary"])}</p>
    <dl class="source-grid">{_render_source_card(manifest["beforeSource"])}{_render_source_card(manifest["afterSource"])}</dl>
    {scope_html}
    {highlights_html}
    <nav aria-label="对比项目">{nav_links}</nav>
  </div>
</header>
<main class="container">
  {"".join(section_blocks)}
</main>
<dialog aria-labelledby="image-title">
  <div class="dialog-bar"><strong id="image-title">截图</strong><form method="dialog"><button type="submit">关闭</button></form></div>
  <img alt="">
</dialog>
<script>
const dialog = document.querySelector('dialog');
const enlarged = dialog.querySelector('img');
const titleEl = document.querySelector('#image-title');
for (const button of document.querySelectorAll('.shot')) {{
  button.addEventListener('click', () => {{
    const image = button.querySelector('img');
    enlarged.src = image.src;
    enlarged.alt = image.alt;
    titleEl.textContent = image.alt;
    dialog.scrollTop = 0;
    dialog.showModal();
  }});
}}
dialog.addEventListener('click', (event) => {{
  if (event.target === dialog) dialog.close();
}});
</script>
</body>
</html>
"""
    stats = {
        "sections": len(manifest["sections"]),
        "images": len(manifest["sections"]) * 2,
        "bytes": len(html_text.encode("utf-8")),
    }
    return html_text, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build standalone offline comparison HTML from manifest JSON.")
    parser.add_argument("--manifest", required=True, help="Path to manifest JSON file")
    parser.add_argument("--out", help="Output HTML file path (required unless --validate-only)")
    parser.add_argument("--validate-only", action="store_true", help="Validate manifest and images only")
    args = parser.parse_args(argv)

    if not args.validate_only and not args.out:
        parser.error("--out is required unless --validate-only is set")

    manifest_path = Path(args.manifest).expanduser().resolve()
    if not manifest_path.is_file():
        print(f"Error: manifest not found: {manifest_path}", file=sys.stderr)
        return 1

    try:
        raw = json.loads(manifest_path.read_text(encoding="utf-8"))
        if args.validate_only:
            manifest = validate_manifest(raw, manifest_path.parent)
            result = {
                "ok": True,
                "validateOnly": True,
                "sections": len(manifest["sections"]),
                "images": len(manifest["sections"]) * 2,
            }
            print(json.dumps(result, ensure_ascii=False))
            return 0

        html_text, stats = build_html(raw, manifest_path.parent)
        out_path = Path(args.out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html_text, encoding="utf-8")
        result = {"ok": True, "out": str(out_path), **stats}
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (json.JSONDecodeError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
