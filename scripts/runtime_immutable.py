#!/usr/bin/env python3
"""Lock or unlock the deployed DHF hooks and runtime policy files (SHI-634).

These files should change only when the sync promotes a new version. On macOS
the sync sets the user immutable flag (`chflags uchg`) on them when it finishes
and clears it when it starts, so nothing else, including a shell command an
agent runs, can rewrite or delete them in between. The owner can still clear
the flag with `chflags nouchg`.

Never applied to `config.toml`: Codex writes it, and so do the owner's hook
toggles. Symlinked hooks are locked at their destination. Hooks run Python, which writes `__pycache__`; those directories are
left alone. On a platform without `os.chflags` (Linux) every command reports
`unsupported` and changes nothing.

Usage: runtime_immutable.py {lock,unlock,status} --codex-home DIR [--json]
Set DHF_RUNTIME_IMMUTABLE=0 to make lock a no-op (unlock still clears flags).
"""
from __future__ import annotations

import argparse
import json
import os
import stat
import sys
from pathlib import Path

POLICY_FILES = (
    "runtime/tool-policy.json",
    "runtime/harness-scope.json",
    "runtime/harness-guard-targets.json",
    "runtime/hook-registration.json",
    "runtime/action-registry.json",
)
SKIPPED_DIRECTORIES = {"__pycache__"}


def supported() -> bool:
    return hasattr(os, "chflags") and hasattr(stat, "UF_IMMUTABLE")


def targets(home: Path) -> list[Path]:
    """Regular files that are locked: everything under hooks/ except __pycache__, and the policy files.

    A symlinked hooks directory or file is followed: the Guard protects a link
    and its destination alike, and the destination is what runs. config.toml is
    never locked, also when a link resolves to it.
    """
    excluded = {os.path.realpath(home / "config.toml")}
    found: list[Path] = []

    def add(path: Path) -> None:
        real = Path(os.path.realpath(path))
        if real.is_file() and str(real) not in excluded and real not in found:
            found.append(real)

    hooks = home / "hooks"
    if hooks.is_dir():
        for directory, subdirectories, files in os.walk(os.path.realpath(hooks)):
            subdirectories[:] = sorted(name for name in subdirectories if name not in SKIPPED_DIRECTORIES)
            for name in sorted(files):
                add(Path(directory) / name)
    for relative in POLICY_FILES:
        add(home / relative)
    return found


def is_locked(path: Path) -> bool:
    return bool(getattr(os.lstat(path), "st_flags", 0) & getattr(stat, "UF_IMMUTABLE", 0))


def set_locked(path: Path, locked: bool) -> bool:
    """Set or clear the flag; True when the file changed state."""
    flags = getattr(os.lstat(path), "st_flags", 0)
    wanted = flags | stat.UF_IMMUTABLE if locked else flags & ~stat.UF_IMMUTABLE
    if wanted == flags:
        return False
    os.chflags(path, wanted, follow_symlinks=False)
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("lock", "unlock", "status"))
    parser.add_argument("--codex-home", type=Path, default=Path(os.environ.get("CODEX_HOME", "~/.codex")).expanduser())
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    home = args.codex_home.expanduser()
    files = targets(home)
    result: dict[str, object] = {"command": args.command, "codex_home": str(home), "files": len(files)}
    if not supported():
        result["status"] = "unsupported"
    elif args.command == "lock" and os.environ.get("DHF_RUNTIME_IMMUTABLE") == "0":
        result["status"] = "disabled"
    else:
        failed: list[str] = []
        changed = 0
        if args.command != "status":
            for path in files:
                try:
                    changed += set_locked(path, args.command == "lock")
                except OSError as exc:
                    failed.append(f"{path}: {exc.strerror}")
        locked = sum(1 for path in files if is_locked(path))
        result.update({"status": "failed" if failed else "ok", "changed": changed, "locked": locked, "failed": failed})
    if args.json:
        print(json.dumps(result, sort_keys=True))
    else:
        detail = "" if "locked" not in result else f" locked={result['locked']} changed={result['changed']}"
        print(f"runtime immutable {args.command}: {result['status']} files={len(files)}{detail}")
        for line in result.get("failed", []) or []:
            print(f"  failed: {line}", file=sys.stderr)
    return 1 if result["status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
