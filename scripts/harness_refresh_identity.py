#!/usr/bin/env python3
"""The digest of the managed source, and the owner's approval of it.

`sync_codex_home.sh` installs the tracked files under `codex/` only when their
digest is in `runtime-approvals/approved-source-digests.txt`. This helper
computes the digest (`source_digest`, which the sync script loads), reports
whether it is approved (`status`), and writes the approval line (`refresh`).

There is one layer, A. Layers B, C and D checked the fixtures of the DHF
simplification corpus and were retired with it (SHI-689).
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APPROVALS = Path("runtime-approvals/approved-source-digests.txt")


def source_digest(root: Path) -> str:
    digest = hashlib.sha256()
    tracked = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--", "codex/"],
        capture_output=True,
        check=False,
    )
    if tracked.returncode != 0:
        raise RuntimeError("tracked source enumeration failed")
    for relative in sorted(part for part in tracked.stdout.split(b"\0") if part):
        path = root / os.fsdecode(relative)
        content = os.fsencode(os.readlink(path)) if path.is_symlink() else path.read_bytes()
        digest.update(relative + b"\0" + str(len(content)).encode("ascii") + b"\0" + content)
    return digest.hexdigest()


def status(root: Path = ROOT) -> tuple[list[str], bool]:
    expected = source_digest(root)
    approval_text = (root / APPROVALS).read_text(encoding="utf-8")
    approved = re.findall(r"^sha256:([0-9a-f]{64})  .+$", approval_text, re.MULTILINE)
    fresh = expected in approved
    current = expected if fresh else (approved[-1] if approved else "absent")
    return [f"A current=sha256:{current} expected=sha256:{expected} state={'fresh' if fresh else 'stale'}"], fresh


def refresh(root: Path, message: str, *, approve: bool) -> None:
    """Print the approval line of the current digest; with `approve`, add it to the approval list."""
    if not message.strip() or "\n" in message or "\r" in message:
        raise ValueError("--message must be one line of text")
    digest = source_digest(root)
    approval = f"sha256:{digest}  {message}"
    print(approval)
    if not approve:
        return
    path = root / APPROVALS
    lines = path.read_text(encoding="utf-8").splitlines()
    if not any(line.startswith(f"sha256:{digest}  ") for line in lines):
        path.write_text("\n".join([*lines, approval]) + "\n", encoding="utf-8")
    _, fresh = status(root)
    if not fresh:
        raise RuntimeError("approval layer verification failed")


def main() -> int:
    parser = argparse.ArgumentParser(description="Report and approve the digest of the managed source under codex/.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status", help="exit 0 when the current digest is in the approval list")
    refresh_parser = subparsers.add_parser(
        "refresh", help="print the approval line of the current digest; --approve adds it to the approval list"
    )
    refresh_parser.add_argument("--message", required=True, help="one line that says what this digest approves")
    refresh_parser.add_argument("--approve", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "status":
            rows, fresh = status()
            print("\n".join(rows))
            return 0 if fresh else 1
        refresh(ROOT, args.message, approve=args.approve)
        return 0
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
