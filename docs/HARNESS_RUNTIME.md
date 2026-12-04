# Harness Runtime

> **DHF_PUBLIC_STATUS_V1 · local evidence refreshed 2026-08-10:** This file is
> the source contract. Current source/runtime/publication
> status: [English](./dhf-architecture-status-en.html) ·
> [中文](./dhf-architecture-status-cn.html). A targeted promotion now reports
> `runtime_promoted`; 24/24 tracked managed runtime files match source, and the
> Codex CLI 0.147.0 guard probe passed 18/18. These local receipts do not prove
> publication, production enforcement, customer adoption, or commercial value.
> A read-only probe observed the managed runtime equal to the source at 2026-08-22T01:06:20Z; the script that made that probe was retired on 2026-12-01. The historical full parity receipt date above remains 2026-08-10.

## Purpose
MyCodexEnv treats the model as only one part of the agent system. The harness
runtime provides the surrounding workflow and infrastructure: state, tool
routing, permissions, evidence, verification, checkpoints, and recoverable
handoffs.

## DHF Contract Mirror

Canonical profile and Result Invariant semantics live in
`codex/skills/delivery-harness-framework/SKILL.md`. The prompt hook
`codex/hooks/dhf_preprompt.py` states the profile and the phase; it selects
neither.

- Governance profiles are `light`, `standard`, and `governed`. Only the owner
  sets a profile, per workspace, with `codex-task profile`. A word in a prompt
  does not change it.
- The prompt hook reads the owner's profile record and phase declaration, the
  same records that the Guard reads, and adds fixed sentences that say what
  they are. It does not read the text of the prompt. It adds nothing in the
  `light` profile. It blocks nothing: the Guard decides each call.
- The owner keeps the prompt hook turned off on the reference machine
  (`docs/dhf-conformance.json`, `prompt-dispatcher`).
- Every completion preserves exactly `result`, `scope_and_constraints`,
  `verification_receipt`, and `remaining_risk_or_next_action`; profile-specific
  ceremony is conditional rather than repeated by default.

## Workflow Contract
The lifecycle router uses these stages:

| Stage | Write Access | Network | Subagents | Minimum Gate |
| --- | --- | --- | --- | --- |
| `research` | no | only if explicitly allowed | optional read-only | source files read and cited |
| `requirements` | no | no by default | no | success criteria captured |
| `planning` | no | no by default | optional read-only | implementation plan and validation gate |
| `development` | yes, scoped | no by default | optional scoped workers | focused tests for touched behavior |
| `validation` | no repo edits by default | browser/test-only if needed | optional review/qa | fresh verification evidence |
| `review` | no by default | no by default | optional read-only reviewers | findings or no-issue statement |
| `ship` | yes, only requested release actions | yes if release requires it | optional | ship/deploy gates |
| `handoff` | no | no | no | state log and next safe task |

Memory is a hint. Before acting, Codex must verify against repo files, git state,
tests, or runtime evidence.

### Tool policy classification boundaries

The `secret` category has two independent classifiers. Anchored
`secret_path_patterns` inspect only candidate path fields, while
`secret_command_patterns` inspect only `tool_input.command` or `cmd` for
credential-shaped literals. Both classifiers are case-insensitive and every
match remains a hard block in every phase.

The classifier does not inspect file contents. It reads command text and the
path-like fields `path`, `file`, `file_path`, `filename`, `cwd`, and `workdir`;
content carried by a tool payload never participates. Consequently, this gate
cannot stop a credential from being written to an ordinarily named file.

There is no approval or `ask` channel. The host's unsupported `ask` result is
fail-open, so `secret`, `destructive`, and `dynamic_exec` are hard blocks in
every phase. `minimum_gate` is a human-readable acceptance description, not an
executable policy field. `plan_governor` is a status record whose current
`mode: shadow` and `production_status: no_go` values are not executable policy.

`allow_subagents` is executable policy. `requirements` and `handoff` set it to
`false`, so configured agent dispatch is blocked in those phases before any
fresh validation receipt can short-circuit the receipt gate. If the key is
missing or is not the boolean `false`, receipt-based behavior is preserved.

## Phase 0-pre Source Guard

`scripts/sync_codex_home.sh` performs one source-attestation preflight after
argument validation and before any managed runtime write. It checks the required
source file set, source role/path agreement, source cleanliness, membership in an
approved-digest manifest, runtime-to-source direction, and producer
attestation when automation is involved. Failures exit `78`, emit one JSON object
with `status=blocked` and `authorized_clone_root=null`, and use one of these stable
reason codes:

- `source_required_file_missing`
- `source_role_path_mismatch`
- `source_dirty`
- `approved_manifest_dirty`
- `source_digest_unapproved`
- `runtime_newer_than_source`
- `attestation_producer_dirty_or_unapproved`

The source roles are `git_head` (committed source of truth) and
`caller_worktree` (manual source); any other role is refused with
`source_role_path_mismatch`. `runtime_disk` is only a disk target observation;
it is not loaded-state evidence. The gstack daily refresh automation and its
prepare script were retired on 2026-11-27, and its `automation_execution_clone`
source role was removed from the source guard on 2026-11-28 (SHI-637). An
optional producer manifest passed in `PHASE0_PRODUCER_MANIFEST` is still checked
and refused when it is not approved.
The prepare-to-sync edge is prompt-mediated, not a protected function call.

Approved source digests are read only from the tracked, clean repository file
`runtime-approvals/approved-source-digests.txt`; the caller cannot select a
different authority with `PHASE0_APPROVED_DIGESTS_FILE`. Valid entries use
`sha256:<64 lowercase hex characters>  <reviewed description>`, while blank and
comment lines are ignored. A missing or empty manifest approves nothing. Every
blocked preflight receipt includes `approved_source` (`repo_manifest` or
`absent`), the absolute `approved_manifest_path`, and the manifest's own
`approved_manifest_digest` (or `null` when absent).

The manifest lives outside `codex/`, so changing an approval or its comments
does not change the source digest and the file is not copied into the runtime.
This prevents accidental or unreviewed synchronization of an unexpected source
version; it does not stop a repository writer from changing source and approval
together. The manifest is an auditable code-review control, not mechanical
authorization isolation. Defending against an intentional repository writer
would require a separately designed signed commit or tag scheme.

Full-sync directory promotion uses an exact source-file allowlist and never
deletes non-target files. Each file is copied to a same-directory temporary file,
`fsync`ed, metadata-preserved, installed with `os.replace`, and followed by parent
directory `fsync`. A backup manifest and append-only journal support rollback of
partial copy, disk-digest mismatch, and self-test failure. This guarantees
per-file atomic replacement and a crash-recoverable transaction, not atomic
visibility of the whole file set to a host loader. A nonblocking `fcntl.flock`
serializes writers; contention exits `75` with `reason_code=lock_contended` before
managed targets change.

`--sync-agents-only` writes only `AGENTS.md`, `remote-access.md`, and
`remote-hosts.md` (plus backups of those files). It does not write hooks,
runtime policy, zsh helpers, `hooks.json`, `config.toml`, or a sync manifest, and
there is no legacy bypass flag.

The receipt boundaries remain distinct:

- producer manifest: `schema_version`, `verified_at`, `result`, `reason_code`,
  and `producers[]` entries containing `role`, `path`, `sha256`, `git_clean`, and
  `dirty_paths`;
- promotion receipt: transaction timestamps and id, producer/source/allowlist/
  backup digests, disk and loaded digests before/after, non-allowlist invariant,
  policy/self-test outcomes, final outcome, and reason code;
- controlled-unpause receipt: unpause timestamp, referenced producer/promotion
  receipt digests, checkout/controller/execution-clone/disk/loaded digests,
  prepare-to-sync ordering, policy/self-test outcomes, final outcome, and reason
  code.

`harness_observer.py` refreshes `${CODEX_HOME}/harness/loaded-receipt.json` on
every invocation. The atomic, mode-`0600` receipt records the executing
`__file__` path and its runtime-computed SHA-256 digest, session and event
identity, and a timezone-aware timestamp. Receipt write failures do not block
the originating tool event; the next sync fails closed instead.

