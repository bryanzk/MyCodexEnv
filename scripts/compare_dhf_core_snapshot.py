#!/usr/bin/env python3
"""Compare the pinned DHF release with the consumer copy, and with a source checkout when one is given.

The DHF core comes from a release of bryanzk/delivery-harness-framework. The
pin (docs/dhf-core-pin.json) names the release tag and the files this
repository copies from it. The sha256 manifest of that release is kept next to
the pin. A file in the pin must have the sha256 the release manifest gives it,
and the consumer copy must have the same sha256. To change a pinned file,
change it in the source repository, release, then copy the file and the
manifest and bump the pin in one pull request.

A file that this repository keeps a reduced copy of is pinned by its parts:
each entry of `parts` names a top-level function or assignment that the copy
takes unchanged from the source file, with the sha256 of its source text. The
copy must have the same text; with --source, so must the source checkout.

Exit codes: 0 match, 1 a hash differs, 2 the input cannot be used.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any


SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
RELEASE_RE = re.compile(r"^v\d+\.\d+\.\d+$")
RELEASE_LINE_RE = re.compile(r"^([0-9a-f]{64})  (.+)$")
CONFORMANCE = "docs/dhf-conformance.json"
REVISION_RE = re.compile(r"^[0-9a-f]{40}$")


class ManifestError(ValueError):
    def __init__(self, code: str, message: str, path: str = "$") -> None:
        super().__init__(message)
        self.code = code
        self.path = path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def part_text(path: Path, name: str) -> str | None:
    """The source text of the top-level function, class, or assignment called name, or None."""
    text = path.read_text(encoding="utf-8")
    for node in ast.parse(text).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name:
            return ast.get_source_segment(text, node)
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        if any(isinstance(target, ast.Name) and target.id == name for target in targets):
            return ast.get_source_segment(text, node)
    return None


def part_sha256(path: Path, name: str) -> str | None:
    text = part_text(path, name)
    return None if text is None else hashlib.sha256(text.encode("utf-8")).hexdigest()


def safe_relative_path(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value:
        raise ManifestError("invalid_manifest", "path must be a non-empty string", path)
    candidate = PurePosixPath(value)
    if (
        candidate.is_absolute()
        or ".." in value.split("/")
        or "." in value.split("/")
        or "\\" in value
        or value != candidate.as_posix()
    ):
        raise ManifestError("unsafe_path", "path must be a normalized relative POSIX path", path)
    return value


def resolves_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ManifestError("manifest_read_failed", str(exc)) from exc
    except json.JSONDecodeError as exc:
        raise ManifestError("manifest_json_invalid", f"line {exc.lineno} column {exc.colno}: {exc.msg}") from exc

    if not isinstance(data, dict):
        raise ManifestError("invalid_manifest", "manifest must be a JSON object")
    if data.get("manifest_version") != 1:
        raise ManifestError("invalid_manifest", "manifest_version must be 1", "$.manifest_version")
    if not isinstance(data.get("consumer"), str) or not data["consumer"].strip():
        raise ManifestError("invalid_manifest", "consumer must be a non-empty string", "$.consumer")

    pin = data.get("pin")
    if not isinstance(pin, dict):
        raise ManifestError("invalid_manifest", "pin must be an object", "$.pin")
    if pin.get("kind") != "release":
        raise ManifestError("invalid_manifest", "pin.kind must be release", "$.pin.kind")
    if not isinstance(pin.get("packet_schema_version"), int) or isinstance(pin.get("packet_schema_version"), bool) or pin["packet_schema_version"] < 1:
        raise ManifestError("invalid_manifest", "packet_schema_version must be a positive integer", "$.pin.packet_schema_version")
    if not isinstance(pin.get("release"), str) or not RELEASE_RE.fullmatch(pin["release"]):
        raise ManifestError("invalid_manifest", "release pin must be a tag of the form vMAJOR.MINOR.PATCH", "$.pin.release")
    if not isinstance(pin.get("source_revision"), str) or not REVISION_RE.fullmatch(pin["source_revision"]):
        raise ManifestError("invalid_manifest", "release source_revision must be a 40-character lowercase Git hash", "$.pin.source_revision")
    if not isinstance(pin.get("repository"), str) or not pin["repository"].strip():
        raise ManifestError("invalid_manifest", "release pin must name the source repository", "$.pin.repository")
    safe_relative_path(pin.get("release_manifest"), "$.pin.release_manifest")

    files = data.get("files")
    if not isinstance(files, list) or not files:
        raise ManifestError("invalid_manifest", "files must be a non-empty list", "$.files")
    source_paths: set[str] = set()
    consumer_paths: set[str] = set()
    normalized: list[dict[str, str]] = []
    for index, item in enumerate(files):
        item_path = f"$.files[{index}]"
        if not isinstance(item, dict) or set(item) != {"source", "consumer", "sha256"}:
            raise ManifestError("invalid_manifest", "each file must contain only source, consumer, and sha256", item_path)
        source = safe_relative_path(item["source"], f"{item_path}.source")
        consumer = safe_relative_path(item["consumer"], f"{item_path}.consumer")
        expected = item["sha256"]
        if not isinstance(expected, str) or not SHA256_RE.fullmatch(expected):
            raise ManifestError("invalid_manifest", "sha256 must be 64 lowercase hexadecimal characters", f"{item_path}.sha256")
        if source in source_paths:
            raise ManifestError("duplicate_path", "source path is duplicated", f"{item_path}.source")
        if consumer in consumer_paths:
            raise ManifestError("duplicate_path", "consumer path is duplicated", f"{item_path}.consumer")
        source_paths.add(source)
        consumer_paths.add(consumer)
        normalized.append({"source": source, "consumer": consumer, "sha256": expected})
    data["files"] = normalized

    parts = data.get("parts", [])
    if not isinstance(parts, list):
        raise ManifestError("invalid_manifest", "parts must be a list", "$.parts")
    seen: set[tuple[str, str]] = set()
    normalized_parts: list[dict[str, str]] = []
    for index, item in enumerate(parts):
        item_path = f"$.parts[{index}]"
        if not isinstance(item, dict) or set(item) != {"source", "consumer", "name", "sha256"}:
            raise ManifestError("invalid_manifest", "each part must contain only source, consumer, name, and sha256", item_path)
        source = safe_relative_path(item["source"], f"{item_path}.source")
        consumer = safe_relative_path(item["consumer"], f"{item_path}.consumer")
        if consumer in consumer_paths:
            raise ManifestError("duplicate_path", "a fully pinned file cannot also be pinned by parts", f"{item_path}.consumer")
        if not isinstance(item["name"], str) or not item["name"].isidentifier():
            raise ManifestError("invalid_manifest", "name must be a Python identifier", f"{item_path}.name")
        if not isinstance(item["sha256"], str) or not SHA256_RE.fullmatch(item["sha256"]):
            raise ManifestError("invalid_manifest", "sha256 must be 64 lowercase hexadecimal characters", f"{item_path}.sha256")
        if (consumer, item["name"]) in seen:
            raise ManifestError("duplicate_path", "part is duplicated", f"{item_path}.name")
        seen.add((consumer, item["name"]))
        normalized_parts.append({"source": source, "consumer": consumer, "name": item["name"], "sha256": item["sha256"]})
    data["parts"] = normalized_parts
    return data


def load_release_manifest(path: Path) -> dict[str, str]:
    """The sha256 of every file of the release, by its path in the source repository."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ManifestError("release_manifest_unavailable", str(exc), str(path)) from exc
    entries: dict[str, str] = {}
    for number, line in enumerate(text.splitlines(), start=1):
        match = RELEASE_LINE_RE.match(line)
        if match is None:
            raise ManifestError("release_manifest_invalid", f"line {number}: expected '<sha256>  <path>'", str(path))
        entries[match.group(2)] = match.group(1)
    if not entries:
        raise ManifestError("release_manifest_invalid", "the release manifest names no file", str(path))
    return entries


