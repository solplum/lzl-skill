#!/usr/bin/env python3
"""Unit tests for build_compare_html.py."""

from __future__ import annotations

import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "build_compare_html.py"


def make_png(width: int, height: int) -> bytes:
    """Create minimal valid RGBA PNG bytes of given dimensions."""
    raw_scanlines = b"".join(b"\x00" + (b"\x10\x60\x50\xff" * width) for _ in range(height))
    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(raw_scanlines)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def base_manifest(before_img: str, after_img: str) -> dict:
    return {
        "title": "实拍对比报告",
        "capturedAt": "2026-11-23 10:00",
        "beforeSource": {"label": "线上正式版", "lines": ["prod.example.com", "分支 `release_v2026.11.20`"]},
        "afterSource": {"label": "本地改后", "lines": ["localhost:3000", "分支 `release_v2026.11.23`"]},
        "scopeNote": "连接真实数据源验证。",
        "highlights": ["新增 `equal` 比较方式", "展示完整五类 License 配置"],
        "sections": [
            {
                "id": "license-panel",
                "navLabel": "License 详情",
                "title": "License 五类配置解析",
                "description": "测试 `ta-demoyzjq-510` 授权展示效果。",
                "before": {"image": before_img, "subcaption": "线上部署"},
                "after": {"image": after_img, "subcaption": "本地 `a441c30`"},
                "footnote": "核对同一集群序列号。",
            }
        ],
    }


class BuildCompareHtmlTests(unittest.TestCase):
    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_end_to_end_generation_embeds_base64_and_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "01-before.png").write_bytes(make_png(120, 80))
            (root / "01-after.png").write_bytes(make_png(120, 80))
            manifest_path = root / "manifest.json"
            manifest_path.write_text(
                json.dumps(base_manifest("01-before.png", "01-after.png"), ensure_ascii=False),
                encoding="utf-8",
            )
            out_path = root / "out" / "compare.html"

            proc = self._run_cli("--manifest", str(manifest_path), "--out", str(out_path))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            summary = json.loads(proc.stdout)
            self.assertTrue(summary["ok"])
            self.assertEqual(summary["sections"], 1)
            self.assertEqual(summary["images"], 2)

            rendered = out_path.read_text(encoding="utf-8")
            self.assertEqual(rendered.count("data:image/png;base64,"), 2)
            self.assertEqual(rendered.count('width="120" height="80"'), 2)
            self.assertIn('<a href="#license-panel">License 详情</a>', rendered)
            self.assertIn("dialog.showModal()", rendered)
            self.assertIn("核对同一集群序列号。", rendered)
            self.assertIn("新增 <code>equal</code> 比较方式", rendered)

    def test_validate_only_skips_writing_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.png").write_bytes(make_png(16, 16))
            (root / "b.png").write_bytes(make_png(16, 16))
            manifest_path = root / "manifest.json"
            manifest_path.write_text(
                json.dumps(base_manifest("a.png", "b.png"), ensure_ascii=False),
                encoding="utf-8",
            )
            out_path = root / "should-not-exist.html"

            proc = self._run_cli("--manifest", str(manifest_path), "--validate-only")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            summary = json.loads(proc.stdout)
            self.assertTrue(summary["validateOnly"])
            self.assertEqual(summary["images"], 2)
            self.assertFalse(out_path.exists())

    def test_html_escaping_and_inline_code_formatting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.png").write_bytes(make_png(10, 10))
            (root / "b.png").write_bytes(make_png(10, 10))
            data = base_manifest("a.png", "b.png")
            data["title"] = "<script>alert(1)</script> `release_v2026.11.23`"
            data["sections"][0]["description"] = "<b>raw</b> `equal`"
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out_path = root / "safe.html"

            proc = self._run_cli("--manifest", str(manifest_path), "--out", str(out_path))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            rendered = out_path.read_text(encoding="utf-8")
            self.assertNotIn("<script>alert(1)</script>", rendered)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; <code>release_v2026.11.23</code>", rendered)
            self.assertIn("&lt;b&gt;raw&lt;/b&gt; <code>equal</code>", rendered)

    def test_rejects_missing_and_corrupted_images_and_invalid_sections(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            valid_img = root / "ok.png"
            valid_img.write_bytes(make_png(12, 12))
            bad_img = root / "bad.png"
            bad_img.write_bytes(b"not-an-image")

            cases = [
                ("missing", base_manifest("ok.png", "missing.png"), "not found"),
                ("corrupt", base_manifest("ok.png", "bad.png"), "Unsupported or corrupted"),
                ("empty_sections", {**base_manifest("ok.png", "ok.png"), "sections": []}, "non-empty list"),
            ]
            dup_data = base_manifest("ok.png", "ok.png")
            dup_data["sections"].append(dict(dup_data["sections"][0]))
            cases.append(("duplicate_id", dup_data, "Duplicate section id"))

            for name, payload, expected_err in cases:
                with self.subTest(name=name):
                    m = root / f"{name}.json"
                    m.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
                    proc = self._run_cli("--manifest", str(m), "--validate-only")
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertIn(expected_err, proc.stderr)


if __name__ == "__main__":
    unittest.main()