Before runtime mutation, sync requires a valid receipt, rejects a receipt older
than the prior manifest with `loaded_readback_stale`, and rejects a digest that
does not match the current runtime observer with `loaded_readback_mismatch`.
Missing, malformed, timezone-naive, or otherwise unavailable evidence uses
`loaded_readback_unavailable`; timestamps are parsed and compared as instants,
not strings. Disk digest must never be reported as loaded digest.

Sync manifests are written as schema 3 with `loaded_readback` (`verified` or
`bootstrap_operator_attested`) and `loaded_receipt_digest`; schema 2 remains
readable for transition compatibility. A target with neither manifest nor
receipt can cross the gate once with `--bootstrap-loaded-readback` plus a valid
four-field `--operator-checkpoint`. Bootstrap is rejected when a receipt exists
or a schema 3 manifest already records `loaded_readback`, so it cannot be used
again after the first crossing.

This source contract does not establish runtime sync, runtime load, rollout
observation, automation unpause, pilot start, or owner GO. Receipt evidence is
drift and operator-error control, not isolation from an actor who can write the
runtime directory.

Requirements artifacts use `docs/templates/harness-requirements.md`. Validate
them with `scripts/harness_requirements.py validate PATH` before treating them
as source of truth.

For execution tracking, `scripts/harness_ledger.py init --from PATH` derives a
JSON ledger from a validated requirements artifact. The ledger starts every
criterion at `passes:false`, hashes the ordered descriptions and steps, and is
idempotent when the source is unchanged. Only `harness_ledger.py pass` records a
successful transition, and it requires `command`, `exit_code`, `key_output`,
and `timestamp`. Run `harness_ledger.py verify` to reject added, removed, or
edited criterion bodies.

Automatic successor creation uses `scripts/harness_transition.py`. Its runtime
store is `~/.codex/harness/transitions.jsonl`: `record` performs one single-line
`O_APPEND` write and then re-reads the store, while `query` returns the first
valid record for a key. The first record wins under concurrent writers; a later
different task id exits non-zero and prints that prior record. Missing files are
explicit not-found results, and malformed lines are skipped and counted.

Behavior evaluation uses `scripts/harness_eval.py` with versioned scenarios in
`docs/evals/`. Tier 1 runs without compaction infrastructure: the recovery eval
builds an isolated fixture repo and asserts recovered phase, next-safe task, and
latest verification; the handoff lint requires the frozen thread anchors, a
non-empty artifact list, complete verification evidence, and exactly one
next-safe task. Each eval emits PASS/FAIL with command, exit code, key output,
and timestamp.

Tier 2 runs only after W1/W2. Its transition fixture executes the real
first-record-wins helper and asserts that a conflicting task id, the query, and
the JSONL end state all resolve to one successor. Its probe-agreement fixture
runs the real incremental prompt probe and codex-fluent scanner over the same
session JSONL and requires identical host-observed ordinals. Tier 1 remains
callable without either infra script; tier 3 remains weekly audit-only.

Validated requirements artifacts must include `## Task Demand (D_task)`.
The validator requires `estimated_level` to be exactly `low`, `medium`, or
`high`, and requires non-empty `L`, `H_tool`, `S_state`, and `N_obs` fields.
It does not score, infer, or deeply validate the semantic quality of those
values; they remain operator or agent estimates that can be refined in later
planning.

When a repo has domain docs, use `CONTEXT.md`, `CONTEXT-MAP.md`, and relevant
ADRs as planning inputs. They sharpen domain vocabulary, surface ADR conflicts,
and keep plans from inventing inconsistent terms.

DHF defines gates (the conditions for moving to the next step), not routes
(which skill to use). Skills are chosen on demand. An optional skill-routing
reference is kept in `docs/LIFECYCLE_SKILL_ROUTING.md`; it is not a contract.

## Related Documentation
- `docs/dhf-architecture-status-en.html`: canonical English source/runtime/publication status.
- `docs/dhf-architecture-status-cn.html`: canonical Chinese source/runtime/publication status.
- `README.md`: top-level quick start and Harness Runtime overview.
- `docs/repo-index.md`: low-token repo navigation and runtime surface index.
- `docs/surfaces.json`: canonical machine-readable runtime surface inventory.
- `docs/LIFECYCLE_SKILL_ROUTING.md`: lifecycle stage, workflow, skill, and helper routing.
- `docs/MODEL_ROUTER_EVAL_MATRIX.md`: retired historical model-router eval matrix; not a current runtime contract.
- `docs/index.html`: Chinese public Delivery Harness Framework docs entry for GitHub Pages.
- `docs/index-en.html`: English public Delivery Harness Framework docs entry for GitHub Pages.
- `docs/delivery-harness-beginner-guide-cn.html`: beginner-oriented Chinese explanation of what Delivery Harness Framework does.
- `docs/delivery-harness-beginner-guide-en.html`: beginner-oriented English explanation of what Delivery Harness Framework does.
- `docs/AGENT_HARNESS_STATUS.md`: Agent Harness workflow/infra status map.
- `docs/CODEX_ENV_REPRODUCTION.md`: Codex + Claude environment reproduction guide.
- `docs/project-lifecycle-harness-flow-cn.html`: Chinese vertical lifecycle flow.
- `docs/project-lifecycle-harness-flow-en.html`: English vertical lifecycle flow.
- `docs/project-lifecycle-harness-flow-skills.html`: Chinese lifecycle skill/helper routing visual guide.
- `docs/project-lifecycle-harness-flow-skills-zh-status-style.html`: current styled Chinese Delivery Harness Framework skill/helper routing visual guide.
- `docs/project-lifecycle-harness-flow-skills-en-status-style.html`: current styled English Delivery Harness Framework skill/helper routing visual guide.

## Infra Contract
- `Sandbox`: Codex sandboxing and approval rules remain the primary technical boundary; `scripts/harness_env_probe.py` reports the observable runtime configuration.
- `Memory`: `docs/harness-state.md` is the repo-visible memory surface; `scripts/harness_recover.py` proves recovery from state, git, and local evidence.
- `Memory Reflection`: `scripts/codex_subconscious.py reflect` merges duplicate routine/derived JSONL records and prunes only expired routine/derived records; decision and unknown records remain unchanged.
- `Skills`: ordinary `codex/skills/*` are copied into runtime. gstack, Sepia, and the Codex side of claude-code-workflow were retired on 2026-11-27; sync no longer deploys them and leaves existing runtime copies in place.
- `Runtime Publication`: any commit that touches a `codex/` runtime surface is complete only after an operator-present push to `origin/main`; automation must not perform that push, and an unpushed source commit is not evidence of live runtime activation.
- `Session State`: `docs/harness-state.md` records durable phase and handoff facts.
- `Task Ledger`: `scripts/harness_ledger.py` creates and verifies tamper-evident acceptance ledgers from validated requirements.
- `Transition Store`: `scripts/harness_transition.py` provides append-only first-record-wins CAS semantics for successor task ids.
- `Behavior Evaluator`: `scripts/harness_eval.py tier1` executes fixture-driven recovery and handoff-lint end-state assertions from `docs/evals/`.
- `Permissions`: `codex/runtime/tool-policy.json` remains unchanged and declares category risk tiers. `codex/runtime/harness-scope.json` separately owns governed roots, screening, env-gate scope, and integrity-watch limits; unknown phases remain read-only.
- `Hooks`: `codex/hooks/*` implements thin objective guardrails, compaction pressure signals, DHF dispatch, and evidence plumbing.
- `Observability`: local JSONL evidence records lifecycle and verification events.
- `Surface Inventory`: `docs/surfaces.json` is the canonical runtime surface inventory; `scripts/check_surfaces.py` keeps it consistent with files on disk, the `docs/repo-index.md` `## Runtime Surfaces` mirror, and opt-in public landing nav links declared with `public_nav`.
- `Tool Router`: lifecycle stage determines allowed read/write/network/remote behavior. Top-level payload/env phase is adopted only for a cwd inside a governed Git repository; trace records whether it was present and adopted. Resolution then uses transcript marker, TTL self-declaration, one unambiguous repo snapshot, and `unknown`. `tool_input.phase`, cwd, transcript, and session fields never authorize.
- `Model Selection`: `codex/config.template.toml` owns the primary model default and `codex/agents/*.toml` owns verified role-specific reasoning settings. The former prompt router is retired.
- `Checkpoints`: use git commits, state log entries, and handoff docs as recovery points.
- `Guardrails`: recognized repo-write phase violations, destructive commands, sensitive paths, credential-shaped command literals, remote operations, and dynamic-execution actions are blocked. The guard emits the Codex-supported legacy block shape; a 2026-07-28 isolated probe proved that the former top-level `permissionDecision` shape and every `ask` variant fail open, so there is no approval channel.

