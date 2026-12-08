from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMPARE = ROOT / "scripts" / "compare_dhf_core_snapshot.py"
PACKET_VALIDATOR = ROOT / "scripts" / "validate_dhf_packet.py"
REQUIREMENTS_VALIDATOR = ROOT / "scripts" / "harness_requirements.py"
REQUIREMENTS = ROOT / "docs" / "plans" / "2026-06-15-dhf-independent-core-requirements.md"
SCHEMA = ROOT / "codex" / "runtime" / "dhf-packet.schema.json"
PIN = ROOT / "docs" / "dhf-core-pin.json"


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class DhfIndependentCorePrerequisitesTest(unittest.TestCase):
    def test_requirements_artifact_validates(self) -> None:
        result = run(str(REQUIREMENTS_VALIDATOR), "validate", str(REQUIREMENTS))
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        self.assertEqual(result.stdout.strip(), "valid")

    def test_packet_validator_accepts_schema_example(self) -> None:
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            packet = Path(tmp) / "packet.json"
            packet.write_text(json.dumps(schema["examples"][0]), encoding="utf-8")
            result = run(str(PACKET_VALIDATOR), str(packet), "--schema", str(SCHEMA), "--json")

        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["status"], "valid")
        self.assertTrue(payload["ok"])

    def test_packet_validator_rejects_invalid_and_sensitive_fields(self) -> None:
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        invalid = dict(schema["examples"][0])
        invalid["phase"] = "finished"
        invalid["secret"] = "must-not-enter-a-packet"
        with tempfile.TemporaryDirectory() as tmp:
            packet = Path(tmp) / "invalid.json"
            packet.write_text(json.dumps(invalid), encoding="utf-8")
            result = run(str(PACKET_VALIDATOR), str(packet), "--schema", str(SCHEMA), "--json")

        self.assertEqual(result.returncode, 1, result.stderr or result.stdout)
        payload = json.loads(result.stdout)
        paths = {item["path"] for item in payload["errors"]}
        self.assertIn("$.phase", paths)
        self.assertIn("$.secret", paths)
        self.assertNotIn("must-not-enter-a-packet", result.stdout)

    def test_snapshot_compare_match_drift_and_fail_close(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source = tmp_path / "source"
            consumer = tmp_path / "consumer"
            source.mkdir()
            consumer.mkdir()
            source_file = source / "runtime" / "contract.json"
            consumer_file = consumer / "codex" / "runtime" / "contract.json"
            source_file.parent.mkdir(parents=True)
            consumer_file.parent.mkdir(parents=True)
            content = b'{"version":1}\n'
            source_file.write_bytes(content)
            consumer_file.write_bytes(content)
            manifest = tmp_path / "pin.json"
            manifest.write_text(
                json.dumps(
                    {
                        "manifest_version": 1,
                        "consumer": "FixtureConsumer",
                        "pin": {
                            "kind": "release",
                            "release": "v0.1.0",
                            "source_revision": "a" * 40,
                            "repository": "example/source",
                            "release_manifest": "release.sha256",
                            "packet_schema_version": 1,
                        },
                        "files": [
                            {
                                "source": "runtime/contract.json",
                                "consumer": "codex/runtime/contract.json",
                                "sha256": digest(content),
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            release_manifest = consumer / "release.sha256"
            release_manifest.write_text(f"{digest(content)}  runtime/contract.json\n", encoding="utf-8")

            without_source = run(str(COMPARE), "--consumer", str(consumer), "--manifest", str(manifest), "--json")
            self.assertEqual(without_source.returncode, 0, without_source.stderr or without_source.stdout)

            consumer_file.write_bytes(b'{"version":3}\n')
            edited_copy = run(str(COMPARE), "--consumer", str(consumer), "--manifest", str(manifest), "--json")
            self.assertEqual(edited_copy.returncode, 1, edited_copy.stderr or edited_copy.stdout)
            self.assertIn("consumer_hash_mismatch", {item["code"] for item in json.loads(edited_copy.stdout)["drift"]})
            self.assertIn("change it in the source repository", run(str(COMPARE), "--consumer", str(consumer), "--manifest", str(manifest)).stderr)
            consumer_file.write_bytes(content)

            release_manifest.write_text(f"{'0' * 64}  runtime/contract.json\n", encoding="utf-8")
            other_release = run(str(COMPARE), "--consumer", str(consumer), "--manifest", str(manifest), "--json")
            self.assertEqual(other_release.returncode, 1, other_release.stderr or other_release.stdout)
            self.assertIn("release_hash_mismatch", {item["code"] for item in json.loads(other_release.stdout)["drift"]})

            release_manifest.write_text(f"{digest(content)}  runtime/other.json\n", encoding="utf-8")
            not_released = run(str(COMPARE), "--consumer", str(consumer), "--manifest", str(manifest), "--json")
            self.assertEqual(not_released.returncode, 2, not_released.stderr or not_released.stdout)
            self.assertIn("not_in_release", {item["code"] for item in json.loads(not_released.stdout)["errors"]})

            release_manifest.unlink()
            no_manifest = run(str(COMPARE), "--consumer", str(consumer), "--manifest", str(manifest), "--json")
            self.assertEqual(no_manifest.returncode, 2, no_manifest.stderr or no_manifest.stdout)
            self.assertIn("release_manifest_unavailable", {item["code"] for item in json.loads(no_manifest.stdout)["errors"]})
            release_manifest.write_text(f"{digest(content)}  runtime/contract.json\n", encoding="utf-8")

            matched = run(
                str(COMPARE),
                "--source", str(source),
                "--consumer", str(consumer),
                "--manifest", str(manifest),
                "--json",
            )
            self.assertEqual(matched.returncode, 0, matched.stderr or matched.stdout)
            self.assertEqual(json.loads(matched.stdout)["status"], "match")

            source_file.write_text('{"version":2}\n', encoding="utf-8")
            drifted = run(
                str(COMPARE),
                "--source", str(source),
                "--consumer", str(consumer),
                "--manifest", str(manifest),
                "--json",
            )
            self.assertEqual(drifted.returncode, 1, drifted.stderr or drifted.stdout)
            self.assertEqual(json.loads(drifted.stdout)["status"], "drift")

            source_file.unlink()
            failed_closed = run(
                str(COMPARE),
                "--source", str(source),
                "--consumer", str(consumer),
                "--manifest", str(manifest),
                "--json",
            )
            self.assertEqual(failed_closed.returncode, 2, failed_closed.stderr or failed_closed.stdout)
            failure = json.loads(failed_closed.stdout)
            self.assertEqual(failure["status"], "error")
            self.assertIn("missing_source", {item["code"] for item in failure["errors"]})

    def test_snapshot_compare_needs_the_same_conformance_receipts_and_cells(self) -> None:
        """A receipt recorded here must be in the next release of the source before it is taken."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source, consumer = tmp_path / "source", tmp_path / "consumer"
            content = b'{"version":1}\n'
            for root in (source, consumer):
                (root / "docs").mkdir(parents=True)
                (root / "runtime").mkdir()
                (root / "runtime" / "contract.json").write_bytes(content)
            (consumer / "release.sha256").write_text(f"{digest(content)}  runtime/contract.json\n", encoding="utf-8")
            manifest = tmp_path / "pin.json"
            manifest.write_text(json.dumps({
                "manifest_version": 1, "consumer": "FixtureConsumer",
                "pin": {"kind": "release", "release": "v0.1.0", "source_revision": "a" * 40, "repository": "example/source",
                        "release_manifest": "release.sha256", "packet_schema_version": 1},
                "files": [{"source": "runtime/contract.json", "consumer": "runtime/contract.json", "sha256": digest(content)}],
            }), encoding="utf-8")
            receipt = {"probe": "restrict.p", "host": "h", "host_version": "1", "machine": "m", "result": "pass",
                       "key_output": "blocked", "timestamp": "2026-12-05T00:00:00Z"}
            cells = {"h": {"restrict": {"status": "enforced_verified", "probes": ["restrict.p"], "note": "n"}}}

            def table(root: Path, receipts: list, cell_table: dict, supporting: str) -> None:
                (root / "docs" / "dhf-conformance.json").write_text(json.dumps(
                    {"receipts": receipts, "cells": cell_table, "supporting": [{"id": "s", "source": supporting}]}), encoding="utf-8")

            def compare() -> subprocess.CompletedProcess[str]:
                return run(str(COMPARE), "--source", str(source), "--consumer", str(consumer), "--manifest", str(manifest), "--json")

            table(source, [receipt], cells, "dhf/x.py")
            table(consumer, [receipt], cells, "codex/x.py")
            same = compare()
            self.assertEqual(same.returncode, 0, same.stdout + same.stderr)

            table(consumer, [receipt, {**receipt, "timestamp": "2026-12-06T00:00:00Z"}], cells, "codex/x.py")
            newer_here = compare()
            self.assertEqual(newer_here.returncode, 1, newer_here.stdout)
            drift = {item["code"]: item for item in json.loads(newer_here.stdout)["drift"]}
            self.assertEqual(drift["conformance_receipts_differ"]["message"], "only in the source release: 0, only here: 1")
            human = run(str(COMPARE), "--source", str(source), "--consumer", str(consumer), "--manifest", str(manifest))
            self.assertIn("copy them there, release, then take the release", human.stderr)
            self.assertNotIn("a pinned file is a copy", human.stderr)

            table(consumer, [receipt], {"h": {"restrict": {**cells["h"]["restrict"], "note": "changed here"}}}, "codex/x.py")
            other_cell = compare()
            self.assertEqual(other_cell.returncode, 1, other_cell.stdout)
            drift = {item["code"]: item for item in json.loads(other_cell.stdout)["drift"]}
            self.assertEqual(drift["conformance_cells_differ"]["message"], "h/restrict")
            self.assertNotIn("conformance_receipts_differ", drift)

            (source / "docs" / "dhf-conformance.json").unlink()
            no_source_table = compare()
            self.assertEqual(no_source_table.returncode, 0, no_source_table.stdout)

    def test_release_pin_matches_this_repository(self) -> None:
        """Every file of the pin is a byte copy of the pinned release; the Guard core is one of them."""
        manifest = json.loads(PIN.read_text(encoding="utf-8"))
        self.assertEqual(manifest["pin"]["kind"], "release")
        self.assertEqual(manifest["pin"]["repository"], "bryanzk/delivery-harness-framework")
        consumers = {item["consumer"] for item in manifest["files"]}
        for required in ("dhf/core/guard_core.py", "dhf/core/command_rule.py", "codex/hooks/harness_guard.py",
                         "codex/hooks/state_records.py", "codex/hooks/evidence_records.py", "codex/hooks/bearing.py",
                         "dhf/adapters/claude_code/dhf_guard.py", "docs/dhf-spec.md", "docs/dhf-spec.en.md"):
            self.assertIn(required, consumers, f"{required} comes from the release and must be in docs/dhf-core-pin.json")

        result = run(str(COMPARE), "--consumer", str(ROOT), "--manifest", str(PIN), "--json")
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["status"], "match")
        self.assertEqual(payload["summary"]["matched"], len(manifest["files"]))
        parts = {item["name"] for item in manifest["parts"] if item["consumer"] == "scripts/dhf_conformance.py"}
        for required in ("agy_group_problems", "agy_installation_problems", "AGY_FILES", "validate"):
            self.assertIn(required, parts, f"{required} is copied unchanged from the release: pin it in parts of docs/dhf-core-pin.json")

    def test_snapshot_compare_pins_parts_of_a_reduced_copy(self) -> None:
        """A part pinned by its source text: a changed part drifts on either side; a missing part is an error."""
        body = "import os\n\nLIMIT = 3\n\n\ndef kept(x):\n    return x + LIMIT\n\n\ndef local_only():\n    return 0\n"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source, consumer = tmp_path / "source", tmp_path / "consumer"
            for root in (source, consumer):
                (root / "lib.py").parent.mkdir(parents=True, exist_ok=True)
            (source / "lib.py").write_text(body.replace("def local_only():\n    return 0\n", "def source_only():\n    return 1\n"), encoding="utf-8")
            (consumer / "lib.py").write_text(body, encoding="utf-8")
            (source / "whole.py").write_text("x = 1\n", encoding="utf-8")
            (consumer / "whole.py").write_text("x = 1\n", encoding="utf-8")
            (consumer / "release.sha256").write_text(f"{digest(b'x = 1' + bytes([10]))}  whole.py\n", encoding="utf-8")
            kept = "def kept(x):\n    return x + LIMIT"
            manifest = tmp_path / "pin.json"

            def compare(parts: list) -> subprocess.CompletedProcess[str]:
                manifest.write_text(json.dumps({
                    "manifest_version": 1, "consumer": "FixtureConsumer",
                    "pin": {"kind": "release", "release": "v0.1.0", "source_revision": "a" * 40, "repository": "example/source",
                            "release_manifest": "release.sha256", "packet_schema_version": 1},
                    "files": [{"source": "whole.py", "consumer": "whole.py", "sha256": digest(b"x = 1" + bytes([10]))}],
                    "parts": parts}), encoding="utf-8")
                return run(str(COMPARE), "--source", str(source), "--consumer", str(consumer), "--manifest", str(manifest), "--json")

            def part(name: str, text: str) -> dict:
                return {"source": "lib.py", "consumer": "lib.py", "name": name, "sha256": digest(text.encode("utf-8"))}

            result = compare([part("kept", kept), part("LIMIT", "LIMIT = 3")])
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual(json.loads(result.stdout)["parts"], 2)

            (consumer / "lib.py").write_text(body.replace("x + LIMIT", "x + LIMIT + 1"), encoding="utf-8")
            result = compare([part("kept", kept)])
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertEqual([item["code"] for item in json.loads(result.stdout)["drift"]], ["consumer_part_hash_mismatch"])
            (consumer / "lib.py").write_text(body, encoding="utf-8")

            source_body = body.replace("def local_only():\n    return 0\n", "def source_only():\n    return 1\n")
            (source / "lib.py").write_text(source_body.replace("x + LIMIT", "x - LIMIT"), encoding="utf-8")
            result = compare([part("kept", kept)])
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertEqual([item["code"] for item in json.loads(result.stdout)["drift"]], ["source_part_hash_mismatch"])

            (source / "lib.py").write_text(source_body, encoding="utf-8")
            result = compare([part("local_only", "def local_only():\n    return 0")])
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertIn("missing_source_part", {item["code"] for item in json.loads(result.stdout)["errors"]})

            result = compare([{"source": "whole.py", "consumer": "whole.py", "name": "x", "sha256": "0" * 64}])
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertIn("fully pinned file", result.stdout)

    def test_snapshot_compare_rejects_unsafe_manifest_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source = tmp_path / "source"
            consumer = tmp_path / "consumer"
            source.mkdir()
            consumer.mkdir()
            manifest = tmp_path / "pin.json"
            manifest.write_text(
                json.dumps(
                    {
                        "manifest_version": 1,
                        "consumer": "FixtureConsumer",
                        "pin": {"kind": "release", "release": "v0.1.0", "source_revision": "a" * 40, "repository": "example/source", "release_manifest": "release.sha256", "packet_schema_version": 1},
                        "files": [{"source": "../escape", "consumer": "safe", "sha256": "0" * 64}],
                    }
                ),
                encoding="utf-8",
            )
            result = run(
                str(COMPARE),
                "--source", str(source),
                "--consumer", str(consumer),
                "--manifest", str(manifest),
                "--json",
            )

        self.assertEqual(result.returncode, 2, result.stderr or result.stdout)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["status"], "error")
        self.assertIn("unsafe_path", {item["code"] for item in payload["errors"]})


if __name__ == "__main__":
    unittest.main()
