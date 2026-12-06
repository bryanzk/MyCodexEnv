#!/usr/bin/env python3
"""Validate the calibrated scoring contract of dual-committee-review-loop.

Maintenance check only: run it when SKILL.md, references/claude-cli-protocol.md,
or evals/evals.json of this skill changes. It reads only this skill directory.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DUAL_REQUIRED_TERMS = (
    "review_rubric",
    "acceptance_ledger",
    "blind final review",
    "Do not average",
    "prior rating",
    "new_material_findings",
    "rubric_challenges",
    "residual_risks",
)

PROTOCOL_REQUIRED_TERMS = (
    "Blind final review",
    "prior score",
    "review_rubric_coverage",
    "acceptance_ledger_updates",
    "new_material_findings",
    "rubric_challenges",
    "rating_rationale",
    "residual_risks",
)

DUAL_FORBIDDEN_TERMS = (
    "Codex says no further changes are needed and verification passes",
    "Claude says no further changes are needed and Codex accepts that result",
    "Stop because Codex or Claude explicitly says no further modification is needed",
)

PROTOCOL_FORBIDDEN_TERMS = (
    "Current Codex result:",
    "<Codex committee findings, revisions, and verification evidence>",
)

DUAL_REQUIRED_EVALS = {
    "end-to-end-dual-ledger-score-convergence",
    "blind-final-review-hides-prior-scores",
    "disagreement-no-score-averaging",
}

REQUIRED_EVAL_KEYS = {"id", "category", "name", "prompt", "expected_load", "expected_output", "assertions"}


class ContractError(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractError(message)


def read(path: Path) -> str:
    require(path.is_file(), f"missing {path}")
    return path.read_text(encoding="utf-8")


def check_terms(path: Path, required: tuple[str, ...], forbidden: tuple[str, ...]) -> None:
    text = read(path)
    for term in required:
        require(term in text, f"{path} missing scoring-contract term: {term}")
    for term in forbidden:
        require(term not in text, f"{path} retains obsolete score shortcut: {term}")


def load_eval_ids(path: Path) -> set[str]:
    try:
        data = json.loads(read(path))
    except json.JSONDecodeError as exc:
        raise ContractError(f"{path} is not valid JSON: {exc.msg}") from exc
    evals = data.get("evals") if isinstance(data, dict) else None
    require(isinstance(evals, list) and bool(evals), f"{path} must contain evals")
    ids: list[str] = []
    for case in evals:
        require(isinstance(case, dict), f"{path}: every eval must be an object")
        missing = REQUIRED_EVAL_KEYS - case.keys()
        require(not missing, f"{path}: eval {case.get('id')} missing {sorted(missing)}")
        require(isinstance(case["assertions"], list) and bool(case["assertions"]), f"{path}: {case['id']} needs assertions")
        ids.append(case["id"])
    require(len(ids) == len(set(ids)), f"{path}: eval IDs must be unique")
    return set(ids)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dual-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    root = args.dual_root.resolve()
    try:
        check_terms(root / "SKILL.md", DUAL_REQUIRED_TERMS, DUAL_FORBIDDEN_TERMS)
        check_terms(root / "references" / "claude-cli-protocol.md", PROTOCOL_REQUIRED_TERMS, PROTOCOL_FORBIDDEN_TERMS)
        ids = load_eval_ids(root / "evals" / "evals.json")
        missing = DUAL_REQUIRED_EVALS - ids
        require(not missing, f"dual evals missing {sorted(missing)}")
    except ContractError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(f"PASS: dual calibrated scoring contract; dual_evals={len(ids)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