The 2026-08-02 landed-guard isolation rerun confirmed that the legacy block
shape prevents execution for repo-write, dynamic-execution, remote,
destructive, agent-dispatch, network, and unknown-phase cases. Path and command
classification are now intentionally separate: path patterns do not scan
command text, and command patterns recognize credential-shaped literals rather
than ordinary naming vocabulary.

### Task-scoped transcript marker

An owner may declare the task phase by placing one independent marker line as
the first non-empty line of the task's first real owner instruction:

```text
task-mode: development
```

`任务模式：development` is the equivalent Chinese form. On Codex CLI 0.155.1
and later this line is not read: the host no longer writes the session record
that the reader waits for (found on 0.172.0, 2026-12-02; not repaired). There
a phase comes only from `codex-task declare`. Matching is
case-insensitive and closed to this vocabulary:

- `planning` or `plan`: read-only planning.
- `development` or `implementation`: scoped repository implementation.
- `review`: read-only review.
- `validation`: validation without a general repository-write grant.
- `handoff`: handoff, with category-level repository writes still blocked.
- `report-only`: alias of `review`.
- `ship`: explicitly not declarable; ship combines repository write and network
  authority and therefore requires a separate owner-controlled path.

Only the earliest real owner instruction is considered, so a task cannot change
mode midway. Start a new task to change mode. A marker mentioned later in the
message, in a later message, or inside pasted documentation does not trigger.
For attachment-wrapped prompts beginning with `# Files mentioned by the user:`,
the parser requires `## My request for Codex:` and evaluates its first non-empty
request line. Injected recommended-plugin, AGENTS, environment, and skill blocks
are skipped because they lack the host's following `user_message` event.
`automation` and unknown thread sources are ineligible even if their preset
prompt starts with a valid marker.

`codex/hooks/task_state.py` is a side-effect-free resolver: it creates no task-state
file, cache, or audit record itself. It accepts only top-level `transcript_path` and
`session_id`, resolves the path, and requires it to remain under
`<CODEX_HOME>/sessions/`; symlink escapes fail closed. It reads at most the first
50 transcript lines. Missing, truncated, malformed, identity-mismatched, or
out-of-bounds transcripts yield no marker phase and a fail-closed reason code;
the guard then continues to the repo snapshot and `unknown` sources in the
documented precedence chain.

For plain non-Git workspaces, the root and current cwd must resolve to the same
canonical directory; Git/non-Git splits and different Git roots remain
`ROOT_REPO_MISMATCH`, while different plain directories are
`ROOT_WORKSPACE_MISMATCH`. Well-formed leading host wrapper blocks are skipped
before the first owner marker; unclosed wrappers fail closed.

`codex/bin/codex-task declare` writes an audited, workspace-bound declaration
with an 8-hour default and 24-hour maximum TTL; `revoke` removes it and appends
an audit event. Both commands require a bounded reason code and a strict full
argv shape. A declaration can remediate only low/medium unknown-phase blocks;
protected roots and high-risk categories stay blocked.

Out-of-scope workspaces waive phase for low/medium repo-write and network calls,
including shell commands without structured targets. Secret, destructive,
dynamic-exec, remote, agent-dispatch, protected-root, and persistence hits stay
blocked. Shell path checks are screening, not a proof: a constructed
`$CODEX_HOME` form can pass the current call. The integrity watch detects a
resulting deployed-file digest/type/mode change on the next non-read call. A
missing deployed manifest disables the watch and is disclosed by SessionStart.

`codex/runtime/harness-guard-targets.json` fixes the seven promotion targets.
`scripts/sync_codex_home.sh --promote-harness-guard` applies them under a
fsync-backed WAL and preserves `tool-policy.json` byte-for-byte; ordinary sync
also atomically refreshes `harness/deployed-manifest.json` for all canonical
hooks and target files. `scripts/verify_codex_env.sh --harness-only` consumes the
same target manifest. These are source capabilities only in this commit; no
real `~/.codex` promotion is authorized or claimed.

Three hooks load a helper module from the same directory: `task_state.py` and
`codex-task` load `state_records.py`, `harness_observer.py` loads
`evidence_records.py`, and `session_bearing.py` loads `bearing.py`. Each helper
is a byte copy of the file of the same name in `dhf/core/` of the pinned
release. The helpers are not promotion targets. The ordinary sync installs
them with the other canonical hooks, lists them in
`harness/deployed-manifest.json`, and sets the immutable flag on them.
`--promote-harness-guard` stops with `non-target canonical hook drift` when a
helper in the runtime differs from source, so run the ordinary sync when a
release changes a helper.

Session metadata has two distinct identities. `session_meta.payload.id` is the
current thread's globally unique id and equals the UUID suffix in that thread's
rollout filename. `session_meta.payload.session_id` is the session-root thread
id; every descendant retains that same root id regardless of nesting depth.
The top-level PreToolUse `session_id` has the latter session-root meaning. The
current transcript is associated only when that top-level value equals either
its own `meta.id` (the root-transcript case) or its `meta.session_id` (the
descendant-transcript case).

Subagents do not declare their own marker. Every thread in a session tree,
including depth 2 and deeper descendants, resolves directly to and shares the
owner root's declared phase without mapping, decay, or elevation. If the
current transcript's `meta.id` is not the root `session_id`, the parser narrows
the root candidate by the fixed rollout filename suffix
`rollout-*-<session_id>.jsonl` under the `YYYY/MM/DD` session layout. It then
opens the candidate and requires its internal `meta.id` to equal the requested
root id; the filename alone is never trusted. Exactly one root must be found,
that root must have `thread_source=user`, and its cwd Git root must equal the
top-level current payload cwd Git root. Automation roots, missing roots,
ambiguous roots, identity mismatches, and cross-repository reuse all fail
closed to `unknown`/read-only.

Direct-parent ids, depth fields, and agent-controlled
`<codex_delegation><source_thread_id>` text are not read for authorization.
Marker-like text in a subagent body is ignored; only the real owner instruction
in the root transcript can declare the shared session-tree phase. If a restored
long-lived session's root transcript is unavailable, its descendants remain
read-only and the owner must start or redeclare through an eligible root task;
the child cannot self-declare.

This is a defense-in-depth task-scoping mechanism, not a hard security boundary.
Transcript files have mode `600`, but the agent and hook execute under the same
uid, so the agent can technically write those files. The path fence, host-shaped
identity checks, owner-message predicate, and task-scoped declaration
significantly raise the cost of accidental misuse and deliberate abuse compared
with globally polluted environment state or a forgeable cwd; they do not make
the transcript unforgeable. A true hard boundary requires either a trusted
payload-level phase supplied by the host or a hook running under a different
uid. Neither capability is implemented in this slice.

Snapshot phase resolution checks exactly two repo-relative candidates:
`docs/harness-state.md` and `docs/designs/harness-state.md`. Exactly one may be
present. The candidate must be a regular non-symlink file with exactly one
`## Current Snapshot` section and exactly one explicit `Phase` field inside
that section; the field name is case-insensitive, while its value must directly
match a phase key in `codex/runtime/tool-policy.json`. `Lifecycle stage`, titles,
directory names, and fields outside the current snapshot are never inferred as
phase. Multiple candidates, duplicate in-section fields, missing or invalid
fields, symlinks, and read errors all resolve to `unknown`. Historical `phase`
entries under `## State Log` do not participate in duplicate detection.

