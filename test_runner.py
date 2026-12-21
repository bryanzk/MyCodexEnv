#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import copy
import datetime as dt
import fcntl
import hashlib
import io
import subprocess
import importlib.util
import json
import re
import shlex
import shutil
import socket
import stat
import statistics
import sys
import tempfile
import types
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import os
import time
import traceback
from unittest import mock

# Syncs that tests run into temporary homes must leave files editable and
# removable: on macOS the sync would otherwise set the immutable flag on exit
# (scripts/runtime_immutable.py). test_runtime_immutable_flags clears this itself.
os.environ.setdefault("DHF_RUNTIME_IMMUTABLE", "0")


# SHI-636: the suite lives in test_runner_parts/. Each part is executed in this
# module's namespace, in a fixed order, so the split changes no behavior: every
# name, mock.patch target, and globals() lookup resolves exactly as it did when
# the suite was one file. core holds the shared constants and helpers; the other
# parts hold tests grouped by topic.
TEST_RUNNER_PARTS_DIR = Path(__file__).resolve().parent / "test_runner_parts"
TEST_RUNNER_PARTS = ("core", "runner", "sync", "hooks", "harness", "skills_env", "public_docs", "misc")


def runner_source_paths() -> list[Path]:
    """test_runner.py and its parts, in load order."""
    return [Path(__file__).resolve(), *(TEST_RUNNER_PARTS_DIR / f"{name}.py" for name in TEST_RUNNER_PARTS)]


_unlisted = sorted({path.stem for path in TEST_RUNNER_PARTS_DIR.glob("*.py")} - set(TEST_RUNNER_PARTS))
if _unlisted:
    raise SystemExit(f"test_runner_parts files not listed in TEST_RUNNER_PARTS: {_unlisted}")
for _part in TEST_RUNNER_PARTS:
    _part_path = TEST_RUNNER_PARTS_DIR / f"{_part}.py"
    exec(compile(_part_path.read_text(encoding="utf-8"), str(_part_path), "exec"), globals())
del _part, _part_path, _unlisted


HOST_INTEGRATION_TESTS = (
    test_codex_skill_loader_gate,
    test_verify_after_full_sync,
)


