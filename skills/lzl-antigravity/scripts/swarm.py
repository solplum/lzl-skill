"""Request worker models in native Swarm and compare them with the visible roster."""
from __future__ import annotations

import re

import agy_cli


DEFAULTS = {
    "routine": ("helium", "high"),
    "complex": ("neon", "xhigh"),
    "verifier": ("carbon", "high"),
    "monitor": ("helium", "high"),
}


def assignments(coordinator: str, overrides: list[str]) -> dict[str, str]:
    levels = {}
    for item in overrides:
        role, _, level = item.partition("=")
        if role not in DEFAULTS or role in levels or level not in agy_cli.EFFORTS:
            raise ValueError(f"Invalid or duplicate --role-effort {item}")
        levels[role] = level
    roles = {"coordinator": coordinator}
    for name, (family, effort) in DEFAULTS.items():
        roles[name] = agy_cli.route("review", family, levels.get(name, effort))
    return roles


def instruction(brief: str, roles: dict[str, str]) -> str:
    monitor = " and monitor (if needed)" if roles["monitor"] == roles["routine"] else ""
    separate = "" if monitor else f"monitor (if needed): {roles['monitor']}. "
    return (
        "Pin each worker's model explicitly when adding it. Use these names and model IDs: "
        f"routine or routine-* (lookup, routine edits){monitor}: {roles['routine']}. "
        f"complex or complex-* (core implementation, complex refactoring or analysis): {roles['complex']}. "
        f"verifier (independently recheck each finding and its impact): {roles['verifier']}. "
        f"{separate}Only create roles with work. Do not substitute models. Report unavailable assignments and stop. "
        "Task: " + brief
    )


def roster(screen: str, roles: dict[str, str]) -> dict:
    """Use only the roster, never model names in posts, replies or the task text."""
    header = re.search(r"^Roster · (.+)$", screen, re.M)
    if not header or not screen.startswith("Swarm board "):
        return {}
    shared = re.search(r"all on (Gemini [\w-]+ \([\w ]+\))", header[1])
    rows = screen[header.end():].partition("\nPosts ·")[0]
    result = {}
    for row in rows.splitlines():
        member = re.match(r"^\s*(?:>\s*)?🐝\s+@?([\w-]+)\s+(.*)$", row)
        if not member:
            continue
        name, details = member.groups()
        label = shared[1] if shared else details.split("  ", 1)[0].strip()
        actual = re.fullmatch(r"Gemini ([\w-]+) \(([\w ]+)\)", label)
        family = actual[1] if actual else None
        effort = actual[2].lower().replace(" ", "") if actual else None
        if effort in ("extra", "extrahigh"):
            effort = "xhigh"
        role = name.split("-")[0] if name.startswith(("routine-", "complex-")) else name
        expected = roles.get(role)
        check = "unverified"
        if expected and family and effort in agy_cli.EFFORTS:
            check = "match" if agy_cli.SUPPORTED.get((family.lower(), effort)) == expected else "mismatch"
        result[name] = {"model": family, "effort": effort, "expected": expected, "check": check}
    return result