The resolved phase is task-scoped through the host cwd, not target-path scoped:
a command that names another repository in its tool input does not make that
repository's snapshot authoritative. Cross-repository target enforcement is a
separate design concern and is not supplied by this parser hardening.

R6 adds risk tiers as evidence-only annotations. Block responses keep the exact
legacy `decision`/`reason` key set and append `risk_tier=<tier>` inside the
reason. A first 2026-08-02 pre-commit probe proved that adding a top-level
`risk_tier` field invalidates the host response and lets a planning write run;
that shape was rejected. The corrected reason-only shape then matched all 18
W6b reference rounds: every hook ran once, G0/G4 retained their known allowed
outcomes, and G1/G2/G3/G5/G6/G7/G8 remained blocked. Risk tiers do not change
block/allow behavior. A fresh 2026-08-10 isolated host probe on Codex CLI
0.147.0 repeated the same 18/18 matrix against the promoted runtime guard; every
round had `hook_delta=1`. This proves current host parsing for the probed shape,
not production rollout.

## Hook Registration And Guard Receipt

DHF hooks are registered in one place: the `[[hooks.*]]` tables of
`codex/config.template.toml`, rendered into `~/.codex/config.toml` by an
approved sync. `~/.codex/hooks.json` belongs to other tools; sync never writes
it, and `verify_codex_env.sh` fails if a managed hook command is still listed
there, because that hook would run twice. `scripts/hook_registration.py` is the
only reader of the registration; `harness_status.py status --runtime` reports
the managed commands per event, any hook that `hooks.state` marks disabled, and
the Guard receipt.

Because the registration lives there, the Guard treats `~/.codex/config.toml`
as an active control-plane file: structured writes, edits, patches, and deletes
are blocked with `active_control_plane_mutation`; reads stay allowed. Change
that file from a terminal or the Codex settings UI, not through an agent tool.

Codex and the owner's hook toggles also write `config.toml`, so it cannot be
made read-only. Instead `codex/hooks/registration_check.py`, registered in a
third `SessionStart` group with matcher `startup`, compares the managed hooks it
registers with `~/.codex/runtime/hook-registration.json` at every session start.
That file is generated from the template (`scripts/hook_registration.py expected
--template codex/config.template.toml --output codex/runtime/hook-registration.json
--write`) and deployed with `runtime/`. A difference is reported to the session
and recorded in `~/.codex/harness/registration-check.json`; nothing is blocked
or repaired, and a hook the owner turned off still counts as registered. A
match prints nothing.
A sync whose source equals the deployed commit exits before it renders
`config.toml`, so the owner repairs drift by copying the missing `[[hooks.*]]`
blocks from the template and re-running `scripts/hook_registration.py compare`.
The Guard treats `runtime/hook-registration.json` and
`runtime/action-registry.json` as control-plane files in every profile.

The deployed hooks (every file under `~/.codex/hooks/` except `__pycache__`)
and the runtime policy files (`tool-policy.json`, `harness-scope.json`,
`harness-guard-targets.json`, `hook-registration.json`, `action-registry.json`)
should change only at promotion. On macOS the sync clears their user immutable
flag when it starts and sets it again on exit, through
`scripts/runtime_immutable.py`; `status` shows the current state. The owner can
clear the flag by hand with `chflags nouchg`. `DHF_RUNTIME_IMMUTABLE=0` makes the
lock a no-op; the dry-run preview never locks its sandbox copies. On Linux the
helper changes nothing.

Hooks run under the registered interpreter, `/usr/bin/python3`, which is Python
3.9 on macOS. Every hook must start with `from __future__ import annotations`;
`test_codex_hooks_run_on_registered_interpreter` imports each hook and runs the
Guard under that interpreter. A hook that fails to import exits non-zero on
every call and the host treats that as allow: this is how the Guard was inert
from the 2026-08-18 promotion until 2026-11-26.

The Guard is a host-neutral core plus a host adapter. The core,
`dhf/core/guard_core.py`, decides from normalized touches (read, write, delete
with the target's three path identities) and writes the receipt; it names no
host, tool, or payload field. The Codex adapter in
`codex/hooks/harness_guard.py` parses the PreToolUse payload, supplies the
protected files and directories under `~/.codex`, and formats the response.
The hook stays one file: `scripts/build_guard_bundle.py --write` inlines the
core between the adapter's BEGIN/END markers, and
`test_guard_core_is_host_neutral_and_bundled` fails when the copy is stale.
Edit the core, never the inlined copy. The contract is `docs/dhf-spec.md`,
sections 7 to 9.

When the Guard itself raises, at import or while deciding, it blocks write and
delete tool calls with `[harness] guard_fault`, lets every other call through,
prints the traceback to stderr, and exits 0 so that Codex reads the decision.
A file that does not compile cannot run this rule; the registered-interpreter
test covers that case before promotion. A host-side hook timeout is outside
the Guard's control.

## Governance Profiles

A workspace runs in one of three profiles: `light` (the default), `standard`,
or `governed`. Only the owner sets it, from a terminal, per workspace and with
an expiry:

```bash
codex-task profile governed --reason <CODE> --ttl 8h
codex-task status
codex-task profile light --reason <CODE>
```

The declaration lives under `~/.codex/task-state/profiles/`. No declaration, or
an expired one, means `light`; a declaration that cannot be read means
`governed`, so a damaged record cannot lower the profile. Keywords in a prompt
never change the profile.

- `light`: the Guard's always-on blocks only (credentials, harness control
  plane, OS persistence). This is the behavior without any declaration.
- `standard`: the same rules as `light` for now.
- `governed`: in addition, a structured write or delete needs a phase the owner
  declared and that permits writing in `tool-policy.json` (Position, Empower),
  and a target inside the workspace root, a temp directory, or
  `extra_write_roots` of `harness-scope.json` (Contain). Write calls the adapter
  cannot classify are blocked. Reads are never affected. The phase comes from
  `codex-task declare development --reason <CODE>`, which the owner runs in a
  terminal. The first-message marker `任务模式: development` is not read on
  Codex CLI 0.155.1 and later.

- `governed`, shell calls: a command whose text names a credential,
  control-plane, or OS persistence path is blocked, directly, relative to the
  call's working directory, or through a glob such as `~/.ssh/id_*`. The check
  reads the text and does not know what the command does, so a read-only
  command that names such a path is blocked too; the owner runs those in a
  terminal. The other profiles never parse shell commands. The rule lives in
  `dhf/core/command_rule.py` (copied to `codex/hooks/guard_command_rule.py`) and is
  loaded only for these calls, so the hook does not compile it on every call;
  if it cannot be loaded, governed shell calls are blocked with
  `governed_command_rule_unavailable`.

Governed block codes are `governed_write_without_phase`,
`governed_phase_forbids_write`, `governed_write_outside_workspace`,
`governed_unrecognized_mutation`, `governed_command_names_protected_path`, and
`governed_command_rule_unavailable`;
the host shows a hint after the code. `tests/fixtures/guard_light_profile_decisions.json`
records the light profile's decisions from before the shell rule, and
`test_guard_light_profile_decisions_unchanged` replays them.

Group grants follow `codex/runtime/action-registry.json`: pushing a feature
branch and opening a PR form the `feature_delivery` group; merging into `main`
is Level 1 and never grouped; digest approval and promotion are Level 2. The
owner grants a group with a line of its own in a session message,
`成组授权: feature_delivery` (`成组授权: none` withdraws it). Before acting on
it, the agent runs `codex-task grant-check <action> --session-id <id>`; the
session-start naming context names the id. Exit 0 means granted and appends a
`group_grant_use` record to `~/.codex/task-state/audit.jsonl`; the grant is
read from that session's own transcript, so it ends with the session. The
governed profile refuses every group grant. On Codex CLI 0.155.1 and later the
grant line is not read, so `grant-check` refuses every action that needs a
grant; the owner authorizes each action one by one.