def compare(source_root: Path | None, consumer_root: Path, manifest: dict[str, Any], manifest_path: Path) -> tuple[int, dict[str, Any]]:
    errors: list[dict[str, str]] = []
    drift: list[dict[str, str]] = []
    matched = 0
    release: dict[str, str] | None = None
    if consumer_root.is_dir():
        release = load_release_manifest(consumer_root / manifest["pin"]["release_manifest"])
    if source_root is not None and not source_root.is_dir():
        errors.append({"code": "source_root_unavailable", "path": str(source_root), "message": "source root is not a directory"})
    if not consumer_root.is_dir():
        errors.append({"code": "consumer_root_unavailable", "path": str(consumer_root), "message": "consumer root is not a directory"})
    if errors:
        return 2, result_payload("error", manifest, manifest_path, matched, drift, errors)

    for item in manifest["files"]:
        source_path = source_root / item["source"] if source_root is not None else None
        consumer_path = consumer_root / item["consumer"]
        missing = False
        if source_path is not None and not resolves_within(source_path, source_root):
            errors.append({"code": "unsafe_source_path", "path": item["source"], "message": "source path resolves outside source root"})
            missing = True
        if not resolves_within(consumer_path, consumer_root):
            errors.append({"code": "unsafe_consumer_path", "path": item["consumer"], "message": "consumer path resolves outside consumer root"})
            missing = True
        if missing:
            continue
        if release is not None and item["source"] not in release:
            errors.append({"code": "not_in_release", "path": item["source"], "message": "the pinned release has no file with this path"})
            missing = True
        if source_path is not None and not source_path.is_file():
            errors.append({"code": "missing_source", "path": item["source"], "message": "pinned source file is missing"})
            missing = True
        if not consumer_path.is_file():
            errors.append({"code": "missing_consumer", "path": item["consumer"], "message": "pinned consumer file is missing"})
            missing = True
        if missing:
            continue

        expected = item["sha256"]
        consumer_hash = sha256(consumer_path)
        item_drift = False
        if release is not None and release[item["source"]] != expected:
            drift.append({"code": "release_hash_mismatch", "path": item["source"], "expected_sha256": release[item["source"]], "actual_sha256": expected})
            item_drift = True
        if source_path is not None and sha256(source_path) != expected:
            drift.append({"code": "source_hash_mismatch", "path": item["source"], "expected_sha256": expected, "actual_sha256": sha256(source_path)})
            item_drift = True
        if consumer_hash != expected:
            drift.append({"code": "consumer_hash_mismatch", "path": item["consumer"], "expected_sha256": expected, "actual_sha256": consumer_hash})
            item_drift = True
        if not item_drift:
            matched += 1

    for item in manifest["parts"]:
        label = f"{item['consumer']}:{item['name']}"
        sides = [("consumer", consumer_root, item["consumer"])]
        if source_root is not None:
            sides.append(("source", source_root, item["source"]))
        for side, root, relative in sides:
            path = root / relative
            if not resolves_within(path, root) or not path.is_file():
                errors.append({"code": f"missing_{side}", "path": relative, "message": f"file of pinned part {item['name']} is missing"})
                continue
            actual = part_sha256(path, item["name"])
            if actual is None:
                errors.append({"code": f"missing_{side}_part", "path": label, "message": f"{relative} has no top-level {item['name']}"})
            elif actual != item["sha256"]:
                drift.append({"code": f"{side}_part_hash_mismatch", "path": label, "expected_sha256": item["sha256"], "actual_sha256": actual})

    if source_root is not None:
        drift.extend(compare_conformance(source_root, consumer_root))

    if errors:
        return 2, result_payload("error", manifest, manifest_path, matched, drift, errors)
    if drift:
        return 1, result_payload("drift", manifest, manifest_path, matched, drift, errors)
    return 0, result_payload("match", manifest, manifest_path, matched, drift, errors)