TESTS = [
    test_playwright_wrapper_keeps_daily_chrome_out_of_test_launches,
    test_runner_preflight,
    test_root_snapshot_includes_untracked_skill_sources,
    test_runner_harness_isolation,
    test_runner_harness_catches_system_exit,
    test_runner_main_failure_contract,
    test_runner_real_codex_home_guard,
    test_runner_reports_skips_distinctly,
    test_runner_host_only_profile_contract,
    test_runner_required_profile_rejects_skips,
    test_runner_cli_parses_host_only_profile,
    test_runner_cli_parses_lane_profile,
    test_runner_docs_lane_selection_contract,
    test_host_gates_skip_only_when_required_capability_is_unavailable,
    test_verify_supports_skip_check_argument,
    test_verify_skips_managed_skill_presence_behavior,
    test_shared_skill_check_ignores_python_cache,
    test_codex_version_policy_accepts_current_cli,
    test_codex_upgrade_tests_the_new_version_and_goes_back_when_a_probe_fails,
    test_codex_cli_resolver_skips_broken_candidates,
    test_skill_compatibility_checker_contract,
    test_skill_link_exceptions_cover_only_listed_links,
    test_claude_skill_link_targets_need_read_rules,
    test_codex_skill_loader_system_snapshot_rule,
    test_codex_skill_loader_gate,
    test_sync_retired_hooks_check_before_move,
    test_sync_retired_skills_move_only_matching_copies,
    test_selected_skill_sync_contract,
    test_sync_renders_template_and_copies_skills,
    test_sync_rejects_retired_hook_nonregular_before_runtime_writes,
    test_sync_preserves_runtime_plugin_state,
    test_sync_moves_hook_state_with_its_hook,
    test_owner_disabled_hooks_are_reported_not_failed,
    test_sync_registers_and_installs_superpowers_plugin,
    test_sync_dry_run_matches_real_sync,
    test_sync_transition_matrix_v0,
    test_sync_goes_back_with_a_revert_commit,
    test_sync_backup_dir_v0,
    test_sync_approved_digest_authority,
    test_sync_phase0_pre_preflight_matrix,
    test_sync_runtime_transaction_rollback_and_locking,
    test_loaded_state_readback_sync_matrix,
    test_delivery_harness_framework_stays_generic,
    test_delivery_harness_framework_routes_runtime_helpers,
    test_delivery_harness_framework_eval_matrix,
    test_dual_committee_review_loop_skill_contract,
    test_repo_branch_cleanup_supports_system_bash,
    test_sync_agents_only_copies_and_backs_up_agents,
    test_sync_agents_file_only_preserves_local_files,
    test_harness_runtime_surfaces_exist_and_parse,
    test_surfaces_manifest_no_orphans,
    test_check_surfaces_reports_drift,
    test_check_surfaces_validates_public_nav,
    test_dhf_incubation_artifacts_exist_and_parse,
    test_dhf_consumer_compatibility_checker,
    test_dhf_release_pin,
    test_dhf_packet_schema_examples,
    test_ci_workflow_runs_green_gate,
    test_skill_governance_audit_cli,
    test_skill_governance_freeze_review_policy_doc,
    test_hook_registration_single_source,
    test_session_start_registration_check,
    test_codex_task_group_grant_check,
    test_dhf_dispatcher_global_registration_and_hook_order,
    test_dhf_skill_contract,
    test_harness_checkpoint_recover_roundtrip,
    test_dhf_preprompt_states_owner_profile_and_phase,
    test_harness_status_compatibility,
    test_shipq_lifecycle_verification_uses_repo_gate,
    test_harness_agent_brief_template,
    test_lifecycle_skill_routing_doc_is_discoverable,
    test_writing_skill_routing_contract,
    test_runtime_rollback_prevention_v0_negative_coverage,
    test_sync_local_main_fast_forwards_when_clean_and_behind_only,
    test_sync_local_main_skips_dirty_worktree,
    test_dhf_conformance_table_and_version_rule,
    test_status_reports_unrecognized_guard_calls,
    test_harness_guard_governed_profile,
    test_runtime_immutable_flags,
    test_harness_guard_governed_command_rule,
    test_guard_light_profile_decisions_unchanged,
    test_guard_core_is_host_neutral_and_bundled,
    test_claude_code_guard_adapter,
    test_harness_guard_fault_blocks_mutations,
    test_harness_guard_policy_decisions,
    test_harness_guard_invocation_receipt,
    test_harness_guard_protects_hook_registration_file,
    test_harness_guard_protects_task_program_and_session_records,
    test_harness_guard_symlinked_protected_paths,
    test_guard_protects_every_registered_object_under_every_spelling,
    test_codex_hooks_run_on_registered_interpreter,
    test_live_runtime_harness_guard_smoke,
    test_harness_observer_and_bearing_do_not_import_guard,
    test_codex_task_declare_revoke_and_admin_allowlist,
    test_harness_env_gate_trace_observer_and_bearing,
    test_harness_scope_and_seven_target_manifests,
    test_harness_seven_target_promotion_wal_and_deployed_manifest,
    test_canonical_harness_hook_performance_budgets,
    test_harness_observer_loaded_receipt,
    test_harness_observer_evidence_minimization_matrix,
    test_plan_governor_schema_and_surface_contracts,
    test_plan_governor_cli_state_privacy_and_atomicity,
    test_plan_governor_decision_receipt_and_shipai_replay,
    test_plan_governor_skill_and_capability_branch_contract,
    test_plan_governor_temporary_home_hook_compatibility,
    test_harness_evidence_append_and_observer_failure_mode,
    test_harness_feedback_conversion_health,
    test_harness_report_cli_summarizes_evidence,
    test_harness_cost_report_rollout_fixture,
    test_harness_cost_report_uses_cost_relevant_config_keys,
    test_harness_refresh_identity_status_current_head,
    test_harness_refresh_identity_source_digest_is_shared_with_sync,
    test_harness_refresh_identity_refresh_order_and_approval,
    test_sync_unapproved_digest_points_to_identity_status,
    test_harness_agent_team_validator,
    test_agent_dispatch_gate,
    test_harness_checkpoint_field_limits,
    test_archive_harness_state_moves_verbatim,
    test_harness_checkpoint_helper,
    test_harness_requirements_validator,
    test_harness_ledger_contract,
    test_subconscious_reflect,
    test_harness_eval_tier1,
    test_harness_eval_tier2,
    test_harness_transition_record_and_query,
    test_compaction_recorder_records_host_events,
    test_compaction_probe_reads_recorded_ordinal,
    test_context_meter_persistence,
    test_session_bearing_hook,
    test_session_bearing_large_evidence_store,
    test_harness_recovery_smoke,
    test_harness_env_probe,
    test_sync_claude_injects_integration_block,
    test_sync_claude_installs_shared_skills,
    test_sync_claude_merges_managed_settings,
    test_verify_after_full_sync,
    test_verify_missing_codex_reports_failures_without_early_exit,
    test_verify_requires_superpowers_plugin_install_not_only_marketplace,
    test_verify_detects_enforcement_script_drift,
    test_capture_text_auto_classifies_input_types,
    test_headroom_filter_detects_modes_and_reports_stats,
    test_manage_agents_scan_backup_generate_restore,
    test_global_agents_authorization_and_mode_contract,
    test_subagent_role_routing_contract,
    test_global_agents_layering_workflow_and_size_contract,
    test_codex_fluent_active_session_report,
    test_codex_fluent_active_session_boundaries,
    test_codex_fluent_selection_contract,
    test_codex_fluent_timestamp_and_source_contract,
    test_codex_fluent_markdown_golden,
    test_codex_fluent_markdown_metadata_is_inert,
    test_codex_fluent_report_only_contract,
    test_public_dhf_information_architecture,
    test_dhf_language_switch_border_contract,
    test_dhf_source_repository_link_contract,
    test_dhf_public_truth_contract,
    test_dhf_public_metadata_contract,
    test_dhf_core_bilingual_parity_contract,
    test_dhf_touch_target_contract,
    test_case_site_stage_contract,
    test_public_status_bar_has_no_reverification_notice,
    test_public_dhf_architecture_status_alignment,
    test_dhf_models_and_patterns_information_architecture,
    test_dhf_memory_map_bilingual_information_architecture,
    test_dhf_value_evidence_information_architecture,
    test_dhf_value_page_has_single_local_navigation,
    test_dhf_evolution_bilingual_information_architecture,
    test_dhf_bridge_bilingual_vocabulary_contract,
    test_dhf_evidence_wave1_bilingual_information_architecture,
    test_dhf_evidence_wave2_bilingual_information_architecture,
    test_dhf_evidence_wave3_casebook_archive_and_information_architecture,
    test_dhf_evidence_wave4_recovery_information_architecture,
    test_dhf_evidence_child_navigation_and_controlled_recovery_contract,
    test_dhf_evidence_memory_keyword_contract,
    test_runner_registry_complete,
]


def main(argv=None):
    args = parse_runner_args(argv)
    selected_tests = select_registered_tests(TESTS, host_only=args.host_only, lane=args.lane, changed=args.changed)
    if args.lane != "full":
        print(f"lane={args.lane} changed={len(args.changed)} selected={len(selected_tests)}/{len(TESTS)}")
    codex_home = real_codex_home()
    before = real_home_snapshot(codex_home)
    exit_code = run_registered_tests(selected_tests, require_no_skips=args.host_only)
    for problem in real_home_writes(codex_home, before):
        print(f"[FAIL] real Codex home: {problem}")
        exit_code = 1
    if exit_code:
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