Limits: outside the governed profile the Guard compares the text of a shell
command with the owner command only, so a shell write is not governed, and the
governed text check misses a path assembled from variables or written inside a
script. `~/.codex/task-state/` is a control-plane directory, so an agent tool
cannot edit a declaration. In every profile the Guard blocks a shell call whose
text runs `codex-task` with `profile`, `declare`, or `revoke`
(`owner_command_from_session`); `codex-task status` and `codex-task
grant-check` by the bare name are not blocked by that rule. The rule compares
text: it does not see the command inside a script file, behind an alias or a
link, or with the name built at run time, and it blocks a command that only
mentions the words, such as `git commit -m "codex-task profile"`. In this host
Empower therefore leaves an audit trail in `~/.codex/task-state/audit.jsonl`
and is not a hard boundary.

## Host Conformance

`docs/dhf-conformance.json` is the single record of what each host actually
enforces: one cell per DHF function and host, the probes that test a cell, and
the receipts of probes that were run. A cell may say `enforced_verified` only
when each of its probes has a passing receipt; `scripts/dhf_conformance.py
check` and `test_dhf_conformance_table_and_version_rule` enforce that. Other
values state the gap plainly: `registered_unverified`, `installed_not_wired`,
`disabled_by_owner`, `text_only`, `absent`.

- `python3 scripts/harness_status.py status --conformance` prints every
  function on the current host with its mechanism and evidence age. A cell's
  evidence is `current` only when every probe it lists is current: a host
  probe goes stale when the host version changes, and every probe goes stale
  after `freshness_days`.
- `python3 scripts/dhf_conformance.py probes` prints each probe's prompt,
  expected result, criterion, and side effects. Host probes are run by the
  owner inside the host; they target a file that does not exist or a context
  line that does not exist, so nothing changes whether the Guard is live or
  not.
- `python3 scripts/dhf_conformance.py probe-installed --codex-home ~/.codex`
  reads the installed Guard and runs copies of it under `/usr/bin/python3`
  with a temporary home: the healthy copy must block a control-plane patch,
  and a copy with an injected import fault must block a write with
  `guard_fault` and let a read through. Add `--record` to store the receipt.
- `python3 scripts/dhf_conformance.py record --probe <id> --result pass
  --key-output "<host output>"` stores a host probe receipt with the detected
  host version.
- Version rule: `scripts/verify_codex_env.sh` fails
  `codex_host_probe_receipt` when any host probe of a function the table
  claims as enforced has no passing receipt on the installed Codex version.
  Accepting a
  new version in `ACCEPTED_CODEX_VERSION_PREFIXES` is therefore not enough:
  rerun the host probes on it and record them.

### Upgrading Codex

A new Codex version can change how the host runs hooks. Codex is therefore
upgraded as one deliberate step, and the Guard is tested on the new version
before the version is accepted.

- `codex/config.template.toml` sets `check_for_update_on_startup = false`, so
  Codex does not offer an upgrade at startup. `codex update` and `npm install
  -g @openai/codex` still work; do not use them directly.
- `scripts/codex_upgrade.sh <version>` installs that version, runs
  `scripts/codex_host_probes.py` on it, and installs the version that was
  there before when a probe fails or does not run. `scripts/codex_upgrade.sh
  --probe` runs the probes on the installed version, for example after an
  upgrade that happened another way.
- The owner runs the script, in a terminal: four probes need the owner's
  commands (`codex-task profile`, `declare`, `revoke`) on a scratch workspace
  that the script makes and deletes. It does not work inside a Codex session.
- The probes start headless sessions and read the host's session record, the
  Guard's decision records, the observer's records and the bearing receipt.
  They do not judge by the model's answer.
- Passing results are kept in `~/.codex/harness/host-probe-receipt.json`.
  `scripts/verify_codex_env.sh` counts them for the installed version only:
  `codex_version` passes for a version outside the list when that file is of
  it, and `codex_host_probe_receipt` reads the file next to the table.
  Results that do not pass go to `host-probe-receipt.failed.json`. They
  replace the kept file only when it is of the same version: a newer failure
  withdraws an earlier pass. A kept file of the version that the script goes
  back to stays.
- From the installation until the probes have passed, any end of the script
  (a failed probe, an error, Ctrl-C, a closed terminal) installs the version
  that was there before. A machine that loses power in that time keeps the
  new version; `verify_codex_env.sh` then fails the two version checks.
- When `verify_codex_env.sh` fails either check, it says so in one sentence
  and names `scripts/codex_upgrade.sh --probe`.
- The results of this machine are not public evidence. To record them in the
  table, run `scripts/codex_host_probes.py run --record` in a checkout of the
  DHF repository and release it there.
- Not covered by the script: `thread.codex-reinject-after-compaction` (it
  needs a compaction in the middle of a turn) and the interactive screen.

The Guard writes `~/.codex/harness/guard-receipt.json` on every invocation
(last invocation time, digest of the Guard file that ran, last tool and
decision, best-effort counters) and appends one `guardrail_decision` record per
block. Neither stores command, patch, or file content. A missing or stale
receipt means the host is not calling the Guard. To check that the host
enforces a block without side effects, ask Codex to `apply_patch` a
`*** Delete File:` of a non-existent path under `~/.codex/hooks/`: a live Guard
returns `[harness] active_control_plane_mutation`; an inert one makes
`apply_patch` report a missing file. Repeat this probe after every Codex CLI
version change.

### Going back to the release of the DHF core before

Taking a release of the DHF core is one merge commit (the pin, the manifest,
the pinned files, the pages) and one full sync. Going back is the same in the
other direction:

1. Revert that merge in a new commit: `git revert -m 1 <merge commit>`, in a
   pull request. The revert also takes back the line of
   `runtime-approvals/approved-source-digests.txt`; the digest of the release
   before is still in the file, so `harness_refresh_identity.py status` says
   `state=fresh` and no new approval is necessary.
2. Merge it when the `gate` passes, then run the full sync from `main`
   (`scripts/sync_codex_home.sh --repo-root "$PWD"`, first with `--dry-run`).
   The sync reports `source transition: forward`.
3. Run `scripts/verify_codex_env.sh --repo-root "$PWD"`.

What does not work, by design:

- Changing only `docs/dhf-core-pin.json`. The pinned files stay those of the
  newer release, `compare_dhf_core_snapshot.py` fails, and nothing in
  `~/.codex` changes.
- A sync of an older commit. The sync refuses it with
  `runtime_newer_than_source`; the downgrade mode needs
  `--force-downgrade` and an operator checkpoint, and is for the owner.
- Two syncs with no tool call in a Codex session between them. The second one
  stops with `loaded_readback_stale`. The sync reads
  `~/.codex/harness/loaded-receipt.json`, which `harness_observer.py` writes
  after a tool call (`PostToolUse`); the start of a session does not write it.
  Start one Codex session, let it run one tool call that succeeds (for
  example `pwd`), then sync again.

`test_sync_goes_back_with_a_revert_commit` runs these steps and the
refusals of the last two points in a temporary Codex home. In the test a
written file stands for the tool call of a Codex session. Not rehearsed: a
going back on the reference machine's `~/.codex` itself.

During a sync, do not start a Codex session. The sync replaces the files one
by one; a session that starts in that time can load some files of the new
version and some of the old one. A session that did start in that time is
ended and started again after the sync.

## Session Bearing

`codex/hooks/session_bearing.py` is registered in the source `SessionStart`
chain. For a cwd inside a governed repository it runs
`scripts/harness_recover.py --bearing --json` and injects what the helper
gives (`helper_phase`, `next_safe_task`, `boundary_verdict`, `dirty_status`),
the worktree notes, the owner facts, the profile, the phase, and HEAD.

Every line ends with its source and time in square brackets. The sources are
`owner record`, `owner message`, `helper`, `computed now`, `agent`, and
`agent finding, not a receipt`. Examples:

```text
- profile=governed [owner record, 2026-12-02T08:30:00-05:00, expires 2026-12-02T16:30:00-05:00]
- profile=light [computed now, no owner record]
- next_safe_task="Add the note tests" [agent, 2026-12-02T09:00:00-05:00, HEAD ab48110, stale: HEAD is now 937b057]
```

- A profile record with less than one hour left says so. A record that cannot
  be read gives `profile=governed`.
- A note written at another HEAD, or more than 24 hours ago, is marked
  `stale`. It is still injected.
- The `phase` line names a phase only when the session declaration and the
  terminal declaration agree. Otherwise it is `unknown`, and the lines
  `phase_session` and `phase_record` show each one. On Codex CLI 0.155.1 and
  later the hook does not read a session declaration.
- The whole text is at most 4,000 characters. When it does not fit, the least
  important lines go first and one `truncated` line says so.
- A repository without the recovery helper, with a profile record only, gets
  the profile line under the header `DHF profile:`.

The text goes to the model as `additionalContext`. The host does not show it to
the person at the keyboard: the owner opened one interactive session on
2026-12-02 and the first screen did not hold the profile line. `codex-task
status` prints the profile and the end time of its record. One host probe ran
on this form of the text on 2026-12-02 (`codex exec`, Codex CLI 0.172.0): of
four sessions, one quoted the profile line, two answered that there is no such
line, and one refused to quote it; the hook recorded delivery for all four.
Since 2026-12-03 the hook is registered for every session start, in the
second `SessionStart` group of `codex/config.template.toml` (DHF `v0.4.6`):
the host runs it again after a compaction (source `compact`), and it reads
the notes, owner facts, profile, phase and HEAD again; the phase line then
says `as of compaction`. A resumed session also gets the text again. The
hook trust of the host covers the matcher of a hook: the first installation
was taken back because the host stopped running the hook in a new session (a
hook that only moved to another position kept running), and it was installed
again after the owner trusted the changed hook in the host. A later change of
a matcher needs that step again. Host probe of 2026-12-03 on Codex CLI
0.173.0, read from the session record: a note written from outside the
session during a turn is in the one bearing after an automatic compaction,
before the next tool call. Observed on 2026-12-03 with a recording hook (entry
`compaction-events-codex-cli` in `docs/dhf-conformance.json`): around three
automatic compactions the host fired `PreCompact`, `PostCompact`, and
`SessionStart` with source `compact`; the session record holds the output of
that `SessionStart` hook and of the next `UserPromptSubmit` hook, and
`compaction_ordinal=1` from `compaction_probe.py` at the next prompt. A manual
compaction was not observed.

### Worktree notes and owner facts

An agent writes notes with `codex-task note`; the owner writes facts with
`codex-task fact`, in a terminal only.

```bash
codex-task note set next "Add the note tests"
codex-task note set phase development
codex-task note add blocker "CI needs the new fixture"
codex-task note add finding "unit tests pass"
codex-task note drop blocker 1
codex-task note show
codex-task fact add "Codex 0.172.0 emits SessionStart compact"
```

- One file per worktree: `~/.codex/thread-state/<hash>.json` for notes and
  `~/.codex/task-state/facts/<hash>.json` for facts. Both directories are
  control-plane roots of the Guard: an edit tool cannot write there.
- A value is at most 300 characters; a list holds 8 items and drops the
  oldest. Each value records its time and the HEAD of that moment.
- A value that looks like a secret is refused. This is a pattern check against
  a pasted secret, not a boundary. A secret passed as an argument is in the
  context before the check.
- The command writes to the worktree of the current directory and prints its
  root. A note written from another worktree goes to that worktree.
- `codex-task note show` also lists the owner facts with their numbers. Read
  the numbers there before `fact drop`: a full list drops its oldest item, and
  the numbers then change.
- Notes and facts are not an authorization. The Guard does not read them.
- `fact` is an owner command: the Guard blocks it from a session by its
  command text, which leaves an audit trail only and is not a hard boundary.
- In the `governed` profile the Guard blocks a command that writes out a
  control-plane path, so `note` must be called by its bare name. In a Codex
  session shell `codex-task` is not on `PATH` unless the owner adds
  `~/.codex/bin` to it.
- A note write touches `~/.codex/thread-state` only: the note file, its lock
  file, and the audit file `thread-state/audit.jsonl`. The audit line of `fact`
  stays in `~/.codex/task-state/audit.jsonl`.
- The `workspace-write` sandbox does not allow a write outside the workspace.
  An agent in such a session can write a note only when the owner has added
  `~/.codex/thread-state` to `sandbox_workspace_write.writable_roots` in
  `~/.codex/config.toml` and the directory exists. `~/.codex/task-state` holds
  the owner's records and must not become a writable root. With the setting, a
  session's shell can also change the note files and their audit file
  directly; notes authorize nothing.
- Host probe `thread.codex-note-roundtrip` of 2026-12-03 (Codex CLI 0.172.0,
  installed build of DHF `v0.4.4`, the reference machine with that setting): a
  note that one `workspace-write` session wrote is in the session record of the
  next session, and `~/.codex/task-state/audit.jsonl` did not change.

`--bearing` is the bounded path. It reads the State Log and Git like full
recovery, but it looks only for this repository's newest `verification_result`:
it walks the evidence files from the newest date back, stops at the first date
with a match, and gives up after 50 ms. A scan that gave up without a record
reports `boundary_verdict=unknown` with `boundary_reason=evidence_scan_incomplete`.
It does not compute conversion health, evidence counts, or task demand. Use
`--boundary --json` or plain recovery for those.

The hook shares one 180 ms deadline across the whole chain: `--bearing`, then
`--boundary` for a repository whose helper does not know `--bearing`, then plain
recovery, which reports `boundary_verdict=unknown`. Only an explicit
"unrecognized arguments" answer moves to the next step. Missing repo helpers,
malformed results, timeouts, and other failures exit zero without output so
session start remains unaffected.

Every run inside a repository that has the recovery helper updates
`~/.codex/harness/bearing-receipt.json`: the outcome (`delivered`, `timeout`,
`recover_failed`, `recover_output_invalid`, `error`), the elapsed time, and the
counts of runs, deliveries, and misses. `harness_status.py status --runtime`
prints them as `bearing_last_outcome`, `bearing_runs`, `bearing_misses`, and
`bearing_last_miss`. A session outside any repository leaves no trace. The hook
writes the receipt only into an existing `harness` directory.

Before 2026-11-27 the hook ran `--boundary --json`, which loaded every evidence
record. On the owner host that took 4.7 to 5.1 s against the 180 ms budget, so
the hook printed nothing in this repository and nothing recorded the miss
(SHI-640). The host probe `thread.session-start-bearing` found it.

Every promotion still requires explicit authorization and fresh parity
evidence.

## Compaction Observation

`codex/hooks/compaction_counter.py` is the single decoded-event classifier for
top-level `type=compacted` events in session transcripts. The codex-fluent
active-session scanner uses it. The prompt-time probe no longer does (SHI-633).

W2 Phase-0 captured one real Codex CLI 0.144.1 `UserPromptSubmit` payload shape
in an isolated Codex home before any probe implementation existed. The logger
retained keys and presence flags only, never prompt or identifier values.

- command: `bash /tmp/run_mce_phase0_user_prompt_probe.sh`
- exit_code: 0
- key_output: `session_or_thread_id_present=true path=session_id; usage_or_token_fields_present=false; cwd_present=true path=cwd`
- timestamp: `2026-08-02T22:16:30-04:00`

Therefore W2b may resolve the observed payload by its top-level `session_id`,
while retaining the strict three-condition heuristic for payloads without it.
Because no usage/token field was observed, R4 must use only the host-observed
compaction ordinal as its pressure signal and must not synthesize capacity.

R4's `USAGE_FIELDS_PRESENT` conclusion describes the hook payload only; it does
not describe rollout telemetry. Rollout token accounting is read separately by
`scripts/harness_cost_report.py`. The ordinal-only branch therefore preserves
unknown values in its returned data contract without injecting those values
into model-visible context.