def compare_conformance(source_root: Path, consumer_root: Path) -> list[dict[str, str]]:
    """The host receipts and the cells of the two conformance tables must be the same.

    A receipt is recorded here first; the next release of the source must carry
    it. The list of supporting mechanisms names paths of each repository and may
    differ. Compared only when both repositories have the table."""
    source_path, consumer_path = source_root / CONFORMANCE, consumer_root / CONFORMANCE
    if not source_path.is_file() or not consumer_path.is_file():
        return []
    try:
        source = json.loads(source_path.read_text(encoding="utf-8"))
        consumer = json.loads(consumer_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [{"code": "conformance_unreadable", "path": CONFORMANCE, "message": str(exc)}]
    drift: list[dict[str, str]] = []
    source_cells, consumer_cells = source.get("cells") or {}, consumer.get("cells") or {}
    cells = sorted(f"{host}/{function}" for host in set(source_cells) | set(consumer_cells)
                   for function in set(source_cells.get(host) or {}) | set(consumer_cells.get(host) or {})
                   if (source_cells.get(host) or {}).get(function) != (consumer_cells.get(host) or {}).get(function))
    if cells:
        drift.append({"code": "conformance_cells_differ", "path": CONFORMANCE, "message": ", ".join(cells)})

    def receipts(table: dict[str, Any]) -> set[str]:
        return {json.dumps(item, sort_keys=True, ensure_ascii=False) for item in table.get("receipts") or []}

    only_source, only_consumer = receipts(source) - receipts(consumer), receipts(consumer) - receipts(source)
    if only_source or only_consumer:
        drift.append({"code": "conformance_receipts_differ", "path": CONFORMANCE,
                      "message": f"only in the source release: {len(only_source)}, only here: {len(only_consumer)}"})
    return drift


def result_payload(
    status: str,
    manifest: dict[str, Any] | None,
    manifest_path: Path,
    matched: int,
    drift: list[dict[str, str]],
    errors: list[dict[str, str]],
) -> dict[str, Any]:
    total = len(manifest.get("files", [])) if manifest else 0
    return {
        "ok": status == "match",
        "status": status,
        "manifest": str(manifest_path),
        "consumer": manifest.get("consumer") if manifest else None,
        "pin": manifest.get("pin") if manifest else None,
        "summary": {"total": total, "matched": matched, "drifted": len(drift), "errors": len(errors)},
        "parts": len(manifest.get("parts", [])) if manifest else 0,
        "drift": drift,
        "errors": errors,
    }


def print_human(payload: dict[str, Any]) -> None:
    print(f"DHF core snapshot: {payload['status']}")
    summary = payload["summary"]
    print(f"files: total={summary['total']} matched={summary['matched']} drifted={summary['drifted']} errors={summary['errors']}")
    if payload.get("parts"):
        print(f"parts: {payload['parts']}")
    for item in payload["drift"]:
        print(f"drift: {item['code']} {item['path']}" + (f": {item['message']}" if item.get("message") else ""))
    if any(item["code"].startswith("conformance_") for item in payload["drift"]):
        print("the receipts and cells recorded here go into docs/dhf-conformance.json of the source repository "
              "before its release: copy them there, release, then take the release", file=sys.stderr)
    if any(not item["code"].startswith("conformance_") for item in payload["drift"]):
        print("a pinned file or part is a copy: change it in the source repository, release, then copy the file "
              "(or the part) and the release manifest and bump docs/dhf-core-pin.json in one pull request", file=sys.stderr)
    for item in payload["errors"]:
        print(f"error: {item['code']} {item['path']}: {item['message']}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only comparator of the pinned DHF release and the consumer copy.")
    parser.add_argument("--source", help="A checkout of the source repository at the pinned tag (optional).")
    parser.add_argument("--consumer", required=True, help="Pinned consumer checkout root.")
    parser.add_argument("--manifest", required=True, help="DHF core pin manifest.")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    manifest_path = Path(args.manifest).expanduser().resolve()
    try:
        manifest = load_manifest(manifest_path)
        code, payload = compare(
            Path(args.source).expanduser().resolve() if args.source else None,
            Path(args.consumer).expanduser().resolve(),
            manifest,
            manifest_path,
        )
    except ManifestError as exc:
        code = 2
        payload = result_payload(
            "error",
            None,
            manifest_path,
            0,
            [],
            [{"code": exc.code, "path": exc.path, "message": str(exc)}],
        )
    except OSError as exc:
        code = 2
        payload = result_payload(
            "error",
            None,
            manifest_path,
            0,
            [],
            [{"code": "io_error", "path": "$", "message": str(exc)}],
        )

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    else:
        print_human(payload)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
