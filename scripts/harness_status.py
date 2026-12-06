#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

EVIDENCE_SOURCE_FLAGS = {"--evidence-dir", "--host", "--codex-home"}


def run_legacy(mode: str, argv: Sequence[str] | None = None) -> int:
    """Route one read-only status mode through its compatibility CLI."""
    forwarded = list(argv) if argv is not None else None
    if mode in {"recover", "evidence"} and forwarded is not None and not any(
        arg.split("=", 1)[0] in EVIDENCE_SOURCE_FLAGS for arg in forwarded
    ):
        # This entry point serves Codex: without an evidence source it reads
        # the Codex evidence directory, as before the helpers took --host.
        forwarded = ["--host", "codex-cli", *forwarded]
    if mode == "recover":
        from harness_recover import main as legacy_main
    elif mode == "runtime":
        from harness_status_runtime import main as legacy_main
    elif mode == "evidence":
        from harness_report import main as legacy_main
    elif mode == "conformance":
        from dhf_conformance import main as conformance_main

        return conformance_main(["doctor", *(forwarded or [])])
    else:
        raise ValueError(f"unknown status mode: {mode}")
    return legacy_main(forwarded)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Query Harness Runtime status through one read-only entry point.")
    parser.add_argument("command", choices=["status"])
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--runtime", action="store_true", help="Show observable Codex runtime configuration.")
    modes.add_argument("--evidence", action="store_true", help="Summarize local harness evidence.")
    modes.add_argument(
        "--conformance",
        action="store_true",
        help="Show each DHF function on this host: status, mechanism, and probe evidence age.",
    )
    raw = list(sys.argv[1:] if argv is None else argv)
    if not raw or raw[0] != "status":
        # Lets argparse print help or its own error. If the arguments still
        # parse, "status" was given after a flag: refuse rather than exit 0
        # having printed nothing.
        parser.parse_args(raw)
        parser.error('"status" must be the first argument, e.g. harness_status.py status --runtime')

    forwarded = raw[1:]
    runtime_count = forwarded.count("--runtime")
    evidence_count = forwarded.count("--evidence")
    conformance_count = forwarded.count("--conformance")
    if runtime_count + evidence_count + conformance_count > 1:
        parser.error("--runtime, --evidence, and --conformance are mutually exclusive")
    if conformance_count:
        forwarded.remove("--conformance")
        return run_legacy("conformance", forwarded)
    if runtime_count:
        forwarded.remove("--runtime")
        return run_legacy("runtime", forwarded)
    if evidence_count:
        forwarded.remove("--evidence")
        return run_legacy("evidence", forwarded)
    return run_legacy("recover", forwarded)


if __name__ == "__main__":
    raise SystemExit(main())