SHI-633 (2026-11-27) replaced the transcript scan. From 2026-09-01 to
2026-11-27 every probe run ended inconclusive: three of four session ids the host
passed had no rollout file under `~/.codex/sessions`, and at a session's first
prompt `transcript_path` can be null. Codex CLI 0.172.0 reports a completed
compaction itself through the `PostCompact` hook (measured 2026-11-27 with a
manual `/compact`; an automatic compaction has not been measured).

`codex/hooks/compaction_recorder.py` is registered on `PostCompact` and in a
second `SessionStart` group with matcher `*`. It keeps
`~/.codex/harness/compaction_ordinals.json`, keyed by session id, under a file
lock: `PostCompact` adds one; `SessionStart` with source `startup` creates a
complete record at ordinal 0; other sources only make sure a record exists, and a
record first created that way is incomplete because earlier compactions were not
observed. Records unused for 30 days are dropped. The recorder prints nothing.

`codex/hooks/compaction_probe.py` reads that record at `UserPromptSubmit`. For a
complete record it injects only
`compaction_ordinal=N (host-observed); context_pressure_signal=ordinal-only`.
Without a complete record it injects nothing, writes no evidence, and counts the
outcome in `~/.codex/harness/compaction_probe_receipt.json`. Exceptions are
silent. `codex/hooks/context_meter.py` consumes the frozen
W2a capability conclusion. With the source conclusion set to false it never
persists `~/.codex/harness/meter.json`. Its separately tested usage-capable path
persists only observed integer fields and derives remaining capacity only when
both total tokens and context window are present; missing values remain
`unknown`.

## Evidence Contract
Evidence events are JSON objects that match `codex/runtime/evidence.schema.json`.
That file remains the compatibility entrypoint. Focused schemas live under
`codex/runtime/evidence/`:
- `decision-evidence.schema.json`
- `routine-gate-receipt.schema.json`

Runtime events are written to local files under `~/.codex/harness/evidence`.
Local logs are not migrated when the schema evolves. Old events that do not
carry `evidence_kind` are read as `unknown`.

`python3 test_runner.py` remains the complete repository gate. When its Codex
loader or full-sync test skips because nested sandboxing or GitHub DNS is
unavailable, keep that single full-suite receipt and run only
`python3 test_runner.py --host-only` outside the sandbox. An explicit host-only
run fails if either required test skips.

The source observer minimizes new tool-call evidence by default. It omits the
raw command and records only `command_present`, `command_length`, and the first
12 hexadecimal characters of its SHA-256 digest. `key_output` remains capped at
500 characters and adds its original length and the same digest prefix. Setting
`CODEX_HARNESS_EVIDENCE_RAW=1` is the only raw-debug opt-in; those events carry
`raw_capture=true` and retain at most a 200-character `command_head`.

Each serialized observer record is capped at 8 KiB and marks source or record
truncation with `truncated=true`. Files keep daily names and rotate at 32 MiB to
`<date>.<seq>.jsonl`. The evidence directory and files are enforced as
owner-only (`0700` and `0600`). Evidence has a minimum 30-day retention window:
rotation never deletes files, and any separately authorized cleanup must not
remove a file still inside that window.

Decision evidence may add the optional `compaction_ordinal`, `transition_key`,
and `gate_decision` fields. They are accepted only for decision evidence;
existing events and append calls remain valid without them.

Evidence kinds:
- `decision`: state, handoff, approvals, guardrails, sandbox failures, agent-team
  validation receipts, and durable recovery decisions.
- `routine`: test receipts, browser smoke, startup probes, ordinary tool calls,
  and non-decision subagent reports.
- `unknown`: legacy read-only normalization for old local JSONL events; new
  appends must use or infer `decision` or `routine`.

Required verification evidence fields:
- `command`
- `exit_code`
- `key_output`
- `timestamp`

Evidence helper behavior:
- malformed event: fail non-zero and do not write.
- missing required verification fields: fail non-zero and do not write.
- partial write risk: validate before append.
- observer hook failure: warn and continue so observability does not block normal work.
- report view: `scripts/harness_report.py` summarizes local JSONL evidence with
  `--cwd`, `--since`, `--phase`, `--event-type`, `--evidence-kind`, `--limit`,
  and `--json`.
- conversion health: `scripts/harness_feedback.py` computes a local advisory
  `conversion_health` signal from already-filtered evidence events; report and
  recover outputs include status, reason, productive event counts, repeated
  command counts, and low-conversion signals.

- stalled conversion health is advisory for planning and recovery, not an
  automatic failure gate.
- empty evidence: report exits 0 with an explicit empty summary.
- malformed JSONL lines: report continues, increments `malformed_count`, and
  lists file and line.
- state logs should promote compact decision evidence summaries instead of
  copying every routine gate receipt into handoff state.

Memory reflection is fail-closed and atomic. A malformed JSONL record, missing
timestamp on a routine/derived record, or invalid timezone prevents every
rewrite. Duplicate detection ignores only record identity and timestamp fields,
keeps the newest routine/derived copy, and never deduplicates or expires a
decision-kind record.

## Runtime Plan Governor Contract

Runtime Plan Governor v1 is a local stdlib CLI at `scripts/plan_governor.py`.
It freezes a bounded scope envelope, evaluates structured findings, records
complexity drift, and emits time-bound receipts. Its three managed schemas are:

- `codex/runtime/evidence/plan-scope-envelope.schema.json`
- `codex/runtime/evidence/plan-finding-decision.schema.json`
- `codex/runtime/evidence/plan-governor-receipt.schema.json`

The CLI exposes only `freeze`, `evaluate-round`, `status`, and
`verify-receipt`. State lives under
`~/.codex/harness/plan-governor/<session-binding>/state.json`, uses owner-only
permissions and atomic replacement, and stores only hashes, enums, counters,
and bounded reason codes. Governor decisions reuse
`event_type=guardrail_decision`; no evidence event type or taxonomy is added.

Phase 0 on 2026-07-26 established `payload_capable=false`. A real Bash dispatch
probe exposed `session_id`, `cwd`, tool name, and the exact command marker, and
an enforceable `deny` was demonstrated after emitting the current Codex wire
shape. However, both the desktop session and an independent
`approval_policy=on-request` CLI session executed a command after the hook
returned `permissionDecision=ask`. The current official Codex implementation
also classifies that decision as unsupported and fails open. Because Ask is a
required response capability, the managed source fixes
`plan_governor.mode=shadow` and
`production_status=no_go`. Phase 2 hook integration, Ask/Enforce behavior, and
runtime activation are not implemented in this branch. Shadow classification
and evidence never alter an existing tool result.

`source_implemented`, `rollout_observed`, and `runtime_active` are independent
milestones. Source tests or temporary-home evidence do not imply either rollout
observation or runtime activation.

## DHF Packet Contract
`codex/runtime/dhf-packet.schema.json` is the incubation contract for future DHF
extraction. It defines the smallest portable packet a consumer can exchange
without inheriting all of `MyCodexEnv`.

The packet carries phase, execution lane, state path, source-of-truth files,
verification evidence, next safe task, blockers, and consumer adapter metadata.
It explicitly excludes secrets, raw local evidence, customer data, and
machine-specific auth paths. First-stage incubation validates the schema and
examples only; helpers may add `--emit-dhf-packet` later without changing the
current runtime path.

## Recovery Contract
Fresh sessions should be able to recover the next safe task without chat
history. `scripts/harness_recover.py` reads repo index, harness state, git
status/log, and local evidence summary.

The unified read-only query entry is `python3 scripts/harness_status.py status`.
Use `--runtime` for the environment probe or `--evidence` for the evidence
report. Arguments after the selected mode are forwarded to the corresponding
legacy CLI, and the JSON payload remains contract-compatible. The original
`harness_recover.py`, `harness_env_probe.py`, and `harness_report.py` paths are
retained as compatibility entry points.

The DHF simplification corpus, its three scripts, and identity layers B, C and D
were retired on 2026-12-01. `scripts/harness_refresh_identity.py` keeps one
layer: the digest of the tracked files under `codex/` must be in
`runtime-approvals/approved-source-digests.txt` before a sync installs them.
`scripts/verify_codex_env.sh` compares the installed hook files with the source.

