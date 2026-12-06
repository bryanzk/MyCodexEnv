#!/usr/bin/env python3
"""Check that every symlinked Claude skill can be read without a prompt.

`Read(~/.claude/skills/**)` does not cover a skill that is a symlink to a
directory elsewhere: Claude Code checks the fully resolved path, and it does
not resolve links in the rule itself. Each such target needs its own
`Read(<target>/**)` allow rule in `~/.claude/settings.json`, which comes from
`claude/settings.managed.json`. A `*` path segment matches one segment, as in
Claude Code (for example a version directory inside an app bundle).
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import sys
from pathlib import Path


def read_prefixes(settings_path: Path, home: Path) -> list[tuple[str, ...]]:
    """Return the path segments of the directories `Read(<dir>/**)` allow rules cover."""
    try:
        settings = json.loads(settings_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    allow = settings.get("permissions", {}).get("allow", [])
    prefixes = []
    for rule in allow:
        if not (isinstance(rule, str) and rule.startswith("Read(") and rule.endswith("/**)")):
            continue
        pattern = rule[len("Read("):-len("/**)")]
        if pattern.startswith("~/"):
            path = home / pattern[2:]
        elif pattern.startswith("//"):
            path = Path(pattern[1:])
        else:
            continue
        prefixes.append(path.parts)
    return prefixes


def covers(prefix: tuple[str, ...], target: Path) -> bool:
    parts = target.parts
    return len(parts) >= len(prefix) and all(
        fnmatch.fnmatchcase(part, pattern) for part, pattern in zip(parts, prefix))


def suggested_rule(target: Path, home: Path) -> str:
    try:
        return f"Read(~/{target.relative_to(home).as_posix()}/**)"
    except ValueError:
        return f"Read(/{target.as_posix()}/**)"


def missing_rules(claude_home: Path, home: Path) -> list[tuple[str, Path, str]]:
    """Return (skill, resolved target, rule to add) for each uncovered skill link."""
    skills = claude_home / "skills"
    if not skills.is_dir():
        return []
    home = Path(os.path.realpath(home))
    prefixes = read_prefixes(claude_home / "settings.json", home)
    missing = []
    for entry in sorted(skills.iterdir()):
        if not entry.is_symlink() or not entry.exists():
            continue  # a broken link is not a skill Claude can load
        target = Path(os.path.realpath(entry))
        if any(covers(prefix, target) for prefix in prefixes):
            continue
        missing.append((entry.name, target, suggested_rule(target, home)))
    return missing


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--claude-home", type=Path, default=Path.home() / ".claude")
    parser.add_argument("--home", type=Path, default=Path.home())
    args = parser.parse_args(argv)
    missing = missing_rules(args.claude_home, args.home)
    for name, target, rule in missing:
        print(
            f"Claude skill {name} links to {target}, and no Read rule covers it. "
            f"Add \"{rule}\" to permissions.allow in claude/settings.managed.json, "
            "then run scripts/sync_claude_home.sh.",
            file=sys.stderr,
        )
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
