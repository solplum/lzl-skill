#!/usr/bin/env python3
"""Verify or re-sync mirrored skills in lzl-skill against skills-manifest.json."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "skills-manifest.json"
SKILLS_DIR = ROOT / "skills"


def load_manifest() -> list[dict]:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    skills = data.get("skills")
    if not isinstance(skills, list) or not skills:
        raise ValueError("skills-manifest.json must contain a non-empty 'skills' list")
    return skills


def check_integrity(skills: list[dict]) -> int:
    errors: list[str] = []
    manifest_names = {entry["name"] for entry in skills}
    actual_names = {p.name for p in SKILLS_DIR.iterdir() if p.is_dir() and not p.name.startswith(".")}

    missing_dirs = sorted(manifest_names - actual_names)
    extra_dirs = sorted(actual_names - manifest_names)
    if missing_dirs:
        errors.append(f"Missing skill directories: {missing_dirs}")
    if extra_dirs:
        errors.append(f"Unlisted skill directories in skills/: {extra_dirs}")

    for entry in skills:
        name = entry["name"]
        skill_dir = SKILLS_DIR / name
        if not (skill_dir / "SKILL.md").is_file():
            errors.append(f"{name}: missing SKILL.md")
        if (skill_dir / ".git").exists():
            errors.append(f"{name}: nested .git directory must not exist")

    if errors:
        for err in errors:
            print(f"[ERROR] {err}", file=sys.stderr)
        return 1

    print(f"[OK] Verified {len(skills)} skills in {SKILLS_DIR}")
    return 0


def sync_from_upstreams(skills: list[dict], only_repo: str | None = None) -> int:
    upstreams: dict[str, list[dict]] = {}
    for entry in skills:
        src = entry["source"]
        if src == "self":
            continue
        if only_repo and src != only_repo and src != f"solplum/{only_repo}":
            continue
        upstreams.setdefault(src, []).append(entry)

    if not upstreams:
        print("No matching upstream repositories to sync.")
        return 0

    with tempfile.TemporaryDirectory(prefix="lzl-skill-sync-") as tmp:
        tmp_path = Path(tmp)
        for repo, entries in upstreams.items():
            clone_dir = tmp_path / repo.replace("/", "__")
            url = f"https://github.com/{repo}.git"
            print(f"Cloning {url}...")
            subprocess.run(
                ["git", "clone", "--depth", "1", url, str(clone_dir)],
                check=True,
            )
            for entry in entries:
                src_dir = clone_dir if entry["subpath"] == "." else clone_dir / entry["subpath"]
                if not src_dir.is_dir():
                    raise FileNotFoundError(f"Missing upstream subpath: {repo}/{entry['subpath']}")
                dest_dir = SKILLS_DIR / entry["name"]
                if dest_dir.exists():
                    shutil.rmtree(dest_dir)
                shutil.copytree(
                    src_dir,
                    dest_dir,
                    ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".DS_Store"),
                )
                print(f"  Synced {entry['name']} <- {repo}/{entry['subpath']}")
    return check_integrity(skills)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check or sync mirrored skills in lzl-skill.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="Verify manifest and skill directory integrity")
    group.add_argument("--sync", action="store_true", help="Re-sync upstream skills from GitHub")
    parser.add_argument("--repo", help="Optional upstream repo filter when using --sync")
    args = parser.parse_args()

    skills = load_manifest()
    if args.check:
        return check_integrity(skills)
    return sync_from_upstreams(skills, only_repo=args.repo)


if __name__ == "__main__":
    raise SystemExit(main())
