# MyCodexEnv Repo Index

> **DHF_PUBLIC_STATUS_V1 · 2026-08-22:** Canonical current architecture and
> source/runtime/publication status:
> [English](./dhf-architecture-status-en.html) ·
> [中文](./dhf-architecture-status-cn.html). Source availability is not proof
> of runtime activation.

## Purpose
- Reproduce a Codex + Claude dual-agent environment from a Git clone.
- Keep generic Codex runtime rules, skills, hooks, workflow files, and verification scripts under source control.
- Provide a small source-of-truth index for Codex sessions before reading larger docs.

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

## Read First
- `AGENTS.md`: repo-local navigation and verification expectations.
- `README.md`: environment reproduction, sync, skills, and common commands.
- `CONTEXT.md`: repo terminology contract for DHF language and forbidden aliases.
- `docs/harness-state.md`: append-only harness runtime state and latest safe task.
- `docs/HARNESS_RUNTIME.md`: design contract for workflow, infra, state, policy, evidence, hooks, checkpoints, and agent teams.
- `docs/dhf-spec.md`: the DHF specification: seven functions, gates, profiles, and evidence rules. A byte copy from the pinned DHF release; the authoritative file is in `bryanzk/delivery-harness-framework`. The seven levels of I-1 were compared with the evidence ladder of the public pages `docs/dhf-value-evidence-cn.html` and `docs/dhf-value-evidence-en.html` on 2026-11-26 and agree.
- `docs/MODEL_ROUTER_EVAL_MATRIX.md`: retired historical model-router eval matrix; not a current routing contract.
- `docs/index.html`: English canonical Delivery Harness Framework docs landing page for GitHub Pages.
- `docs/index-en.html`: English compatibility copy kept for existing bookmarks and links.
- `docs/index-zh.html`: Chinese Delivery Harness Framework docs landing page for GitHub Pages.
- `docs/dhf-architecture-status-cn.html`: canonical Chinese DHF architecture and source/runtime/publication status.
- `docs/dhf-architecture-status-en.html`: canonical English DHF architecture and source/runtime/publication status.
- `docs/dhf-context-engineering-cn.html`: Chinese guide to DHF's governed context supply chain, from trusted sources through recovery, permission, evidence, and checkpoint.
- `docs/dhf-context-engineering-en.html`: English guide to DHF's governed context supply chain, from trusted sources through recovery, permission, evidence, and checkpoint.
- `docs/dhf-protect-seven-components-cn.html`: Chinese PROTECT map for the seven WAL-protected runtime promotion targets.
- `docs/dhf-protect-seven-components-en.html`: English PROTECT map for the seven WAL-protected runtime promotion targets.
- `docs/delivery-harness-framework-manual-cn.md`: Chinese PM-facing Delivery Harness Framework manual draft.
- `docs/DHF_SIMPLIFICATION_PRODUCT_GUIDE.md`: Chinese guide to the three profiles, who sets them, and what the prompt hook says.
- `docs/dhf-workflow-skills-cn.html`: Chinese DHF workflow skill inventory with GitHub source links.
- `docs/dhf-workflow-skills-en.html`: English DHF workflow skill inventory with GitHub source links.
- `docs/dhf-for-product-and-field-en.html`: English diagram-first DHF overview for product managers and field engineers.
- `docs/dhf-for-product-and-field-cn.html`: Chinese diagram-first DHF overview for product managers and field engineers.
- `docs/dhf-engineering-notes-en.html`: English engineering notes on compaction governance and deployment safety.
- `docs/dhf-engineering-notes-cn.html`: Chinese engineering notes on compaction governance and deployment safety.
- `docs/delivery-harness-beginner-guide-cn.html`: Chinese beginner guide for agentic engineering readers.
- `docs/delivery-harness-beginner-guide-en.html`: English beginner guide for agentic engineering readers.
- `docs/dhf-memory-map.html`: Chinese airline-operations memory map for the complete DHF mnemonic system.
- `docs/dhf-memory-map-en.html`: English airline-operations memory map for the complete DHF mnemonic system.
- `docs/dhf-social-card.html`: reproducible source template for the public DHF social sharing card (`docs/dhf-social-card.png`).
- `docs/dhf-governance-decision-flow-cn.html`: Chinese governance decision flow for a single tool call.
- `docs/dhf-governance-decision-flow-en.html`: English governance decision flow for a single tool call.
- `docs/dhf-spec-cn.html`: Chinese public rendering of the DHF specification.
- `docs/dhf-spec-en.html`: English translation of the DHF specification.
- `docs/project-lifecycle-harness-flow-cn.html`: Chinese vertical lifecycle flow visual guide.
- `docs/project-lifecycle-harness-flow-en.html`: English vertical lifecycle flow visual guide.
- `docs/project-lifecycle-harness-flow-skills.html`: Chinese skill/helper routing visual guide.
- `docs/project-lifecycle-harness-flow-skills-zh-status-style.html`: current styled Chinese Delivery Harness Framework skill/helper routing guide.
- `docs/project-lifecycle-harness-flow-skills-en-status-style.html`: current styled English Delivery Harness Framework skill/helper routing guide.
- `docs/project-lifecycle-harness-flow-skills-en.html`: archived English Delivery Harness Framework skill/helper routing guide.
- `codex/AGENTS.md`: global Codex rules source copied into `~/.codex/AGENTS.md`.

