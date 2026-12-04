#!/usr/bin/env python3
"""UserPromptSubmit hook: tell the model the profile and phase the owner set.

This hook reads the records that the Guard reads and says, in fixed sentences,
what they are. It selects nothing:

- The profile comes only from the record that `codex-task profile` writes.
- The phase comes only from the owner's first-line declaration in the session
  or from the record that `codex-task declare` writes.
- The text of the prompt is not read. Only three fields of the hook input are
  used: `cwd`, `session_id`, `transcript_path`.

The text it adds is information. The Guard (`harness_guard.py`) is the only
place that blocks a call. In the light profile this hook adds nothing.

The Guard applies the phase to the file tools (`apply_patch`, `write`, `edit`,
`multi_edit`, `delete`, `delete_file`), and, since DHF v0.5.0, to shell
commands whose text visibly writes a file. A fault of the Guard (an unreadable
policy or scope file) blocks the file tools' writes only.

Any failure lets the prompt through unchanged, with one `diagnostic=` line on
stderr. A phase policy or scope file that cannot be read is not a failure of
this hook: it is a state, in which the Guard blocks the file tools' writes.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True  # this hook writes nothing, also not a cache of a module it imports

import json
import os
import types
import unicodedata


INPUT_FIELDS = ("cwd", "session_id", "transcript_path")
MAX_CONTEXT_BYTES = 1024
MAX_GATE_CHARS = 160
PHASE_NAME_FIRST = "abcdefghijklmnopqrstuvwxyz"
PHASE_NAME_REST = PHASE_NAME_FIRST + "0123456789_-"
MAX_PHASE_NAME_CHARS = 32

# Every reason code that the two phase resolvers of task_state can return.
# A code that is not here is shown as `unknown`: text from a record must not
# reach the prompt (tests/test_dhf_preprompt.py compares this set with the source).
REASON_CODES = frozenset(
    {
        "DECLARED",
        "INHERITED",
        "alias_resolved",
        "SELF_DECLARED",
        "MARKER_NOT_FOUND",
        "PHASE_NOT_DECLARABLE",
        "PHASE_NOT_IN_POLICY",
        "NO_TRANSCRIPT",
        "TRANSCRIPT_INVALID",
        "TRANSCRIPT_PATH_OUT_OF_BOUNDS",
        "TRANSCRIPT_IDENTITY_MISMATCH",
        "ROOT_TRANSCRIPT_NOT_FOUND",
        "ROOT_REPO_MISMATCH",
        "ROOT_WORKSPACE_MISMATCH",
        "THREAD_SOURCE_NOT_ELIGIBLE",
        "NO_WORKSPACE",
        "NO_DECLARATION",
        "DECLARATION_EXPIRED",
        "DECLARATION_INVALID",
    }
)

STANDARD = (
    "DHF: profile=standard, set with codex-task profile. "
    "The Guard applies the same rules as in the light profile."
)
GOVERNED = (
    "DHF: profile=governed, set with codex-task profile. "
    "Group grants are not accepted in this profile."
)
GOVERNED_RECORD_UNREADABLE = (
    "DHF: the profile record of this workspace cannot be read, so the strictest profile (governed) applies. "
    "The owner checks it with codex-task status."
)
PHASE_NONE = (
    "phase=none (session: {session}; declaration: {declaration}). "
    "The Guard blocks write and delete calls of the file tools, and shell commands whose text visibly writes a file. "
    "Only the owner declares a phase, in a terminal: codex-task declare <phase> --reason <CODE>. "
    "The Guard blocks that command when a session runs it."
)
PHASE_WRITE = (
    "phase={phase} ({reason}). The phase condition for writes with the file tools is met. "
    "The Guard still decides each call by its target."
)
PHASE_READ_ONLY = (
    "phase={phase} ({reason}). The policy of this phase does not allow repository writes. "
    "The Guard blocks write and delete calls of the file tools, and shell commands whose text visibly writes a file."
)
PHASE_NAME_REJECTED = (
    "phase=not shown (phase_name_rejected). The name of the current phase is not one this hook prints. "
    "The Guard decides each call."
)
UNREADABLE = (
    "{file} cannot be read. "
    "The Guard blocks write and delete calls of the file tools until the owner repairs it."
)
POLICY_NO_PHASE = (
    "runtime/tool-policy.json names no phase, so no phase can be declared. "
    "The Guard blocks write and delete calls of the file tools, and shell commands whose text visibly writes a file, "
    "until the owner repairs it."
)
POLICY_FILE = "runtime/tool-policy.json"
SCOPE_FILE = "runtime/harness-scope.json"
MINIMUM_GATE = "Minimum verification of this phase: {gate}."
NO_TRANSCRIPT = (
    "This hook could not read the session's first-line declaration; "
    "the Guard may resolve a different phase."
)
NO_AUTHORITY = "Information only: this text grants no authority."


def _load_source(name: str, path: str) -> types.ModuleType:
    """Run a companion file from its source, never from a bytecode cache."""
    with open(path, "rb") as handle:
        source = handle.read()
    module = types.ModuleType(name)
    module.__file__ = path
    exec(compile(source, path, "exec"), module.__dict__)
    return module


def _codex_home() -> str:
    # The same rule as harness_guard.py and task_state.py, so all three read one directory.
    return os.path.expanduser(os.environ.get("CODEX_HOME", os.path.join("~", ".codex")))


def _reason(code: object) -> str:
    return code if isinstance(code, str) and code in REASON_CODES else "unknown"


def _printable_phase(name: object) -> bool:
    return (
        isinstance(name, str)
        and 0 < len(name) <= MAX_PHASE_NAME_CHARS
        and name[0] in PHASE_NAME_FIRST
        and all(char in PHASE_NAME_REST for char in name)
    )


def _clean_gate(value: object) -> str:
    """The phase's `minimum_gate` as one line of plain text, or "" when it is not usable.

    The policy file is the owner's and the Guard protects it, so this text is
    trusted; control and format characters are still removed so that it cannot
    change how the line is read.
    """
    if not isinstance(value, str):
        return ""
    kept = "".join(" " if unicodedata.category(char) in {"Cc", "Cf", "Zl", "Zp"} else char for char in value)
    return " ".join(kept.split())[:MAX_GATE_CHARS].strip()


def _join(sentences: list[str], gate: str) -> str:
    """Join the sentences; shorten the gate text when the whole would pass the byte limit."""
    while True:
        parts = list(sentences)
        if gate:
            parts.insert(len(parts) - 1, MINIMUM_GATE.format(gate=gate))
        text = " ".join(parts)
        if len(text.encode("utf-8")) <= MAX_CONTEXT_BYTES or not gate:
            return text
        gate = gate[:-1].strip()


def _read_policy(home: str):
    """The content of the phase policy file. Raises OSError or ValueError when it cannot be read.

    The Guard fails closed when the file cannot be read. Content that names no
    phase is not that case: the Guard reads it and resolves no phase.
    """
    try:
        with open(os.path.join(home, *POLICY_FILE.split("/")), encoding="utf-8") as handle:
            policy = json.load(handle)
    except RecursionError:
        raise ValueError("the policy is nested too deep") from None
    if not isinstance(policy, dict):
        raise ValueError("the policy is not an object")
    return policy


def _scope_readable(home: str) -> bool:
    """False when the Guard cannot read the scope file. A missing file is readable: it adds no root."""
    try:
        with open(os.path.join(home, *SCOPE_FILE.split("/")), encoding="utf-8") as handle:
            scope = json.load(handle)
    except FileNotFoundError:
        return True
    except (OSError, ValueError, RecursionError):
        return False
    if not isinstance(scope, dict):
        return False
    try:
        for root in scope.get("extra_write_roots", []):
            # The Guard resolves each absolute root as a path and drops the others.
            if isinstance(root, str) and (root.startswith("$") or os.path.isabs(os.path.expanduser(root))):
                os.fsencode(root)
    except (TypeError, ValueError):
        return False
    return True


def build_context(fields: dict, home: str, task_state) -> str:
    """The text to add for this workspace, or "" in the light profile."""
    profile, profile_reason = task_state.resolve_profile(fields.get("cwd"))
    if profile == "standard":
        return _join([STANDARD, NO_AUTHORITY], "")
    if profile != "governed":
        return ""
    head = GOVERNED_RECORD_UNREADABLE if profile_reason == "PROFILE_INVALID" else GOVERNED

    try:
        policy = _read_policy(home)
    except (OSError, ValueError):
        return _join([head, UNREADABLE.format(file=POLICY_FILE), NO_AUTHORITY], "")
    if not _scope_readable(home):
        return _join([head, UNREADABLE.format(file=SCOPE_FILE), NO_AUTHORITY], "")
    if not isinstance(policy.get("phases"), dict) or not policy["phases"]:
        return _join([head, POLICY_NO_PHASE, NO_AUTHORITY], "")

    # Same order as the Guard: the session's first-line declaration, then the record.
    phase, session_reason = task_state.resolve_declared_phase(fields, policy)
    declaration_reason = None
    if phase is None:
        phase, declaration_reason = task_state.resolve_self_declared(fields.get("cwd"), policy)

    transcript = fields.get("transcript_path")
    tail = [] if isinstance(transcript, str) and transcript.strip() else [NO_TRANSCRIPT]

    if phase is None:
        sentence = PHASE_NONE.format(session=_reason(session_reason), declaration=_reason(declaration_reason))
        return _join([head, sentence, *tail, NO_AUTHORITY], "")
    if not _printable_phase(phase):
        return _join([head, PHASE_NAME_REJECTED, *tail, NO_AUTHORITY], "")

    rules = policy["phases"].get(phase)
    reason = _reason(session_reason if declaration_reason is None else declaration_reason)
    write = bool(isinstance(rules, dict) and rules.get("allow_repo_write"))
    sentence = (PHASE_WRITE if write else PHASE_READ_ONLY).format(phase=phase, reason=reason)
    gate = _clean_gate(rules.get("minimum_gate")) if isinstance(rules, dict) else ""
    return _join([head, sentence, *tail, NO_AUTHORITY], gate)


def _emit(stream, text: str) -> None:
    """Write and flush. When the host closed the stream, drop the text: this hook must still exit 0."""
    try:
        stream.write(text)
        stream.flush()
    except Exception:
        try:
            # Point the descriptor at the null device, so that the flush at exit does not fail either.
            os.dup2(os.open(os.devnull, os.O_WRONLY), stream.fileno())
        except Exception:
            pass


def respond(context: str) -> None:
    response: dict = {"continue": True}
    if context:
        response["hookSpecificOutput"] = {"hookEventName": "UserPromptSubmit", "additionalContext": context}
    # ASCII only, so that the response does not depend on the encoding of the output stream.
    _emit(sys.stdout, json.dumps(response) + "\n")


def run() -> str:
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        raise RuntimeError("input_not_json") from None
    if not isinstance(payload, dict):
        raise RuntimeError("input_not_object")
    fields = {name: payload.get(name) for name in INPUT_FIELDS}

    home = _codex_home()
    try:
        if not os.listdir(os.path.join(home, "task-state", "profiles")):
            return ""
    except (FileNotFoundError, NotADirectoryError):
        return ""

    try:
        task_state = _load_source(
            "dhf_task_state", os.path.join(os.path.dirname(os.path.abspath(__file__)), "task_state.py")
        )
    except Exception:
        raise RuntimeError("state_module_unavailable") from None
    try:
        return build_context(fields, home, task_state)
    except Exception:
        raise RuntimeError("state_read_failed") from None


def main() -> int:
    try:
        context = run()
    except RuntimeError as exc:
        context = ""
        _emit(sys.stderr, f"diagnostic={exc}\n")
    except Exception:
        context = ""
        _emit(sys.stderr, "diagnostic=unexpected_error\n")
    respond(context)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
