#!/usr/bin/env python3
"""SessionStart check: does config.toml still register the DHF hooks the sync deployed?

The Guard blocks structured edits of config.toml, but Codex itself and the
owner's hook toggles write that file, so it cannot be made read-only. This hook
only detects: at session start it compares the managed hook commands registered
in `~/.codex/config.toml` with `~/.codex/runtime/hook-registration.json`, which
the sync deploys from the repository. A difference is reported to the session
and recorded in `~/.codex/harness/registration-check.json`; nothing is blocked
or repaired. Hooks the owner turned off in `[hooks.state]` are still registered
and do not count as a difference.

The parsing below is also the implementation behind scripts/hook_registration.py.
Python 3.9 standard library only; the check prints nothing when registration
matches.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

MANAGED_HOOK_DIR = "/.codex/hooks/"
EXPECTED_NAME = "hook-registration.json"
RECEIPT_NAME = "registration-check.json"
_EVENT_HEADER = re.compile(r"^\[\[hooks\.([A-Za-z]+)\]\]\s*(?:#.*)?$")
_HOOK_HEADER = re.compile(r"^\[\[hooks\.([A-Za-z]+)\.hooks\]\]\s*(?:#.*)?$")
_COMMAND = re.compile(r'^command\s*=\s*("(?:[^"\\]|\\.)*")\s*(?:#.*)?$')


def hook_commands(config_text: str) -> dict:
    """Return event -> groups -> commands in file order."""
    events: dict = {}
    current = None
    for raw in config_text.splitlines():
        line = raw.strip()
        event = _EVENT_HEADER.match(line)
        if event:
            events.setdefault(event.group(1), []).append([])
            current = None
            continue
        hook = _HOOK_HEADER.match(line)
        if hook:
            groups = events.setdefault(hook.group(1), [])
            if not groups:
                groups.append([])
            current = groups[-1]
            continue
        if line.startswith("["):
            current = None
            continue
        if current is not None:
            command = _COMMAND.match(line)
            if command:
                current.append(json.loads(command.group(1)))
    return events


def is_managed(command: str) -> bool:
    return MANAGED_HOOK_DIR in command


def managed_commands(events: dict) -> dict:
    """Flatten to event -> managed commands, dropping events with none."""
    managed = {}
    for event, groups in events.items():
        commands = [command for group in groups for command in group if is_managed(command)]
        if commands:
            managed[event] = commands
    return managed


def compare(expected: dict, actual: dict) -> dict:
    """Commands missing from the runtime registration, and managed commands it adds."""
    missing = {}
    unexpected = {}
    for event in sorted(set(expected) | set(actual)):
        want = list(expected.get(event, []))
        have = list(actual.get(event, []))
        lost = [command for command in want if command not in have]
        extra = [command for command in have if command not in want]
        if lost:
            missing[event] = lost
        if extra:
            unexpected[event] = extra
        if not lost and not extra and want != have:
            unexpected.setdefault(event, []).append("order changed")
    return {"missing": missing, "unexpected": unexpected}


def codex_home() -> str:
    return os.path.expanduser(os.environ.get("CODEX_HOME") or os.path.join("~", ".codex"))


def check(home: str) -> dict:
    """Return the check result; never raises for missing or unreadable files."""
    try:
        with open(os.path.join(home, "runtime", EXPECTED_NAME), encoding="utf-8") as handle:
            document = json.load(handle)
        expected = document["managed"]
        if not isinstance(expected, dict):
            raise ValueError("managed must be an object")
    except FileNotFoundError:
        return {"status": "no_expectation"}
    except (OSError, ValueError, KeyError, TypeError):
        return {"status": "expectation_unreadable"}
    try:
        with open(os.path.join(home, "config.toml"), encoding="utf-8") as handle:
            actual = managed_commands(hook_commands(handle.read()))
    except FileNotFoundError:
        return {"status": "config_missing", "missing": expected, "unexpected": {}}
    except (OSError, UnicodeDecodeError):
        return {"status": "config_unreadable"}
    difference = compare(expected, actual)
    status = "mismatch" if difference["missing"] or difference["unexpected"] else "match"
    return {"status": status, **difference}


def _write_receipt(home: str, result: dict) -> None:
    directory = os.path.join(home, "harness")
    if not os.path.isdir(directory):
        return
    local = time.localtime()
    offset = time.strftime("%z", local) or "+0000"
    receipt = dict(result, schema_version=1, checked_at=time.strftime("%Y-%m-%dT%H:%M:%S", local) + offset[:3] + ":" + offset[3:])
    temporary = os.path.join(directory, ".%s.%d" % (RECEIPT_NAME, os.getpid()))
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(receipt, handle, ensure_ascii=False, sort_keys=True)
            handle.write("\n")
        os.replace(temporary, os.path.join(directory, RECEIPT_NAME))
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def render(result: dict) -> str:
    lines = [
        "DHF hook registration check: ~/.codex/config.toml does not register the hooks the last sync deployed.",
        "Tell the owner in your first reply. Do not edit config.toml; the owner repairs it by running the sync.",
    ]
    if result.get("status") == "config_missing":
        lines.append("- config.toml is missing.")
    for event, commands in sorted(result.get("missing", {}).items()):
        lines.append(f"- missing on {event}: " + ", ".join(commands))
    for event, commands in sorted(result.get("unexpected", {}).items()):
        lines.append(f"- not deployed by the sync, on {event}: " + ", ".join(commands))
    return "\n".join(lines)


def main() -> int:
    try:
        sys.stdin.read()
    except OSError:
        pass
    home = codex_home()
    try:
        result = check(home)
    except Exception:
        result = {"status": "error"}
    try:
        _write_receipt(home, result)
    except Exception:
        pass
    if result.get("status") in {"mismatch", "config_missing"}:
        response = {
            "continue": True,
            "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": render(result)},
        }
        json.dump(response, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