### Public DHF reading order

`Home → Beginner → Memory Map → Context → Lifecycle → Governance → Evidence → Status`

- Context Engineering is the conceptual bridge between the beginner explanation and lifecycle execution.
- Skill Routing is an English-only operational resource; Chinese links disclose the language switch as `技能路由（英文）`.
- Architecture Status is the only current-state proof surface. Concept, workflow, and resource pages link to it instead of copying dates, parity receipts, test counts, publication status, or adoption evidence.

## Runtime Surfaces
- `docs/surfaces.json`: canonical machine-readable runtime surface inventory; edit this first when adding, renaming, or retiring runtime surfaces.
- `scripts/check_surfaces.py`: validates `docs/surfaces.json` against files on disk, this Runtime Surfaces mirror, and opt-in public landing nav links.
- `scripts/runtime_immutable.py`: `lock`/`unlock`/`status` of the user immutable flag on the deployed hooks and runtime policy files (macOS; a no-op on Linux). The sync clears the flags when it starts and sets them on exit.
- `scripts/dhf_content_drift.py`: read-only public-documentation drift reporter; every finding carries a stable `key` so it can be fixed or recorded as accepted.
- `docs/dhf-content-drift-accept.json`: deliberate differences the drift check should not re-report, each with a reason; stale entries are surfaced so exemptions cannot outlive the difference.
- `docs/repo-index.md`: low-token repo navigation and checked runtime surface mirror.
- `CONTEXT.md`: repo terminology contract for DHF language and forbidden aliases.
- `docs/harness-state.md`: append-only harness state, checkpoint, and next-safe-task log.
- `docs/dhf-spec.md`: host-neutral DHF specification: eight invariants, normalized action, and the seven-function contract.
- `dhf/core/guard_core.py`: host-neutral Guard core: path identity, protected-target decision, and invocation receipt.
- `dhf/core/command_rule.py`: host-neutral governed shell-command rule (does a command's text name a protected path?); the core loads it only for shell calls in the governed profile, so other calls do not compile it.
- `dhf/core/thread_notes.py`: host-neutral worktree notes and owner facts: storage, text cleaning, secret patterns, HEAD from file reads, reminder decision.
- `dhf/core/state_records.py`: host-neutral records of the owner's declarations: governance profile, phase declaration, and use of a group grant.
- `dhf/core/evidence_records.py`: host-neutral evidence records: one line for each observed tool call, with limits and rotation.
- `dhf/core/bearing.py`: host-neutral session bearing: runs the workspace recovery helper in a time budget and keeps a receipt.
- `dhf/core/install_transaction.py`: host-neutral release transaction for control files: approved digest, lock, backup, restore, readback, record.
- `scripts/build_guard_bundle.py`: inlines the Guard core into each host adapter, copies `dhf/core/command_rule.py` next to the Codex adapter, and checks the copies are current.
- `dhf/adapters/claude_code/dhf_guard.py`: Claude Code adapter of the Guard: PreToolUse hook installed into a repository's .claude/hooks; covers Position, Restrict, Empower, and Contain.
- `dhf/adapters/claude_code/dhf_observer.py`: Claude Code adapter of Observe: PostToolUse and PostToolUseFailure hook that appends one evidence record for each tool call.
- `dhf/adapters/claude_code/dhf_bearing.py`: Claude Code adapter of Thread: SessionStart hook that gives a new session the bearing text.
- `dhf/adapters/claude_code/bin/dhf-task`: Claude Code owner program for profile, phase, and group grants; installed at the user level.
- `dhf/adapters/claude_code/install-targets.json`: install targets of the Claude Code adapter: repository hook files and user-level files.
- `scripts/install_claude_code_guard.py`: installs the Claude Code adapter (repository hooks, hook registrations, and user-level files) as one release transaction.
- `docs/dhf-claude-code-adapter.md`: Claude Code adapter reference, byte copy of `docs/adapters/claude-code.md` of the pinned release: functions covered, limits, install.
- `docs/dhf-conformance.json`: host conformance table: seven functions by host, probes, and probe receipts.
- `scripts/dhf_conformance.py`: conformance table checker, doctor, installed-Guard probe, receipt recorder, and Codex version rule.
- `docs/HARNESS_RUNTIME.md`: runtime workflow, evidence, permission, checkpoint, and agent-team contract.
- `docs/AGENT_HARNESS_STATUS.md`: Agent Harness workflow and runtime governance status map.
- `docs/dhf-site-status.css`: shared status banner and canonical architecture-page styling.
- `docs/dhf-evidence-memory.css`: shared Evidence memory spine, keyword cue, and BEST / CARE lens styling.
- `docs/dhf-architecture-status-cn.html`: canonical Chinese DHF architecture and source/runtime/publication status.
- `docs/dhf-architecture-status-en.html`: canonical English DHF architecture and source/runtime/publication status.
- `docs/dhf-context-engineering-cn.html`: Chinese guide to the governed DHF context supply chain.
- `docs/dhf-context-engineering-en.html`: English guide to the governed DHF context supply chain.
- `codex/skills/delivery-harness-framework/`: lifecycle router skill.
- `codex/skills/committee-review-loop/`: explicit expert-committee review and revision loop skill, pinned from DHF; `evals/plan-governor.json` is this repository's addendum.
- `codex/skills/committee-review-loop/references/plan-governor.md`: Plan Governor addendum to the pinned committee skill, owned by this repository.
- `codex/skills/owner-skill-routing/`: the owner's plan-review and sub-agent role routing on this machine.
- `codex/skills/principle-prove-it-works/`, `create-verification-skill/`, `maintain-verification-skill/`, `create-formal-verification-skill/`, `maintain-formal-verification-skill/`: pstack verification skills, vendored with their MIT license.
- `docs/skill-link-exceptions.json`: relative links of vendored skills that `scripts/check_skill_compatibility.py` skips.
- `codex/skills/codex-fluent/scripts/report_active_sessions.py`: read-only active Codex session ranking and handoff audit.
- `codex/runtime/tool-policy.json`: stage-aware tool and permission policy with low/medium/high annotations for every guard category, unknown-phase read-only fallback, configured agent-dispatch patterns, and Plan Governor Shadow status.
- `codex/runtime/harness-scope.json`: canonical governed roots, protected/persistence screening patterns, and the 32-file/1-MiB/4-MiB integrity-watch limits; these new controls do not modify `tool-policy.json`.
- `codex/runtime/harness-guard-targets.json`: exact seven-target source/runtime mapping consumed by harness promotion and verification.
- `codex/runtime/hook-registration.json`: managed hook commands generated from `codex/config.template.toml` by `scripts/hook_registration.py expected --write`; `codex/hooks/registration_check.py` compares `~/.codex/config.toml` with it at session start.
- `codex/runtime/action-registry.json`: MyCodexEnv actions with their level (0, 1, 2), enforcement point or acceptance note, and which Level 1 actions an owner group grant may cover; read by `codex-task grant-check`.
- `codex/runtime/resolve_codex_cli.sh`: resolve a Codex CLI only after its `--version` smoke passes, preferring the npm global CLI before ChatGPT/Codex app bundle fallbacks for launchd and stale-shim recovery.
- `codex/runtime/dhf-packet.schema.json`: portable DHF packet schema for incubation, consumer handoff, and future extraction boundaries.
- `codex/runtime/evidence.schema.json`: compatibility local evidence JSONL event contract, including `agent_team_validated` receipts and optional compaction transition decision fields.
- `codex/runtime/evidence/decision-evidence.schema.json`: focused schema for state, handoff, approval, guardrail, sandbox, agent-team validation, durable recovery evidence, and optional compaction transition fields.
- `codex/runtime/evidence/routine-gate-receipt.schema.json`: focused schema for test receipts, browser smoke, startup probes, ordinary tool calls, and routine subagent reports.
- `codex/runtime/evidence/plan-scope-envelope.schema.json`: plan governor frozen scope envelope schema.
- `codex/runtime/evidence/plan-finding-decision.schema.json`: plan governor structured finding decision schema.
- `codex/runtime/evidence/plan-governor-receipt.schema.json`: plan governor bounded round receipt schema.
- `codex/hooks/`: Codex lifecycle hooks copied to `~/.codex/hooks/`.
- `codex/config.template.toml`: Codex config template and the single source of the lifecycle-hook registration (`[[hooks.*]]`), deployed only by approved sync. `scripts/hook_registration.py` reads it.
- `codex/hooks/harness_guard.py`: PreToolUse guard with legacy block wire shape, governed/out-of-scope decisions, per-tool structured targets, protected/persistence screening, and integrity-watch freeze. Env/payload phase is accepted only in governed Git workspaces; precedence then continues through transcript, TTL self-declaration, snapshot, and `unknown`.
- `codex/hooks/task_state.py`: same-Git-root or same canonical non-Git workspace phase resolution, including transcript and TTL state reads.
- `codex/bin/codex-task`: audited TTL-bound `declare`/`revoke`/`profile`; declarations do not downgrade high-risk categories or unlock protected roots. `grant-check <action> --session-id <id>` confirms an owner group grant from the session transcript and audits each use; the governed profile refuses every group grant.
- `codex/hooks/compaction_counter.py`: shared decoded top-level `compacted` event counter for the codex-fluent session scanner.
- `codex/hooks/compaction_recorder.py`: `PostCompact` and `SessionStart` recorder of per-session host compaction ordinals in `~/.codex/harness/compaction_ordinals.json`.
- `codex/hooks/compaction_probe.py`: UserPromptSubmit probe that injects the recorded ordinal for complete records and counts misses without writing evidence.
- `codex/hooks/context_meter.py`: W2a-capability-gated context pressure helper with ordinal-only no-persistence degradation.
- `codex/hooks/session_bearing.py`: bounded silent-failure SessionStart recovery and boundary-context injector.
- `codex/hooks/registration_check.py`: SessionStart check that compares the DHF hooks registered in `~/.codex/config.toml` with the deployed expectation, reports a difference to the session and in `~/.codex/harness/registration-check.json`, and never repairs. It also holds the parser behind `scripts/hook_registration.py`.
- `codex/hooks/guard_command_rule.py`: exact copy of `dhf/core/command_rule.py`, kept by `scripts/build_guard_bundle.py`; when it cannot be loaded, the governed Guard blocks shell calls with `governed_command_rule_unavailable`.
- `codex/hooks/thread_notes.py`: byte copy of dhf/core/thread_notes.py that session_bearing.py and codex-task load; not a promotion target, installed by the ordinary sync.
- `codex/hooks/state_records.py`: byte copy of dhf/core/state_records.py that task_state.py and codex-task load; not a promotion target, installed by the ordinary sync.
- `codex/hooks/evidence_records.py`: byte copy of dhf/core/evidence_records.py that harness_observer.py loads; not a promotion target, installed by the ordinary sync.
- `codex/hooks/bearing.py`: byte copy of dhf/core/bearing.py that session_bearing.py loads; not a promotion target, installed by the ordinary sync.
- `codex/hooks/harness_observer.py`: PostToolUse evidence observer hook.
- `codex/hooks/dhf_preprompt.py`: `UserPromptSubmit` hook that states the profile and phase the owner set, in fixed sentences. It reads the owner's records and not the prompt text, adds nothing in the `light` profile, selects no profile, and blocks nothing.
- `scripts/harness_evidence.py`: evidence validation, kind inference, append helper, and decision-only compaction transition field validation.
- `scripts/plan_governor.py`: local plan scope, finding, receipt, and shadow evidence CLI.
- `scripts/harness_feedback.py`: conversion-health helper for local evidence reports and recovery.
- `scripts/harness_report.py`: local evidence summary CLI with evidence-kind counts and filters.
- `scripts/harness_agent_team.py`: agent team, write-set, worker task demand, demand-matched green gate, optional durable brief validator, and `--emit-evidence` validation receipt helper.
- `scripts/harness_checkpoint.py`: append-only state checkpoint helper with optional compaction transition decision fields.
- `scripts/harness_transition.py`: append-only first-record-wins transition idempotency store.
- `scripts/harness_ledger.py`: tamper-evident acceptance ledger init/pass/verify helper.
- `scripts/harness_eval.py`: fixture-driven tiered recovery, handoff, transition, and probe behavior evaluator.
- `codex/skills/delivery-harness-framework/templates/harness-requirements.md`: task requirements artifact template.
- `docs/evals`: versioned Harness behavior-evaluation scenarios and handoff fixtures.
- `codex/skills/delivery-harness-framework/templates/harness-agent-brief.md`: worker durable brief template with optional Task Demand and Green Gate companion fields.
- `scripts/harness_requirements.py`: requirements artifact validator.
- `scripts/harness_recover.py`: fresh-session recovery smoke check with evidence-kind counts, compact latest decision evidence, freshness-aware boundary verdicts, and pipe-only validated task demand.
- `scripts/codex_subconscious.py`: local memory build/brief/publish helper with fail-closed routine/derived reflection.
- `scripts/harness_env_probe.py`: observable Codex runtime config and split evidence schema probe.
- `scripts/harness_status.py`: unified read-only `status` entry point; `--runtime` and `--evidence` preserve the existing env-probe and report JSON contracts while old helper paths remain callable.
- `scripts/check_dhf_consumer_compatibility.py`: read-only DHF consumer compatibility and helper drift checker.
- `scripts/compare_dhf_core_snapshot.py`: read-only comparator of the pinned DHF release (`docs/dhf-release-manifest.sha256`) and the copies in this repository, whole files and the `parts` (top-level functions and assignments) of a reduced copy; `--source` also compares a checkout of the source repository.
- `scripts/validate_dhf_packet.py`: standard-library DHF packet validator with field-path errors and fail-close schema handling.
- `docs/dhf-consumer-compatibility.json`: machine-readable DHF consumer compatibility matrix for MyCodexEnv, ShipQ, and future consumers.
- `docs/dhf-core-pin.json`: the release of `bryanzk/delivery-harness-framework` this repository takes the DHF core from (tag, Git revision) and the files copied from it. A pinned file is a byte copy: change it in the source repository, release, then bump the pin.
- `docs/dhf-release-manifest.sha256`: the sha256 manifest of the pinned DHF release, a copy of the release asset.
- `docs/dhf-spec.en.md`: English translation of the DHF specification, a byte copy from the pinned release.
- `docs/plans/2026-06-15-dhf-incubation-plan.md`: controlled incubation boundary, compatibility, and extraction trigger plan.
- `docs/plans/2026-06-15-dhf-independent-core-requirements.md`: reviewed copy/adapt/exclude, installer, doctor, packet, pin-bump, CI, privacy, and rollback contract for independent extraction.
- `scripts/headroom_filter.py`: optional stdin filter for compressing large command outputs with Headroom before sending them into agent context.
- `scripts/audit_skills.py`: report-only skill governance audit for repo/global/.agents skill sources and local usage traces.
- `scripts/claude_skill_link_reads.py`: checks that each `~/.claude/skills/<name>` symlink resolves into a directory covered by a `Read(...)` allow rule; `verify_codex_env.sh` runs it as `claude_skill_link_targets_readable`.
- `scripts/check_skill_compatibility.py`: offline compatibility gate for local skill manifests, helper syntax, relative links, and ordinary managed parity; retired gstack, Sepia, and ccwf runtime copies are skipped; ephemeral `.system` projections are loader-gated separately.
- `scripts/check_codex_skill_loader.py`: network-denied `app-server skills/list` gate that verifies every expected repo/runtime skill path is loaded and enabled with no loader errors.
- `docs/skill-governance-20260608.md`: skill governance baseline and cleanup policy notes.
- `scripts/sync_local_main_if_safe.py`: optional post-merge local sync gate; only clean local worktrees already on `main` and behind-only relative to `origin/main` are fast-forwarded.
- `locks/superpowers.lock` + `scripts/sync_codex_home.sh`: pin `~/.codex/superpowers`, register local marketplace `superpowers-dev`, and install `superpowers@superpowers-dev` for new-session `superpowers:*` skills.
- `codex/skills/delivery-harness-framework/evals/evals.json`: routing and boundary evals for the generic lifecycle skill, including spec authoring, planning delegation, and browser QA boundaries.
- `scripts/verify_codex_env.sh`: runtime sync and environment verification.
- `scripts/codex_upgrade.sh`: upgrade Codex CLI as one step (install, run the host probes, go back when one fails), or `--probe` the installed version; run by the owner in a terminal.
- `scripts/codex_host_probes.py`: the host probes of the Codex adapter as one command; a copy of the file in the DHF repository.
- `docs/LIFECYCLE_SKILL_ROUTING.md`: optional reference for which skill fits each stage; not a contract and not required reading (DHF defines gates, not routes).
- `docs/lifecycle-skill-routing-en.html`: English rendering of that reference.
- `docs/lifecycle-skill-routing-en.html`: English browser-ready rendering of the routing specification.
- `docs/index.html`: English canonical public docs landing page.
- `docs/index-en.html`: English compatibility public docs landing page.
- `docs/index-zh.html`: Chinese public docs landing page.
- `docs/dhf-protect-seven-components-cn.html`: Chinese PROTECT map for the seven WAL-protected runtime promotion targets.
- `docs/dhf-protect-seven-components-en.html`: English PROTECT map for the seven WAL-protected runtime promotion targets.
- `docs/CNAME`: GitHub Pages custom-domain marker for `deliveryharness.com`.
- `docs/delivery-harness-framework-manual-cn.md`: Chinese PM-facing Delivery Harness Framework manual draft.
- `docs/dhf-workflow-skills-cn.html`: Chinese workflow skill inventory with GitHub links.
- `docs/dhf-workflow-skills-en.html`: English workflow skill inventory with GitHub links.
- `docs/dhf-for-product-and-field-en.html`: English diagram-first DHF overview for PM and FDE readers.
- `docs/dhf-for-product-and-field-cn.html`: Chinese diagram-first DHF overview for PM and FDE readers.
- `docs/dhf-engineering-notes-en.html`: English deep-dive on governed compaction and forward-only deployment.
- `docs/dhf-engineering-notes-cn.html`: Chinese deep-dive on governed compaction and forward-only deployment.
- `docs/delivery-harness-beginner-guide-cn.html`: beginner-oriented Delivery Harness Framework explanation.
- `docs/delivery-harness-beginner-guide-en.html`: English beginner-oriented Delivery Harness Framework explanation.
- `docs/dhf-memory-map.html`: Chinese airline-operations memory map for the complete DHF mnemonic system.
- `docs/dhf-memory-map-en.html`: English airline-operations memory map for the complete DHF mnemonic system.
- `docs/dhf-social-card.html`: reproducible source template for the public DHF social sharing card (`docs/dhf-social-card.png`).
- `docs/dhf-governance-decision-flow-cn.html`: governance decision flow for a single tool call.
- `docs/dhf-governance-decision-flow-en.html`: English governance decision flow for a single tool call.
- `docs/dhf-spec-cn.html`: Chinese public rendering of the DHF specification.
- `docs/dhf-spec-en.html`: English translation of the DHF specification.
- `docs/project-lifecycle-harness-flow-cn.html`: visual vertical lifecycle flow.
- `docs/project-lifecycle-harness-flow-en.html`: English visual vertical lifecycle flow.
- `docs/project-lifecycle-harness-flow-skills.html`: visual skill/helper routing map.
- `docs/project-lifecycle-harness-flow-skills-zh-status-style.html`: current status-style skill/helper routing map.
- `docs/project-lifecycle-harness-flow-skills-en-status-style.html`: current English status-style skill/helper routing map.
- `docs/project-lifecycle-harness-flow-skills-en.html`: archived English skill/helper routing map.
- `docs/dhf-value-evidence-en.html`: English Value & Evidence hub for customer value, evidence maturity, evolution, controls, cases, recovery, and current boundaries.
- `docs/dhf-value-evidence-cn.html`: Chinese Value & Evidence hub for the same evidence architecture.
- `docs/dhf-best-care-recover-en.html`: English BEST / CARE / RECOVER operating-memory aid.
- `docs/dhf-best-care-recover.html`: Chinese BEST / CARE / RECOVER operating-memory aid.
- `docs/dhf-data-business-value-explainer-en.html`: English generic SAFE → TRUST customer-value explainer.
- `docs/dhf-data-business-value-explainer.html`: Chinese generic SAFE → TRUST customer-value explainer.
- `docs/dhf-safe-data-ai-comparison-en.html`: English auxiliary comparison of SAFE across Data/AI architecture and DHF.
- `docs/dhf-safe-data-ai-comparison.html`: Chinese auxiliary comparison of SAFE across Data/AI architecture and DHF.
- `docs/dhf-shipq-development-history-en.html`: English DHF evolution evidence from ShipQ blockage to governed enforcement.
- `docs/dhf-shipq-development-history.html`: Chinese DHF evolution evidence from ShipQ blockage to governed enforcement.
- `docs/dhf-case-safe-mapping-en.html`: English mapping of a real DHF case onto the SAFE control model.
- `docs/dhf-case-safe-mapping.html`: Chinese mapping of a real DHF case onto the SAFE control model.
- `docs/dhf-examples-three-lenses-en.html`: English casebook telling ten delivery cases through three communication lenses.
- `docs/dhf-examples-three-lenses.html`: Chinese casebook telling ten delivery cases through three communication lenses.
- `docs/dhf-examples-three-lenses-safe-en.html`: English casebook combining the three-lens narrative with SAFE.
- `docs/dhf-examples-three-lenses-safe.html`: Chinese casebook combining the three-lens narrative with SAFE.
- `docs/shipq-dhf-safe-controlled-recovery-en.html`: English ShipQ Google Docs controlled-recovery evidence walkthrough.
- `docs/shipq-dhf-safe-controlled-recovery.html`: Chinese ShipQ Google Docs controlled-recovery evidence walkthrough.
- `docs/shipq-dhf-incident-recovery-memory-map-en.html`: English ShipQ incident and controlled-recovery memory map.
- `docs/shipq-dhf-incident-recovery-memory-map.html`: Chinese ShipQ incident and controlled-recovery memory map.

## Related Documentation
- `README.md`: top-level quick start and Harness Runtime overview.
- `docs/DHF_SIMPLIFICATION_PRODUCT_GUIDE.md`: guide to the three profiles, who sets them, and what the prompt hook says.
- `codex/skills/grilling/`: vendored grilling skill, context format, ADR format, and upstream MIT license.
- `docs/HARNESS_RUNTIME.md`: lifecycle, evidence, checkpoint, permission, and subagent contracts.
- `docs/MODEL_ROUTER_EVAL_MATRIX.md`: retired historical positive/negative and progressive-switching evals preserved as evidence.
- `docs/HEADROOM_WORKFLOW.md`: optional Headroom command-output compression workflow and ShipQ examples.
- `docs/skill-governance-20260608.md`: first read-only skill governance baseline and cleanup policy notes.
- `docs/AGENT_HARNESS_STATUS.md`: Agent Harness workflow/infra status map.
- `docs/CODEX_ENV_REPRODUCTION.md`: Codex + Claude environment reproduction guide.
- `docs/LIFECYCLE_SKILL_ROUTING.md`: lifecycle stage, workflow, skill, and helper routing.
- `docs/lifecycle-skill-routing-en.html`: GitHub Pages rendering of the lifecycle and skill routing specification.
- `docs/index.html`: GitHub Pages English canonical public entry for Delivery Harness Framework guides.
- `docs/index-en.html`: GitHub Pages English compatibility entry.
- `docs/index-zh.html`: GitHub Pages Chinese public entry for Delivery Harness Framework guides.
- `docs/delivery-harness-framework-manual-cn.md`: Chinese PM-facing Delivery Harness Framework manual draft organized around why / what / how.
- `docs/dhf-workflow-skills-cn.html`: GitHub Pages Chinese DHF workflow skill inventory.
- `docs/dhf-workflow-skills-en.html`: GitHub Pages English DHF workflow skill inventory.
- `docs/dhf-for-product-and-field-en.html`: GitHub Pages English diagram-first DHF overview for product and field teams.
- `docs/dhf-for-product-and-field-cn.html`: GitHub Pages Chinese diagram-first DHF overview for product and field teams.
- `docs/dhf-engineering-notes-en.html`: GitHub Pages English engineering deep-dive for agentic systems readers.
- `docs/dhf-value-evidence-en.html` and `docs/dhf-value-evidence-cn.html`: GitHub Pages bilingual Value & Evidence entry points.
- `docs/dhf-best-care-recover-en.html` and `docs/dhf-best-care-recover.html`: GitHub Pages bilingual BEST / CARE / RECOVER aids.
- `docs/dhf-data-business-value-explainer-en.html` and `docs/dhf-data-business-value-explainer.html`: GitHub Pages bilingual SAFE → TRUST customer-value explainers.
- `docs/dhf-safe-data-ai-comparison-en.html` and `docs/dhf-safe-data-ai-comparison.html`: GitHub Pages bilingual auxiliary Data/AI versus DHF comparisons.
- `docs/dhf-shipq-development-history-en.html` and `docs/dhf-shipq-development-history.html`: GitHub Pages bilingual evolution evidence.
- `docs/dhf-case-safe-mapping-en.html` and `docs/dhf-case-safe-mapping.html`: GitHub Pages bilingual SAFE case mappings.
- `docs/dhf-examples-three-lenses-en.html`, `docs/dhf-examples-three-lenses.html`, `docs/dhf-examples-three-lenses-safe-en.html`, and `docs/dhf-examples-three-lenses-safe.html`: GitHub Pages bilingual casebooks.
- `docs/shipq-dhf-safe-controlled-recovery-en.html`, `docs/shipq-dhf-safe-controlled-recovery.html`, `docs/shipq-dhf-incident-recovery-memory-map-en.html`, and `docs/shipq-dhf-incident-recovery-memory-map.html`: GitHub Pages bilingual controlled-recovery evidence.
- `docs/dhf-engineering-notes-cn.html`: GitHub Pages Chinese engineering deep-dive for agentic systems readers.
- `docs/delivery-harness-beginner-guide-cn.html`: beginner guide explaining what Delivery Harness Framework does.
- `docs/delivery-harness-beginner-guide-en.html`: English beginner guide explaining what Delivery Harness Framework does.
- `docs/dhf-memory-map.html` and `docs/dhf-memory-map-en.html`: bilingual airline-operations memory maps for the complete DHF mnemonic system.
- `docs/dhf-governance-decision-flow-cn.html`: Chinese governance decision flow, lane gate through refusal and verification back-edge.
- `docs/dhf-governance-decision-flow-en.html`: English governance decision flow, lane gate through refusal and verification back-edge.
- `docs/dhf-spec-cn.html` and `docs/dhf-spec-en.html`: bilingual public pages of the DHF specification; the source is `docs/dhf-spec.md`.
- `docs/project-lifecycle-harness-flow-cn.html`: Chinese vertical lifecycle flow.
- `docs/project-lifecycle-harness-flow-en.html`: English vertical lifecycle flow.
- `docs/project-lifecycle-harness-flow-skills.html`: Chinese lifecycle skill/helper routing visual guide.
- `docs/project-lifecycle-harness-flow-skills-zh-status-style.html`: current styled Chinese Delivery Harness Framework visual guide.
- `docs/project-lifecycle-harness-flow-skills-en-status-style.html`: current styled English Delivery Harness Framework visual guide.
- `docs/project-lifecycle-harness-flow-skills-en.html`: archived English Delivery Harness Framework visual guide.

## Verification
- Primary: `python3 test_runner.py`.
- Host integration retry after an explicit sandbox capability skip: `python3 test_runner.py --host-only`; do not rerun the complete suite.
- CI gate: `.github/workflows/ci.yml` runs `python3 test_runner.py`, `git diff --check`, and `python3 scripts/check_surfaces.py --repo-root "$(pwd)" --check-public-nav` on `push` to `main`, `pull_request`, and manual dispatch.
- Runtime sync: `./scripts/verify_codex_env.sh --repo-root "$(pwd)" --codex-home "$HOME/.codex" --claude-home "$HOME/.claude"`.
- Skill compatibility: `python3 scripts/check_skill_compatibility.py --repo-root "$(pwd)" --codex-home "$HOME/.codex" --claude-home "$HOME/.claude" --plugin-root "$HOME/.codex/plugins/cache" --plugin-root "$HOME/.cache/codex-runtimes/codex-primary-runtime/plugins"`.
- Skill loader: `python3 scripts/check_codex_skill_loader.py --repo-root "$(pwd)" --codex-home "$HOME/.codex"`.
- Automation-safe runtime sync: `./scripts/verify_codex_env.sh --repo-root "$(pwd)" --codex-home "$HOME/.codex" --claude-home "$HOME/.claude" --skip-check app_google_chrome`.
- Formatting: `git diff --check`.
- Repo-local docs/config changes must keep README, docs, tests, and sync behavior consistent.

## High-Risk Areas
- `scripts/`: may write to runtime homes or verification reports.
- `codex/hooks/`: can block or alter Codex lifecycle behavior.
- `codex/runtime/`: policy/schema changes affect tool routing and evidence validation.
- `codex/skills/`: global skill source copied into runtime `~/.codex/skills`.

## Harness Workflow Map
- Research: read repo index, AGENTS, README, docs, and relevant state before acting.
- Requirements: capture success criteria and scope in a validated requirements artifact, plan, state, or handoff surface.
- Planning: use lifecycle routing and keep planning read-only unless implementation is explicitly requested.
- Development: edit only scoped repo files and preserve unrelated user changes.
- Validation: run fresh gates and record evidence with command, exit code, key output, and timestamp.
- Behavior Evaluator: `scripts/harness_eval.py` with versioned scenarios under `docs/evals`.

## Harness Infra Map
- Sandbox: Codex sandbox and approval rules, repo high-risk path guidance, and env probe output.
- Memory: `docs/harness-state.md`, recovery smoke output, local subconscious briefs as hints, and decision-preserving routine/derived reflection.
- Skills: ordinary `codex/skills/*` are copied into `~/.codex/skills/*`; gstack, Sepia, and the Codex side of claude-code-workflow were retired on 2026-11-27 and are no longer deployed.
- Session State: `docs/harness-state.md` plus local evidence JSONL.
- Permissions: `codex/runtime/tool-policy.json` and guard hooks.
- Hooks: `[[hooks.*]]` in `codex/config.template.toml` and `codex/hooks/*`.
- Task-scoped phase: `codex/hooks/task_state.py` reads owner transcript markers and workspace-keyed TTL state without writing; `codex/bin/codex-task` is the only declare/revoke writer. Git workspaces require the same repo root; non-Git workspaces require the same canonical cwd. Host wrapper blocks are skipped only when well formed.
- DHF Prompt Hook: global `UserPromptSubmit` registers `dhf_preprompt.py`. It states the owner's profile and phase and loads no project adapter; the `light` profile receives no `additionalContext`.
- Observability: `scripts/harness_evidence.py`, `scripts/harness_feedback.py`, `scripts/harness_report.py`, split evidence schemas, and local evidence files. Decision evidence is promoted into state and handoff summaries; routine gate receipts remain available for audit without burying recovery signals.
- Tool Router: lifecycle stage policy in `tool-policy.json`.
- Model Selection: `codex/config.template.toml` owns the primary default; `codex/agents/*.toml` owns verified role-specific reasoning settings. Sync backs up and removes a stale retired router from runtime.
- Checkpoints: `docs/HARNESS_RUNTIME.md` contract, `scripts/harness_checkpoint.py`, and `docs/harness-state.md` log.
- Guardrails: hooks, global AGENTS rules, remote-access policy, and verification gate.
