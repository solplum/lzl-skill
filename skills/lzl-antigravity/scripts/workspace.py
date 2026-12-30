"""Stage explicit read inputs or collect edits from a detached Git worktree."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import shutil
import subprocess


def git(cwd: Path, *args: str, index: Path | None = None) -> bytes:
    env = os.environ.copy()
    if index:
        env["GIT_INDEX_FILE"] = str(index)
    result = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip() or f"git {args[0]} failed")
    return result.stdout


def relative_file(root: Path, name: str) -> str:
    path = Path(name)
    if not path.name or path.is_absolute() or ".." in path.parts or ".git" in path.parts:
        raise ValueError(f"Expected a relative file path inside the workspace: {name}")
    target = root / path
    if target.resolve() != target or (target.exists() and not target.is_file()):
        raise ValueError(f"Expected a regular file without symlinks: {name}")
    return path.as_posix()


def read_inputs(root: Path, names: list[str], diff: bool, base: str | None) -> tuple[list[str], bytes]:
    files = [relative_file(root, name) for name in names]
    for name in files:
        if not (root / name).is_file():
            raise ValueError(f"Input file does not exist: {name}")
    patch = b""
    if diff or base is not None:
        if "changes.diff" in files:
            raise ValueError("changes.diff is reserved for generated Git diffs")
        if base is not None and (not base or base.startswith("-")):
            raise ValueError("Invalid Git comparison base")
        patch = git(root, "diff", "--relative", "--no-ext-diff", "--no-textconv", "--no-color", base or "HEAD", "--", ".")
        if not patch:
            raise ValueError("No tracked differences. Include untracked inputs explicitly with --file.")
    return files, patch


def snapshot(root: Path, dest: Path, files: list[str], patch: bytes) -> None:
    dest.mkdir()
    for name in files:
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, target)
    if patch:
        (dest / "changes.diff").write_bytes(patch)


def fingerprints(directory: Path) -> dict[str, str]:
    result = {}
    for path in directory.rglob("*"):
        if path.is_symlink():
            raise ValueError("Unexpected symlink in read-only inputs")
        if path.is_file():
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            result[path.relative_to(directory).as_posix()] = digest.hexdigest()
    return result


def write_base(root: Path, from_head: bool) -> str:
    top = git(root, "rev-parse", "--show-toplevel").decode().strip()
    if Path(top).resolve() != root:
        raise ValueError("For write tasks set --cwd to the repository root")
    if not from_head and git(root, "status", "--porcelain"):
        raise ValueError("Uncommitted changes will not be in the worktree. Use --from-head only if independent.")
    return git(root, "rev-parse", "--verify", "HEAD").decode().strip()


def collect_changes(directory: Path, base: str, out: Path, allowed: list[str]) -> dict:
    # A private index includes new files in the patch without staging the user's work.
    index = out / "review.index"
    git(directory, "read-tree", base, index=index)
    git(directory, "add", "-A", "--", ".", index=index)
    common = ("diff", "--cached", "--no-renames", "--no-ext-diff", "--no-textconv", "--no-color")
    raw = git(directory, *common, "--name-only", "-z", base, "--", index=index)
    names = [os.fsdecode(item) for item in raw.split(b"\0") if item]
    patch = out / "changes.patch"
    patch.write_bytes(git(directory, *common, "--binary", base, "--", index=index))
    index.unlink()
    return {"changed_files": names, "outside_scope": sorted(set(names) - set(allowed)),
            "patch_file": str(patch), "head_changed": git(directory, "rev-parse", "HEAD").decode().strip() != base}
