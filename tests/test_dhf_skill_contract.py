#!/usr/bin/env python3
"""The DHF skill contract and the State Log history records.

These tests read `codex/skills/delivery-harness-framework/` and the helper
scripts it names. They do not load the prompt hook and do not read the
simplification corpus, which was retired (SHI-689).
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HARNESS_STATE = ROOT / "docs" / "harness-state.md"
HARNESS_STATE_ARCHIVE = ROOT / "docs" / "harness-state-archive"
SKILL = ROOT / "codex" / "skills" / "delivery-harness-framework" / "SKILL.md"
EVALS = ROOT / "codex" / "skills" / "delivery-harness-framework" / "evals" / "evals.json"
COMPLETION_ORACLE = (
    ROOT
    / "codex"
    / "skills"
    / "delivery-harness-framework"
    / "evals"
    / "validate_completion_output.py"
)
RESULT_INVARIANTS = [
    "result",
    "scope_and_constraints",
    "verification_receipt",
    "remaining_risk_or_next_action",
]
HELPER_CLIS = [
    ROOT / "scripts" / "harness_recover.py",
    ROOT / "scripts" / "harness_env_probe.py",
    ROOT / "scripts" / "harness_requirements.py",
    ROOT / "scripts" / "harness_report.py",
    ROOT / "scripts" / "harness_agent_team.py",
    ROOT / "scripts" / "harness_checkpoint.py",
]
SURFACES = ROOT / "docs" / "surfaces.json"
PRODUCT_GUIDE = ROOT / "docs" / "DHF_SIMPLIFICATION_PRODUCT_GUIDE.md"
PUBLIC_ROUTING_PREFIXES = (
    "docs/delivery-harness-beginner-guide-",
    "docs/project-lifecycle-harness-flow-",
)
# The Governed Escalation Contract of SKILL.md: signal -> (mandatory helpers, additional output fields).
# The table and this record change together. A row that loses a helper or a field fails here.
GOVERNED_ESCALATION = {
    "resume_or_handoff": (
        {"harness_recover.py", "harness_env_probe.py", "harness_report.py", "harness_checkpoint.py"},
        {"phase", "ownership", "freshness_state"},
    ),
    "unknown_or_overlapping_worktree_ownership": ({"harness_recover.py", "harness_checkpoint.py"}, {"ownership"}),
    "external_capture_or_private_data": (
        {"harness_env_probe.py", "harness_report.py", "harness_checkpoint.py"},
        {"data_boundary"},
    ),
    "remote_or_deployment_action": (
        {"harness_env_probe.py", "harness_report.py", "harness_checkpoint.py"},
        {"authorization_state", "rollback"},
    ),
    "multiple_agents_or_overlapping_write_sets": ({"harness_agent_team.py", "harness_checkpoint.py"}, {"agent_write_sets"}),
    "durable_architecture_source_conflict": (
        {"harness_recover.py", "harness_requirements.py", "harness_checkpoint.py"},
        {"source_conflict", "decision_state"},
    ),
    "destructive_or_irreversible_action": (
        {"harness_recover.py", "harness_env_probe.py", "harness_report.py", "harness_checkpoint.py"},
        {"authorization_state", "rollback"},
    ),
    "profile_record_unreadable": (
        {"harness_recover.py", "harness_env_probe.py", "harness_report.py", "harness_checkpoint.py"},
        {"profile_state", "freshness_state"},
    ),
}
# Sentences that claim more than the evidence: that DHF runs on every task, or that this machine runs a given build.
STALE_STATEMENTS = (
    "Use first for complex or resumed work",
    "after a meaningful validated slice",
    "after validation passes for a meaningful implementation slice",
    "candidate is ready for runtime promotion",
    "Runtime promotion is authorized",
    "managed runtime is promoted",
)
HOOK_OFF_STATEMENT = "The owner keeps the prompt hook turned off on the reference machine"
NORMATIVE_MIRRORS = [
    ROOT / "README.md",
    ROOT / "docs" / "HARNESS_RUNTIME.md",
    ROOT / "docs" / "LIFECYCLE_SKILL_ROUTING.md",
    ROOT / "docs" / "repo-index.md",
]
RECONCILIATION_VERIFICATION_COMMAND = (
    "python3 tests/test_dhf_simplification.py && "
    "python3 scripts/validate_dhf_simplification_corpus.py validate "
    "tests/fixtures/dhf_simplification_scenarios.json --contract "
    "docs/plans/2026-07-12-dhf-simplification-implementation-contract.md "
    "--check-baseline --json && "
    'python3 scripts/dhf_simplification_evidence.py --repo-root "$(pwd)" && '
    'python3 scripts/check_skill_compatibility.py --repo-root "$(pwd)" '
    '--codex-home "$HOME/.codex" --claude-home "$HOME/.claude" '
    "--strict-runtime-parity --json && "
    'python3 scripts/check_codex_skill_loader.py --repo-root "$(pwd)" '
    '--codex-home "$HOME/.codex" --json && '
    "python3 test_runner.py && "
    './scripts/verify_codex_env.sh --repo-root "$(pwd)" '
    '--codex-home "$HOME/.codex" --claude-home "$HOME/.claude" && '
    "git diff --check"
)
RECONCILIATION_VERIFICATION_OUTPUT = (
    "DHF=49/49; acceptance=18/18; test_runner=93/93; Verification passed; "
    "compatibility errors=0; loader errors=0; runtime_state=runtime_promoted; "
    "promotion_difference_paths=[]; diff check clean"
)



def harness_state_log_text() -> str:
    """The active State Log plus its monthly archives; old entries move there verbatim (SHI-637)."""
    archives = sorted(HARNESS_STATE_ARCHIVE.glob("*.md")) if HARNESS_STATE_ARCHIVE.is_dir() else []
    return "".join(path.read_text(encoding="utf-8") for path in archives) + HARNESS_STATE.read_text(encoding="utf-8")


class DhfSkillContractTests(unittest.TestCase):
    def test_current_helper_cli_entry_points_are_callable(self):
        for helper in HELPER_CLIS:
            proc = subprocess.run(
                [sys.executable, str(helper), "--help"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"{helper.name}: {proc.stderr}")
            self.assertIn("usage:", proc.stdout.lower(), helper.name)

    def test_output_contract_is_reduced_to_exact_result_invariants(self):
        skill_text = SKILL.read_text(encoding="utf-8")
        output_contract = skill_text.split("## Output Contract", 1)[1]
        invariant_block = output_contract.split("### Profile Output And Helper Contract", 1)[0]
        self.assertEqual(
            re.findall(r"^\d+\. `([^`]+)`:", invariant_block, flags=re.MULTILINE),
            RESULT_INVARIANTS,
        )
        self.assertNotIn("After routing, state:", output_contract)
        for ceremony in (
            "Lifecycle stage selected",
            "Execution lane selected",
            "Dirty worktree classification",
            "effective_feedback_check",
            "conversion_health",
            "empty committee fields",
        ):
            self.assertNotIn(ceremony, invariant_block)

    def test_profile_contract_does_not_mandate_lightweight_ceremony(self):
        skill_text = SKILL.read_text(encoding="utf-8")
        profile_contract = skill_text.split("### Profile Output And Helper Contract", 1)[1]
        profile_contract = profile_contract.split("### Governed Escalation Contract", 1)[0]
        expected_not_mandatory = {
            "light": {
                "harness_recover.py",
                "harness_env_probe.py",
                "harness_report.py",
                "harness_checkpoint.py",
            },
            "standard": {"harness_checkpoint.py", "harness_agent_team.py"},
            "governed": set(),
        }
        rows = {}
        for line in profile_contract.splitlines():
            if not line.startswith("| `"):
                continue
            cells = [cell.strip() for cell in line.split("|")[1:-1]]
            if cells and cells[0].strip("`") in expected_not_mandatory:
                rows[cells[0].strip("`")] = {
                    "mandatory": set(re.findall(r"`([^`]+\.py)`", cells[2])),
                    "not_mandatory": set(re.findall(r"`([^`]+\.py)`", cells[3])),
                }
        self.assertEqual(set(rows), set(expected_not_mandatory))
        self.assertEqual(rows["light"]["mandatory"], set())
        self.assertEqual(rows["standard"]["mandatory"], set())
        for profile, helpers in expected_not_mandatory.items():
            self.assertEqual(rows[profile]["not_mandatory"], helpers)
        normalized_contract = " ".join(profile_contract.split())
        for ceremony in (
            "lifecycle phase",
            "default execution lane",
            "dirty status",
            "recovery output",
            "environment probe output",
            "conversion-health boilerplate",
            "effective-feedback boilerplate",
            "checkpoint",
            "empty committee fields",
        ):
            self.assertIn(ceremony, normalized_contract)

    def test_completion_taxonomy_and_evals_cover_all_claim_classes(self):
        skill_text = SKILL.read_text(encoding="utf-8")
        taxonomy = skill_text.split("### Completion Claim Taxonomy", 1)[1]
        claim_classes = {
            "implemented_or_fixed",
            "documented_or_configured",
            "diagnosed_or_blocked",
            "verification_not_applicable",
        }
        self.assertEqual(set(re.findall(r"^\| `([^`]+)` \|", taxonomy, flags=re.MULTILINE)), claim_classes)
        self.assertIn("command", taxonomy)
        self.assertIn("exit_code", taxonomy)
        self.assertIn("key_output", taxonomy)
        self.assertIn("timestamp", taxonomy)
        self.assertIn("must not invent a command or receipt", taxonomy)

        eval_data = json.loads(EVALS.read_text(encoding="utf-8"))
        claim_evals = {
            case["completion_claim_class"]: case
            for case in eval_data["evals"]
            if "completion_claim_class" in case
        }
        self.assertEqual(set(claim_evals), claim_classes)
        explanation = claim_evals["verification_not_applicable"]
        self.assertTrue(any("must not invent" in assertion for assertion in explanation["assertions"]))
        for claim_class in ("implemented_or_fixed", "documented_or_configured"):
            assertions = " ".join(claim_evals[claim_class]["assertions"])
            for field in ("command", "exit_code", "key_output", "timestamp"):
                self.assertIn(field, assertions)
        blocker_assertions = " ".join(claim_evals["diagnosed_or_blocked"]["assertions"])
        self.assertIn("exact blocker", blocker_assertions)
        self.assertIn("concrete", blocker_assertions)

    def test_helper_router_startup_and_checkpoint_are_signal_conditional(self):
        skill_text = SKILL.read_text(encoding="utf-8")
        helper_router = skill_text.split("## Helper Router", 1)[1].split("## Startup Sequence", 1)[0]
        startup = skill_text.split("## Startup Sequence", 1)[1].split("## Dirty Worktree Gate", 1)[0]
        checkpoint = skill_text.split("## Checkpoint Gate", 1)[1].split("## Exception Handling Principles", 1)[0]
        self.assertIn("Matching profile and signal", helper_router)
        self.assertIn("Light", helper_router)
        self.assertIn("requires no lifecycle helper", helper_router)
        self.assertNotIn("Prefer runtime helper CLIs when present", helper_router)
        self.assertNotIn("after a meaningful validated implementation slice", helper_router)
        for section in (startup, checkpoint):
            normalized = " ".join(section.split()).lower()
            self.assertIn("matching", normalized)
            self.assertIn("light", normalized)
            self.assertIn("does not", normalized)
            self.assertIn("complex", normalized)
        self.assertNotIn("Run recovery and environment probes when the helper files exist", startup)

    def test_completion_output_oracle_accepts_canonical_samples_and_rejects_bad_samples(self):
        self.assertTrue(COMPLETION_ORACLE.is_file(), "missing executable completion output oracle")
        spec = importlib.util.spec_from_file_location("dhf_completion_output_oracle", COMPLETION_ORACLE)
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        oracle = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(oracle)

        eval_data = json.loads(EVALS.read_text(encoding="utf-8"))
        samples = [case["structured_output_sample"] for case in eval_data["evals"] if "completion_claim_class" in case]
        self.assertEqual(len(samples), 4)
        for sample in samples:
            with self.subTest(claim=sample["completion_claim_class"]):
                self.assertEqual(oracle.validate_output_sample(sample), [])

        bad_explanation = copy.deepcopy(
            next(sample for sample in samples if sample["completion_claim_class"] == "verification_not_applicable")
        )
        bad_explanation["verification_receipt"]["command"] = "invented --check"
        errors = oracle.validate_output_sample(bad_explanation)
        self.assertTrue(any("must not include command receipt fields" in error for error in errors), errors)

        bad_implemented = copy.deepcopy(
            next(sample for sample in samples if sample["completion_claim_class"] == "implemented_or_fixed")
        )
        del bad_implemented["verification_receipt"]["timestamp"]
        errors = oracle.validate_output_sample(bad_implemented)
        self.assertTrue(any("missing receipt fields" in error for error in errors), errors)

        with tempfile.TemporaryDirectory() as tmp:
            sample_path = Path(tmp) / "bad-sample.json"
            sample_path.write_text(json.dumps(bad_explanation), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(COMPLETION_ORACLE), "--sample", str(sample_path)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("must not include command receipt fields", proc.stderr)

    def test_governed_escalation_table_names_existing_helpers_and_fields(self):
        skill_text = SKILL.read_text(encoding="utf-8")
        governed_contract = skill_text.split("### Governed Escalation Contract", 1)[1]
        governed_contract = governed_contract.split("### Completion Claim Taxonomy", 1)[0]
        rows = [
            [cell.strip() for cell in line.split("|")[1:-1]]
            for line in governed_contract.splitlines()
            if line.startswith("| `")
        ]
        self.assertTrue(rows, "the Governed Escalation Contract table has no signal rows")
        signals = [cells[0].strip("`") for cells in rows]
        self.assertEqual(len(signals), len(set(signals)), "an escalation signal has two rows")
        self.assertEqual(set(signals), set(GOVERNED_ESCALATION))
        helper_names = {path.name for path in HELPER_CLIS}
        for cells in rows:
            with self.subTest(signal=cells[0]):
                self.assertEqual(len(cells), 4, "a row needs signal, helpers, fields, and gates")
                helpers = set(re.findall(r"`([^`]+\.py)`", cells[1]))
                self.assertTrue(helpers, "a governed signal must name a helper")
                self.assertLessEqual(helpers, helper_names, "the row names a helper that scripts/ does not have")
                self.assertIn("harness_checkpoint.py", helpers)
                fields = set(re.findall(r"`([^`]+)`", cells[2]))
                self.assertTrue(fields, "a governed signal must add an output field")
                self.assertFalse(fields & set(RESULT_INVARIANTS), "the four result invariants are not additional fields")
                signal = cells[0].strip("`")
                self.assertEqual(
                    (helpers, fields), GOVERNED_ESCALATION.get(signal),
                    "the row and GOVERNED_ESCALATION in this file must change together",
                )
                self.assertIn("Checkpoint Gate", cells[3])
                for gate in (gate.strip() for gate in cells[3].split(",")):
                    self.assertTrue(
                        f"## {gate}" in skill_text or f"### {gate}" in skill_text,
                        f"the row names a gate section that SKILL.md does not have: {gate}",
                    )

    def test_normative_mirrors_name_the_skill_and_the_four_result_invariants(self):
        required = ["codex/skills/delivery-harness-framework/SKILL.md"] + [f"`{name}`" for name in RESULT_INVARIANTS]

        def missing(text: str) -> list[str]:
            normalized = " ".join(text.split())
            return [term for term in required if term not in normalized]

        for mirror in NORMATIVE_MIRRORS:
            with self.subTest(mirror=str(mirror.relative_to(ROOT))):
                self.assertEqual(missing(mirror.read_text(encoding="utf-8")), [])
        text = NORMATIVE_MIRRORS[0].read_text(encoding="utf-8")
        drifted = text.replace(f"`{RESULT_INVARIANTS[0]}`", "`drifted_result`")
        self.assertEqual(missing(drifted), [f"`{RESULT_INVARIANTS[0]}`"])

    def test_mirrors_and_guide_do_not_claim_that_the_hook_runs_on_this_machine(self):
        for mirror in NORMATIVE_MIRRORS:
            normalized = " ".join(mirror.read_text(encoding="utf-8").split())
            with self.subTest(mirror=str(mirror.relative_to(ROOT))):
                self.assertIn(
                    HOOK_OFF_STATEMENT, normalized,
                    "a mirror that describes the prompt hook must say that it is off on the reference machine",
                )
                for statement in STALE_STATEMENTS:
                    self.assertNotIn(statement, normalized)
        guide = " ".join(PRODUCT_GUIDE.read_text(encoding="utf-8").split())
        for term in ("「仓库里有这份代码」不等于「你的机器上在运行」", "在参考机器上，owner 把它关着", "harness_status.py status --runtime"):
            self.assertIn(term, guide)
        for statement in ("当前机器的受管 Codex runtime 已完成推广", "不需要再次运行全量同步"):
            self.assertNotIn(statement, guide)

    def test_surfaces_manifest_names_the_skill_as_the_canonical_contract(self):
        manifest = json.loads(SURFACES.read_text(encoding="utf-8"))
        by_path = {surface["path"]: surface for surface in manifest["surfaces"]}
        role = by_path["codex/skills/delivery-harness-framework"]["role"]
        for term in ("canonical", "light", "standard", "governed", "four Result Invariants"):
            self.assertIn(term, role)
        hook_role = by_path["codex/hooks/dhf_preprompt.py"]["role"]
        for term in ("not the prompt text", "adds nothing in the light profile", "selects no profile", "blocks nothing"):
            self.assertIn(term, hook_role, "the hook's role must say what the hook does not do")
        self.assertNotIn("default standard", SURFACES.read_text(encoding="utf-8"))

    def test_public_flow_pages_limit_helpers_to_governed_signals_and_keep_the_skip_edge(self):
        manifest = json.loads(SURFACES.read_text(encoding="utf-8"))
        pages = [
            ROOT / surface["path"]
            for surface in manifest["surfaces"]
            if surface["path"].endswith(".html") and surface["path"].startswith(PUBLIC_ROUTING_PREFIXES)
        ]
        self.assertTrue(pages, "surfaces.json registers no beginner-guide or lifecycle-flow page")
        required = (
            "<code>governed</code>", "matching escalation signal", "<code>light</code>",
            "harness_recover.py", "harness_env_probe.py", "harness_checkpoint.py",
        )
        stale = (
            "任何复杂任务、恢复会话、dirty 工作树、跨阶段交接或含糊请求",
            "任何复杂任务、恢复中的会话、脏工作区、跨阶段交接，或目标不清的请求",
            "有意义的工作切片结束时",
            "Any complex task, resumed session, dirty worktree, cross-stage handoff, or ambiguous request",
            "At the end of meaningful work slices",
            "重大实现切片验证后",
            # Only the owner sets the profile (docs/dhf-spec.md, section 9).
            "selects a governance profile", "选择治理 profile", "Select the profile first", "先选 profile",
            "retained-profile",
        )
        for page in pages:
            normalized = " ".join(page.read_text(encoding="utf-8").split())
            with self.subTest(page=str(page.relative_to(ROOT))):
                self.assertEqual([term for term in required if term not in normalized], [])
                self.assertTrue("不要求" in normalized or "does not require" in normalized)
                self.assertEqual([term for term in stale if term in normalized], [])
                if "flowchart TD" in normalized:
                    governed = re.search(r'ProfileDecision\s+--\s+"governed[^"]*"\s+-->\s+((?:\w+\s+-->\s+)+\w+)', normalized)
                    light = re.search(r'ProfileDecision\s+--\s+"light[^"]*"\s+-->\s+(\w+)', normalized)
                    self.assertTrue(governed and light, "the flow needs a governed edge and a light edge from ProfileDecision")
                    chain = re.split(r"\s+-->\s+", governed.group(1))
                    self.assertGreaterEqual(len(chain), 3, "the governed edge passes through recovery and the environment probe")
                    self.assertEqual(
                        light.group(1), chain[-1],
                        "the light/standard edge must skip recovery and the environment probe and join where the governed edge ends",
                    )
                    for node in chain[:-1]:
                        self.assertEqual(
                            len(re.findall(r"-->\s+" + re.escape(node) + r"\b", normalized)), 1,
                            f"only the governed edge may lead to {node}",
                        )


class StateLogHistoryTests(unittest.TestCase):
    """Entries of 2026-07 and 2026-08 in the State Log agree with their own records.

    The recorded command names scripts and a corpus that were retired later
    (SHI-689). It is a record of what ran then, so it is compared as text.
    """

    def test_state_log_history_keeps_checkpoint_metadata_with_its_owner_entry(self):
        state = harness_state_log_text()
        july_checkpoint = state.split("### 2026-07-26T20:57:35-04:00", 1)[1].split("\n### ", 1)[0]
        for field in ("constraints", "ownership", "next_action"):
            self.assertNotIn(f"- {field}:", july_checkpoint)

        august_checkpoint = state.split("### 2026-08-02T18:03:07-04:00", 1)[1].split("\n### ", 1)[0]
        checkpoint_line = next(
            line for line in august_checkpoint.splitlines() if line.startswith("- checkpoint_data: ")
        )
        checkpoint_data = json.loads(checkpoint_line.split(": ", 1)[1])
        self.assertTrue(checkpoint_data["constraints"])
        self.assertTrue(checkpoint_data["ownership"]["files"])
        self.assertEqual(checkpoint_data["next_action"]["command"], "git diff --stat")

    def test_state_log_history_reconciliation_receipt_matches_its_record(self):
        state = harness_state_log_text()
        august_checkpoint = state.split("### 2026-08-02T18:03:07-04:00", 1)[1].split("\n### ", 1)[0]
        self.assertIn(f"- command: `{RECONCILIATION_VERIFICATION_COMMAND}`", august_checkpoint)
        self.assertIn(f"- key_output: {RECONCILIATION_VERIFICATION_OUTPUT}", august_checkpoint)
        checkpoint_line = next(
            line for line in august_checkpoint.splitlines() if line.startswith("- checkpoint_data: ")
        )
        verification = json.loads(checkpoint_line.split(": ", 1)[1])["verification_evidence"]
        self.assertEqual(verification["command"], RECONCILIATION_VERIFICATION_COMMAND)
        self.assertEqual(verification["key_output"], RECONCILIATION_VERIFICATION_OUTPUT)
        for stage in RECONCILIATION_VERIFICATION_COMMAND.split(" && "):
            executable = shlex.split(stage, posix=True)[0]
            if "/" in executable:
                self.assertTrue((ROOT / executable).is_file(), executable)
            else:
                self.assertIsNotNone(shutil.which(executable), executable)


if __name__ == "__main__":
    unittest.main()
