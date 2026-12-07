#!/usr/bin/env python3
"""`harness_checkpoint.py` writes a checkpoint and `harness_recover.py` reads it back.

The first five tests came from the paired gate of the simplification corpus,
which was retired (SHI-689); they never used the corpus.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VALID_CHECKPOINT = {
    "schema": "dhf_checkpoint_v1",
    "phase": "development",
    "constraints": ["no_remote"],
    "ownership": {"boundary": "task"},
    "next_action": {"command": "python3 next.py"},
    "verification_evidence": {
        "command": "python3 check.py",
        "exit_code": 0,
        "key_output": "ok",
        "timestamp": "2026-07-12T00:00:00Z",
        "freshness": "fresh",
    },
}


class HarnessCheckpointRecoverTests(unittest.TestCase):
    def test_checkpoint_artifact_roundtrip_is_self_contained_and_preserves_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            docs = repo / "docs"
            docs.mkdir(parents=True)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "fixture@example.invalid"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Fixture"], cwd=repo, check=True)
            (docs / "repo-index.md").write_text("# Fixture\n", encoding="utf-8")
            state = docs / "harness-state.md"
            state.write_text(
                "# Harness State\n\n- phase: research\n- next_safe_task: none\n"
                "- latest_checkpoint: none\n- latest_verification: none\n- blocked_sources: none\n\n## State Log\n",
                encoding="utf-8",
            )
            checkpoint = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "harness_checkpoint.py"), "append",
                 "--repo-root", str(repo), "--phase", "development", "--summary", "roundtrip",
                 "--constraint", "no_remote", "--constraint", "preserve_dirty",
                 "--ownership-json", '{"boundary":"task_owned_only"}',
                 "--next-action-json", '{"command":"python3 focused.py","args":["--check"]}',
                 "--verification-command", "python3 focused.py --check", "--verification-exit-code", "0",
                 "--verification-key-output", "1 passed", "--verification-timestamp", "2026-07-12T00:00:00Z",
                 "--verification-freshness", "stale", "--next-safe-task", "python3 focused.py --check"],
                cwd=repo, capture_output=True, text=True, check=False,
            )
            self.assertEqual(checkpoint.returncode, 0, checkpoint.stderr)
            recovered = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "harness_recover.py"), "--repo-root", str(repo),
                 "--evidence-dir", str(Path(tmp) / "empty-codex-home" / "harness" / "evidence"), "--json"],
                cwd=repo, capture_output=True, text=True, check=False,
            )
            self.assertEqual(recovered.returncode, 0, recovered.stderr)
            payload = json.loads(recovered.stdout)
            self.assertEqual(payload["constraints"], ["no_remote", "preserve_dirty"])
            self.assertEqual(payload["ownership"], {"boundary": "task_owned_only"})
            self.assertEqual(payload["next_action"], {"command": "python3 focused.py", "args": ["--check"]})
            self.assertEqual(
                payload["verification_evidence"],
                {"command": "python3 focused.py --check", "exit_code": 0, "key_output": "1 passed",
                 "timestamp": "2026-07-12T00:00:00Z", "freshness": "stale"},
            )

    def test_checkpoint_rejects_invalid_structured_fields_atomically(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            docs = repo / "docs"
            docs.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            state = docs / "harness-state.md"
            original = "# Harness State\n\n- phase: research\n- next_safe_task: none\n\n## State Log\n"
            state.write_text(original, encoding="utf-8")
            base = [sys.executable, str(ROOT / "scripts" / "harness_checkpoint.py"), "append",
                    "--repo-root", str(repo), "--phase", "development", "--summary", "invalid",
                    "--verification-command", "python3 check.py", "--verification-exit-code", "0",
                    "--verification-key-output", "ok", "--next-safe-task", "python3 check.py"]
            invalid_args = (
                ["--next-action-json", '{"command":""}'],
                ["--next-action-json", '{"command":"python3 check.py","args":"--bad"}'],
                ["--constraint", ""],
                ["--ownership-json", '{"boundary":1}'],
            )
            for extra in invalid_args:
                with self.subTest(extra=extra):
                    proc = subprocess.run(base + extra, cwd=repo, capture_output=True, text=True, check=False)
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    self.assertIn("ERROR:", proc.stderr)
                    self.assertEqual(state.read_text(encoding="utf-8"), original)

    def test_checkpoint_writer_accepts_only_exact_verified_or_handoff_unverified_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            docs = repo / "docs"
            docs.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            state = docs / "harness-state.md"
            base_state = "# Harness State\n\n- phase: research\n- next_safe_task: none\n\n## State Log\n"
            state.write_text(base_state, encoding="utf-8")
            command = [sys.executable, str(ROOT / "scripts" / "harness_checkpoint.py"), "append",
                       "--repo-root", str(repo), "--phase", "handoff", "--summary", "blocked",
                       "--allow-unverified", "--blocker", "credential required", "--next-safe-task", "ask owner"]
            valid = subprocess.run(command, cwd=repo, capture_output=True, text=True, check=False)
            self.assertEqual(valid.returncode, 0, valid.stderr)
            line = next(line for line in reversed(state.read_text(encoding="utf-8").splitlines()) if line.startswith("- checkpoint_data: "))
            artifact = json.loads(line.removeprefix("- checkpoint_data: "))
            self.assertEqual(
                artifact["verification_evidence"],
                {"command": None, "exit_code": None, "key_output": None,
                 "timestamp": artifact["verification_evidence"]["timestamp"], "freshness": "unknown"},
            )

            state.write_text(base_state, encoding="utf-8")
            invalid = subprocess.run(
                [*command[:command.index("handoff")], "development", *command[command.index("handoff") + 1:]],
                cwd=repo, capture_output=True, text=True, check=False,
            )
            self.assertEqual(invalid.returncode, 1)
            self.assertEqual(state.read_text(encoding="utf-8"), base_state)

    def test_recover_distinguishes_absent_malformed_checkpoint_and_preserves_latest_event_semantics(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            docs = repo / "docs"
            docs.mkdir(parents=True)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            (docs / "repo-index.md").write_text("# Index\n", encoding="utf-8")
            state = docs / "harness-state.md"
            base_state = "# Harness State\n\n- phase: research\n- next_safe_task: none\n- blocked_sources: none\n\n## State Log\n"
            state.write_text(base_state, encoding="utf-8")
            absent = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "harness_recover.py"), "--repo-root", str(repo), "--evidence-dir", str(Path(tmp) / "codex" / "harness" / "evidence"), "--json"],
                cwd=repo, capture_output=True, text=True, check=False,
            )
            self.assertEqual(absent.returncode, 0, absent.stderr)
            self.assertEqual(json.loads(absent.stdout)["checkpoint_status"], "absent")

            for marker, expected in (("{bad-json", "malformed"), ('{"schema":"wrong"}', "schema-invalid")):
                with self.subTest(expected=expected):
                    state.write_text(base_state + f"- checkpoint_data: {marker}\n", encoding="utf-8")
                    proc = subprocess.run(
                        [sys.executable, str(ROOT / "scripts" / "harness_recover.py"), "--repo-root", str(repo), "--evidence-dir", str(Path(tmp) / "codex" / "harness" / "evidence"), "--json"],
                        cwd=repo, capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(proc.returncode, 1)
                    self.assertIn(expected, proc.stderr)

            state.write_text(base_state, encoding="utf-8")
            checkpoint = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "harness_checkpoint.py"), "append", "--repo-root", str(repo),
                 "--phase", "development", "--summary", "valid", "--constraint", "no_remote",
                 "--ownership-json", '{"boundary":"task"}', "--next-action-json", '{"command":"python3 next.py"}',
                 "--verification-command", "python3 checkpoint.py", "--verification-exit-code", "0",
                 "--verification-key-output", "checkpoint", "--verification-timestamp", "2026-07-12T00:00:00Z",
                 "--verification-freshness", "stale", "--next-safe-task", "python3 next.py"],
                cwd=repo, capture_output=True, text=True, check=False,
            )
            self.assertEqual(checkpoint.returncode, 0, checkpoint.stderr)
            evidence_dir = Path(tmp) / "codex" / "harness" / "evidence"
            evidence_dir.mkdir(parents=True)
            event = {"event_type":"verification_result","evidence_kind":"decision","cwd":str(repo),
                     "command":"python3 event.py","exit_code":0,"key_output":"event","timestamp":"2026-07-13T00:00:00Z"}
            (evidence_dir / "event.jsonl").write_text(json.dumps(event) + "\n", encoding="utf-8")
            recovered = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "harness_recover.py"), "--repo-root", str(repo), "--evidence-dir", str(Path(tmp) / "codex" / "harness" / "evidence"), "--json"],
                cwd=repo, capture_output=True, text=True, check=False,
            )
            payload = json.loads(recovered.stdout)
            self.assertEqual(payload["checkpoint_status"], "valid")
            self.assertEqual(payload["verification_evidence"]["command"], "python3 checkpoint.py")
            self.assertEqual(payload["latest_verification"]["command"], "python3 event.py")

    def test_recover_rejects_structurally_complete_but_semantically_invalid_checkpoint(self):
        invalid_artifacts = (
            {"schema":"dhf_checkpoint_v1","phase":"bogus","constraints":["no_remote"],"ownership":{"boundary":"task"},"next_action":{"command":"python3 next.py"},"verification_evidence":{"command":"python3 check.py","exit_code":0,"key_output":"ok","timestamp":"2026-07-12T00:00:00Z","freshness":"fresh"}},
            {"schema":"dhf_checkpoint_v1","phase":"development","constraints":[""],"ownership":{"boundary":"task"},"next_action":{"command":"python3 next.py"},"verification_evidence":{"command":"python3 check.py","exit_code":0,"key_output":"ok","timestamp":"2026-07-12T00:00:00Z","freshness":"fresh"}},
            {"schema":"dhf_checkpoint_v1","phase":"development","constraints":["no_remote"],"ownership":{},"next_action":{"command":"","args":[]},"verification_evidence":{"command":"python3 check.py","exit_code":"0","key_output":"ok","timestamp":"2026-07-12T00:00:00Z","freshness":"fresh"}},
            {"schema":"dhf_checkpoint_v1","phase":"development","constraints":[],"ownership":{},"next_action":{"command":"ask owner"},"verification_evidence":{"command":None,"exit_code":None,"key_output":None,"timestamp":"2026-07-12T00:00:00Z","freshness":"unknown"}},
            {"schema":"dhf_checkpoint_v1","phase":"handoff","constraints":[],"ownership":{},"next_action":{"command":"ask owner"},"verification_evidence":{"command":None,"exit_code":0,"key_output":None,"timestamp":"2026-07-12T00:00:00Z","freshness":"unknown"}},
            {"schema":"dhf_checkpoint_v1","phase":"handoff","constraints":[],"ownership":{},"next_action":{"command":"ask owner"},"verification_evidence":{"command":None,"exit_code":None,"key_output":"invented","timestamp":"2026-07-12T00:00:00Z","freshness":"unknown"}},
        )
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            docs = repo / "docs"
            docs.mkdir(parents=True)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            (docs / "repo-index.md").write_text("# Index\n", encoding="utf-8")
            base = "# Harness State\n\n- phase: research\n- next_safe_task: none\n- blocked_sources: none\n\n## State Log\n"
            state = docs / "harness-state.md"
            for artifact in invalid_artifacts:
                with self.subTest(artifact=artifact):
                    state.write_text(
                        base + "- checkpoint_data: " + json.dumps(artifact, separators=(",", ":")) + "\n",
                        encoding="utf-8",
                    )
                    proc = subprocess.run(
                        [sys.executable, str(ROOT / "scripts" / "harness_recover.py"), "--repo-root", str(repo), "--evidence-dir", str(Path(tmp) / "codex" / "harness" / "evidence"), "--json"],
                        cwd=repo, capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    self.assertIn("schema-invalid checkpoint_data recovery blocker", proc.stderr)

    def test_recover_rejects_checkpoint_with_a_missing_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            docs = repo / "docs"
            docs.mkdir(parents=True)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            (docs / "repo-index.md").write_text("# Index\n", encoding="utf-8")
            base = "# Harness State\n\n- phase: research\n- next_safe_task: none\n- blocked_sources: none\n\n## State Log\n"
            state = docs / "harness-state.md"

            def recover(artifact):
                state.write_text(
                    base + "- checkpoint_data: " + json.dumps(artifact, separators=(",", ":")) + "\n",
                    encoding="utf-8",
                )
                return subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "harness_recover.py"), "--repo-root", str(repo), "--evidence-dir", str(Path(tmp) / "codex" / "harness" / "evidence"), "--json"],
                    cwd=repo, capture_output=True, text=True, check=False,
                )

            control = recover(VALID_CHECKPOINT)
            self.assertEqual(control.returncode, 0, control.stdout + control.stderr)
            for key in sorted(VALID_CHECKPOINT):
                with self.subTest(missing=key):
                    artifact = {name: value for name, value in VALID_CHECKPOINT.items() if name != key}
                    proc = recover(artifact)
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    self.assertIn("schema-invalid checkpoint_data recovery blocker", proc.stderr)
            for key in sorted(VALID_CHECKPOINT["verification_evidence"]):
                with self.subTest(missing=f"verification_evidence.{key}"):
                    artifact = dict(VALID_CHECKPOINT)
                    artifact["verification_evidence"] = {
                        name: value for name, value in VALID_CHECKPOINT["verification_evidence"].items() if name != key
                    }
                    proc = recover(artifact)
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    self.assertIn("schema-invalid checkpoint_data recovery blocker", proc.stderr)


if __name__ == "__main__":
    unittest.main()