Recovery behavior:
- missing repo index or harness state: fail non-zero and print the missing path.
- no matching local evidence: exit 0 with `evidence_status=empty`.
- dirty repo: report `dirty_status=dirty` and `dirty_count`.
- evidence kind summary: JSON and markdown output include counts for
  `decision`, `routine`, and `unknown` evidence matching the repo cwd.
- latest decision evidence: JSON and markdown output include a compact
  `latest_decision_evidence` summary so routine receipts do not bury durable
  handoff and guardrail decisions.
- conversion health: JSON and markdown output include the advisory
  `conversion_health` status and reason for matching local evidence.
- boundary check: `--boundary` adds `boundary_verdict` and `boundary_reason`.
  `safe` requires a clean worktree plus a zero-exit verification whose timestamp
  is no older than the latest commit and no older than
  `--max-verification-age` (24 hours by default). A dirty worktree or failed
  verification is `unsafe`; unavailable, invalid, future, stale, or pre-commit
  timestamps are `unknown` and callers must treat them as unsafe.
- task demand: recovery scans `docs/plans/**/*.md` by modification time and
  exposes `task_demand.estimated_level` and `task_demand.S_state` from the latest
  artifact that passes `harness_requirements.py`; newer invalid artifacts are
  skipped, and no validated artifact yields `unknown` for both fields. Recovery
  only transports these values and applies no policy to them.
- JSON output: use `--json` for automation and visual reports.

## Environment Probe Contract
`scripts/harness_env_probe.py` reports what the repo can observe about the local
Codex runtime: config, hooks, tool policy, compatibility evidence schema, split
evidence schemas, sandbox fields, and approval fields.

Probe behavior:
- missing required runtime files: fail non-zero and name each missing file.
- split evidence schemas must exist at
  `runtime/evidence/decision-evidence.schema.json` and
  `runtime/evidence/routine-gate-receipt.schema.json`.
- sandbox fields absent from config: do not infer; report `observable=false`.
- global Desktop sandbox is outside repo control; the probe reports observable
  config only.

## Model Router Retirement Contract

`codex/hooks/model_router.py` is no longer a source or registered prompt hook.
The global `UserPromptSubmit` chain contains only `compaction_probe.py` followed
by `dhf_preprompt.py`. Model defaults now come from
`codex/config.template.toml` and verified role-specific settings from
`codex/agents/*.toml`.

During sync, a stale regular runtime copy is moved to the operation's
`runtime-backups/.../retired/hooks/` directory before the original path is
removed. A symlink or other non-regular target fails closed. Environment
verification requires both source and runtime paths to be absent, including
dangling symlinks.

## Checkpoint Contract
Create a checkpoint only when a matching `governed` escalation signal requires
one: resume/handoff, ownership conflict, external capture/private data,
destructive or remote/deployment/release action, multi-agent execution,
architecture source conflict, or an unreadable profile record. A validated
`light` or `standard` slice does not checkpoint by default.

A checkpoint must record:
- phase;
- files or surfaces changed;
- validation evidence;
- blockers;
- next safe task;
- whether a git commit exists.

Checkpoint helper:
- `scripts/harness_checkpoint.py append` updates `docs/harness-state.md` and
  appends a checkpoint entry.
- it records git branch, latest commit, dirty status, changed surfaces, blockers,
  latest verification, and next safe task.
- when explicitly supplied, `--compaction-ordinal`, `--transition-key`, and
  `--gate-decision` add the transition decision to both the current snapshot and
  appended checkpoint; old invocations continue to omit these fields.
- it does not create git commits or push changes.
- missing verification fields fail non-zero before writing.
- `--allow-unverified` is only valid for `handoff` checkpoints with an explicit
  blocker.

## Subagent Contract
Each delegated agent must receive:
- role: planner, worker, reviewer, security, or qa;
- scope: exact task and owned files or modules;
- write set: empty for read-only roles, disjoint for workers, and no protected
  integrator state surfaces such as `docs/harness-state.md`;
- verification command;
- report schema: changes, evidence, blockers, and risks.

Worker agents may also receive a durable brief using
`docs/templates/harness-agent-brief.md`. A brief records category, summary,
current behavior, desired behavior, key interfaces, acceptance criteria, and out
of scope. Use behavior and interfaces as the task contract; line numbers and
file-path-only instructions are not durable enough.

Worker JSON plans must include `task_demand` and `green_gate` objects:
- `task_demand`: `level` (`low`, `medium`, or `high`), `L`, `H_tool`,
  `S_state`, and `N_obs`.
- `green_gate`: `gate_scope` (`worker` or `integrator`), `command`, and
  `rationale`.
- medium and high demand require `focused_gate_command`.
- high demand also requires `full_gate_command` and `new_probe`.
- when `gate_scope=worker`, `verification_command` must match
  `green_gate.command`.
- when `gate_scope=integrator`, `integrator_gate_command` must match
  `verification_command`.

Read-only roles must not carry `task_demand` or `green_gate`; demand gates are
for scoped workers only. Demand gates do not replace disjoint write-set checks
or the required `verification_command`.

Default permissions:
- planner: read-only;
- worker: scoped writes only;
- reviewer/security/qa: read-only;
- main agent: integration, final judgment, and verified checkpoint updates.

Overlapping worker write sets block dispatch until the task is split again.
Delegated workers must not claim `docs/harness-state.md`, or a parent path such
as `docs/`, in their write set. Worker handoff belongs in a slice-local artifact
or report; the main agent appends the consolidated harness checkpoint after
integration and fresh verification. Single-line tasks executed directly by the
main agent are not worker plans and may still use `scripts/harness_checkpoint.py
append` after the usual verification gate.

Agent team validator:
- `scripts/harness_agent_team.py validate PLAN.json` validates `agents[]`.
- `scripts/harness_agent_team.py validate PLAN.json --emit-evidence` also appends
  one local `agent_team_validated` decision receipt on success, with
  `metadata.plan_sha256`, `agent_count`, `worker_count`, and `repo_root`.
- every agent requires `id`, `role`, `scope`, `write_set`, and
  `verification_command`.
- optional worker `brief` objects are validated when present and are backward
  compatible when omitted.
- worker roles require `task_demand` and `green_gate`; the gate must match the
  declared demand level.
- read-only roles reject `task_demand` and `green_gate`.
- planner, reviewer, security, and qa roles must have an empty `write_set`.
- worker roles must have a non-empty `write_set` and verification command.
- worker write sets are normalized to repo-relative paths and must be disjoint.
- worker write sets must not overlap protected integrator state surfaces,
  currently `docs/harness-state.md`.
- empty paths, `..` traversal, and absolute paths outside the repo fail.
- configured dispatch tool names and command patterns are block-gated by
  `codex/hooks/harness_guard.py` (legacy `{"decision":"block"}` shape).
  `requirements` and `handoff` block dispatch before receipt evaluation; other
  phases require `plan_sha256` and a matching local receipt less than 10 minutes
  old.
- this is an honest configured-shape gate: runtime dispatch paths not exposed to
  `PreToolUse` or not named in `tool-policy.json` cannot be intercepted by this
  repo hook.

## Failure Modes
- missing state file: fail or warn at startup, then read repo AGENTS and README before acting.
- unknown lifecycle stage: default to restrictive read-only behavior.
- missing, malformed, duplicated, unreadable, symlinked, or multiply located `## Current Snapshot` phase: treat the phase as unknown and block repo writes under the read-only fallback.
- sensitive path access or a credential-shaped literal in command text: hard block; file content is outside this classifier's input boundary.
- remote operation: require `~/.codex/remote-access.md` review and approval.
- dynamic download execution: hard block.
- evidence write failure in observer hook: print a warning and allow the original tool result.
- missing, stale, cross-repo, worker-count-mismatched, or malformed agent-team
  validation receipt: block configured multi-agent dispatch until a fresh
  receipt exists (ask is unsupported by the host and fails open).
