#!/usr/bin/env bash
set -euo pipefail

# 对复现后的双环境做一致性校验，并记录测试证据。
REPO_ROOT=""
CODEX_HOME="${HOME}/.codex"
CLAUDE_HOME="${HOME}/.claude"
GEMINI_HOME="${HOME}/.gemini"
ACCEPTED_CODEX_VERSION_PREFIXES=("0.104.0" "0.130.0" "0.131.0" "0.133.0" "0.135.0" "0.136.0" "0.137.0" "0.138.0" "0.140.0" "0.142." "0.144." "0.147.0" "0.155.1" "0.172.0" "0.173.0")
SKIP_CHECKS=()
HARNESS_ONLY="false"

usage() {
  echo "Usage: verify_codex_env.sh --repo-root <path> [--codex-home <path>] [--claude-home <path>] [--gemini-home <path>] [--skip-check <name>] [--harness-only]"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo-root)
      REPO_ROOT="${2:-}"
      shift 2
      ;;
    --codex-home)
      CODEX_HOME="${2:-}"
      shift 2
      ;;
    --claude-home)
      CLAUDE_HOME="${2:-}"
      shift 2
      ;;
    --gemini-home)
      GEMINI_HOME="${2:-}"
      shift 2
      ;;
    --skip-check)
      SKIP_CHECKS+=("${2:-}")
      shift 2
      ;;
    --harness-only)
      HARNESS_ONLY="true"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage
      exit 1
      ;;
  esac
done

if [[ -z "${REPO_ROOT}" ]]; then
  echo "--repo-root is required" >&2
  usage
  exit 1
fi

lock_path="${REPO_ROOT}/locks/superpowers.lock"
if [[ ! -f "${lock_path}" ]]; then
  echo "Missing lock file: ${lock_path}" >&2
  exit 1
fi

expected_commit="$(awk -F= '/^commit=/{print $2}' "${lock_path}" | head -n1)"
if [[ -z "${expected_commit}" ]]; then
  echo "Missing commit in lock file" >&2
  exit 1
fi

should_skip() {
  local target="$1"
  local item
  if [[ ${#SKIP_CHECKS[@]} -eq 0 ]]; then
    return 1
  fi
  for item in "${SKIP_CHECKS[@]}"; do
    if [[ "${item}" == "${target}" ]]; then
      return 0
    fi
  done
  return 1
}

check() {
  local name="$1"
  local cmd="$2"
  if should_skip "${name}"; then
    echo "SKIP:${name}"
    return 0
  fi
  if bash -c "${cmd}" >/dev/null 2>&1; then
    echo "PASS:${name}"
  else
    echo "FAIL:${name}"
  fi
}

run_check() {
  local name="$1"
  shift
  if should_skip "${name}"; then
    echo "SKIP:${name}"
    return 0
  fi
  if "$@" >/dev/null 2>&1; then
    echo "PASS:${name}"
  else
    echo "FAIL:${name}"
  fi
}

superpowers_plugin_manifest_version_ok() {
  python3 - "${CODEX_HOME}/superpowers/.codex-plugin/plugin.json" <<'PY'
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
if not path.is_file():
    raise SystemExit(1)
payload = json.loads(path.read_text(encoding="utf-8"))
raise SystemExit(0 if payload.get("name") == "superpowers" and payload.get("version") == "6.2.0" else 1)
PY
}

superpowers_marketplace_registered_ok() {
  CODEX_HOME="${CODEX_HOME}" "${CODEX_BIN}" plugin marketplace list --json |
    python3 -c 'import json, os, sys; expected = os.path.realpath(sys.argv[1]); data = json.load(sys.stdin); sys.exit(0 if any(m.get("name") == "superpowers-dev" and os.path.realpath(m.get("root", "")) == expected for m in data.get("marketplaces", [])) else 1)' "${CODEX_HOME}/superpowers"
}

superpowers_plugin_installed_ok() {
  CODEX_HOME="${CODEX_HOME}" "${CODEX_BIN}" plugin list --json |
    python3 -c 'import json, sys; data = json.load(sys.stdin); sys.exit(0 if any(p.get("pluginId") == "superpowers@superpowers-dev" and p.get("installed") is True and p.get("enabled") is True and p.get("version") == "6.2.0" for p in data.get("installed", [])) else 1)'
}

skill_compatibility_ok() {
  STRICT_RUNTIME_PARITY=1 python3 "${REPO_ROOT}/scripts/check_skill_compatibility.py" \
    --repo-root "${REPO_ROOT}" \
    --codex-home "${CODEX_HOME}" \
    --json
}

harness_guard_targets_ok() {
  python3 - "${REPO_ROOT}" "${CODEX_HOME}" <<'PY'
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

repo = Path(sys.argv[1]).resolve()
home = Path(sys.argv[2]).resolve()
manifest_path = repo / "codex" / "runtime" / "harness-guard-targets.json"
deployed_path = home / "harness" / "deployed-manifest.json"
try:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    targets = manifest["targets"]
    deployed = json.loads(deployed_path.read_text(encoding="utf-8"))
    deployed_entries = deployed["files"]
except (OSError, KeyError, TypeError, json.JSONDecodeError):
    raise SystemExit(1)
if manifest.get("schema_version") != 1 or len(targets) != 7:
    raise SystemExit(1)
if any(item.get("source") == "codex/runtime/tool-policy.json" for item in targets):
    raise SystemExit(1)
for item in targets:
    source = (repo / item["source"]).resolve()
    target = (home / item["target"]).resolve()
    if repo not in source.parents or home not in target.parents:
        raise SystemExit(1)
    if not source.is_file() or not target.is_file() or source.read_bytes() != target.read_bytes():
        raise SystemExit(1)
    if stat.S_IMODE(target.stat().st_mode) != item["mode"]:
        raise SystemExit(1)
expected_paths = {item["target"] for item in targets}
expected_paths.update(f"hooks/{path.name}" for path in (repo / "codex" / "hooks").glob("*.py"))
seen = set()
for entry in deployed_entries:
    relative = entry.get("path")
    if not isinstance(relative, str) or relative in seen:
        raise SystemExit(1)
    seen.add(relative)
    path = (home / relative).resolve()
    if home not in path.parents or not path.is_file() or entry.get("type") != "file":
        raise SystemExit(1)
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry.get("sha256"):
        raise SystemExit(1)
    if stat.S_IMODE(path.stat().st_mode) != entry.get("mode"):
        raise SystemExit(1)
if seen != expected_paths:
    raise SystemExit(1)
PY
}

if [[ "${HARNESS_ONLY}" == "true" ]]; then
  if harness_guard_targets_ok; then
    echo "PASS:harness_guard_targets"
    exit 0
  fi
  echo "FAIL:harness_guard_targets"
  exit 1
fi

results=()
results+=("$(check os_darwin '[[ "$(uname -s)" == "Darwin" ]]')")
results+=("$(check arch_arm64 '[[ "$(uname -m)" == "arm64" ]]')")
CODEX_BIN=""
if should_skip "cmd_codex"; then
  cmd_codex_result="SKIP:cmd_codex"
elif CODEX_BIN="$("${REPO_ROOT}/codex/runtime/resolve_codex_cli.sh" 2>/dev/null)"; then
  cmd_codex_result="PASS:cmd_codex"
else
  cmd_codex_result="FAIL:cmd_codex"
fi
results+=("${cmd_codex_result}")
results+=("$(check cmd_go 'command -v go')")
results+=("$(check cmd_node 'command -v node && command -v npx')")
results+=("$(check chrome_devtools_mcp_bin_exists '[[ -x "$(npm prefix -g)/bin/chrome-devtools-mcp" ]]')")
results+=("$(check app_google_chrome 'open -Ra "Google Chrome"')")

results+=("$(check codex_home_exists '[[ -d "'"${CODEX_HOME}"'" ]]')")
results+=("$(check codex_config_exists '[[ -f "'"${CODEX_HOME}"'"/config.toml ]]')")
results+=("$(check codex_agents_source_exists '[[ -f "'"${REPO_ROOT}"'"/codex/AGENTS.md ]]')")
results+=("$(check codex_agents_exists '[[ -f "'"${CODEX_HOME}"'"/AGENTS.md ]]')")
results+=("$(check codex_remote_access_source_exists '[[ -f "'"${REPO_ROOT}"'"/codex/remote-access.md ]]')")
results+=("$(check codex_remote_access_exists '[[ -f "'"${CODEX_HOME}"'"/remote-access.md ]]')")
results+=("$(check codex_remote_hosts_source_exists '[[ -f "'"${REPO_ROOT}"'"/codex/remote-hosts.md ]]')")
results+=("$(check codex_remote_hosts_exists '[[ -f "'"${CODEX_HOME}"'"/remote-hosts.md ]]')")
results+=("$(check codex_hooks_source_exists 'python3 "'"${REPO_ROOT}"'"/scripts/hook_registration.py source --template "'"${REPO_ROOT}"'"/codex/config.template.toml')")
results+=("$(check codex_hooks_exists 'python3 "'"${REPO_ROOT}"'"/scripts/hook_registration.py source --template "'"${CODEX_HOME}"'"/config.toml')")
results+=("$(check codex_hook_script_exists '[[ -f "'"${CODEX_HOME}"'"/hooks/session_start_require_naming.py ]]')")
results+=("$(check codex_harness_guard_hook_exists '[[ -f "'"${CODEX_HOME}"'"/hooks/harness_guard.py ]]')")
results+=("$(check codex_harness_observer_hook_exists '[[ -f "'"${CODEX_HOME}"'"/hooks/harness_observer.py ]]')")
results+=("$(check codex_retired_router_source_absent '[[ ! -e "'"${REPO_ROOT}"'"/codex/hooks/model_router.py && ! -L "'"${REPO_ROOT}"'"/codex/hooks/model_router.py ]]')")
results+=("$(check codex_retired_router_runtime_absent '[[ ! -e "'"${CODEX_HOME}"'"/hooks/model_router.py && ! -L "'"${CODEX_HOME}"'"/hooks/model_router.py ]]')")
results+=("$(check codex_dhf_preprompt_hook_exists '[[ -f "'"${CODEX_HOME}"'"/hooks/dhf_preprompt.py ]]')")
results+=("$(check codex_retired_shipq_adapter_source_absent '[[ ! -e "'"${REPO_ROOT}"'"/codex/hooks/shipq_dhf_preprompt.py && ! -L "'"${REPO_ROOT}"'"/codex/hooks/shipq_dhf_preprompt.py ]]')")
results+=("$(check codex_retired_shipq_adapter_runtime_absent '[[ ! -e "'"${CODEX_HOME}"'"/hooks/shipq_dhf_preprompt.py && ! -L "'"${CODEX_HOME}"'"/hooks/shipq_dhf_preprompt.py ]]')")
results+=("$(check codex_retired_verification_loop_source_absent '[[ ! -e "'"${REPO_ROOT}"'"/codex/skills/verification-loop && ! -L "'"${REPO_ROOT}"'"/codex/skills/verification-loop ]]')")
results+=("$(check codex_retired_verification_loop_runtime_absent '[[ ! -e "'"${CODEX_HOME}"'"/skills/verification-loop && ! -L "'"${CODEX_HOME}"'"/skills/verification-loop ]]')")
results+=("$(check codex_runtime_tool_policy_exists '[[ -f "'"${CODEX_HOME}"'"/runtime/tool-policy.json ]]')")
results+=("$(check codex_runtime_cli_resolver_exists '[[ -x "'"${CODEX_HOME}"'"/runtime/resolve_codex_cli.sh ]]')")
results+=("$(check codex_runtime_evidence_schema_exists '[[ -f "'"${CODEX_HOME}"'"/runtime/evidence.schema.json ]]')")
results+=("$(check codex_runtime_decision_evidence_schema_exists '[[ -f "'"${CODEX_HOME}"'"/runtime/evidence/decision-evidence.schema.json ]]')")
results+=("$(check codex_runtime_routine_gate_receipt_schema_exists '[[ -f "'"${CODEX_HOME}"'"/runtime/evidence/routine-gate-receipt.schema.json ]]')")
results+=("$(check codex_zsh_title_hook_exists '[[ -f "'"${CODEX_HOME}"'"/zsh/codex-session-title.zsh ]]')")
results+=("$(run_check harness_guard_targets harness_guard_targets_ok)")
results+=("$(check codex_config_has_chrome_devtools_mcp 'rg -n "\[mcp_servers\.\"chrome-devtools\"\]" "'"${CODEX_HOME}"'"/config.toml')")
results+=("$(check codex_config_chrome_devtools_no_usage_statistics 'rg -n -- "--no-usage-statistics" "'"${CODEX_HOME}"'"/config.toml')")
results+=("$(check codex_config_chrome_devtools_no_performance_crux 'rg -n -- "--no-performance-crux" "'"${CODEX_HOME}"'"/config.toml')")
results+=("$(check codex_config_hooks_enabled 'rg -n "^hooks = true$" "'"${CODEX_HOME}"'"/config.toml')")
results+=("$(check codex_config_legacy_hooks_absent '! rg -n "^codex_hooks[[:space:]]*=" "'"${CODEX_HOME}"'"/config.toml')")
results+=("$(check codex_config_placeholder_resolved '! rg -n "\$\{[A-Z0-9_]+\}" "'"${CODEX_HOME}"'"/config.toml')")
results+=("$(check codex_superpowers_git '[[ -d "'"${CODEX_HOME}"'"/superpowers/.git ]]')")
results+=("$(check codex_superpowers_commit '[[ "$(git -C "'"${CODEX_HOME}"'"/superpowers rev-parse HEAD)" == "'"${expected_commit}"'" ]]')")
results+=("$(run_check codex_superpowers_plugin_manifest_version superpowers_plugin_manifest_version_ok)")
results+=("$(run_check codex_superpowers_marketplace_registered superpowers_marketplace_registered_ok)")
results+=("$(run_check codex_superpowers_plugin_installed superpowers_plugin_installed_ok)")
results+=("$(check codex_agents_has_gate 'rg -n "P0 强制验证门禁|Verification Gate" "'"${CODEX_HOME}"'"/AGENTS.md')")
results+=("$(check codex_agents_has_layering 'rg -n "^## Layering$" "'"${CODEX_HOME}"'"/AGENTS.md')")
results+=("$(check codex_agents_has_remote_operations 'rg -n "^## Remote Operations$" "'"${CODEX_HOME}"'"/AGENTS.md')")
results+=("$(check codex_agents_routes_remote_access 'rg -n "remote-access.md" "'"${CODEX_HOME}"'"/AGENTS.md')")
results+=("$(check codex_agents_has_repo_expectations 'rg -n "^## Repo AGENTS Expectations$" "'"${CODEX_HOME}"'"/AGENTS.md')")
results+=("$(check codex_agents_session_naming_rule 'rg -n "<项目缩写>-<YYYYMMDD>-<概要>" "'"${CODEX_HOME}"'"/AGENTS.md')")
results+=("$(check codex_agents_runtime_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/AGENTS.md "'"${CODEX_HOME}"'"/AGENTS.md' )")
results+=("$(check codex_remote_access_runtime_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/remote-access.md "'"${CODEX_HOME}"'"/remote-access.md' )")
results+=("$(check codex_remote_hosts_runtime_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/remote-hosts.md "'"${CODEX_HOME}"'"/remote-hosts.md' )")
results+=("$(check codex_hooks_runtime_matches_source 'python3 "'"${REPO_ROOT}"'"/scripts/hook_registration.py compare --template "'"${REPO_ROOT}"'"/codex/config.template.toml --config "'"${CODEX_HOME}"'"/config.toml' )")
results+=("$(check codex_hooks_json_has_no_managed_hooks 'python3 "'"${REPO_ROOT}"'"/scripts/hook_registration.py no-managed --hooks-json "'"${CODEX_HOME}"'"/hooks.json' )")
results+=("$(check codex_hook_session_start_runtime_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/hooks/session_start_require_naming.py "'"${CODEX_HOME}"'"/hooks/session_start_require_naming.py' )")
results+=("$(check codex_hook_harness_guard_runtime_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/hooks/harness_guard.py "'"${CODEX_HOME}"'"/hooks/harness_guard.py' )")
results+=("$(check codex_hook_harness_observer_runtime_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/hooks/harness_observer.py "'"${CODEX_HOME}"'"/hooks/harness_observer.py' )")
results+=("$(check codex_hook_dhf_preprompt_runtime_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/hooks/dhf_preprompt.py "'"${CODEX_HOME}"'"/hooks/dhf_preprompt.py' )")
results+=("$(check codex_runtime_tool_policy_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/runtime/tool-policy.json "'"${CODEX_HOME}"'"/runtime/tool-policy.json' )")
results+=("$(check codex_runtime_cli_resolver_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/runtime/resolve_codex_cli.sh "'"${CODEX_HOME}"'"/runtime/resolve_codex_cli.sh' )")
results+=("$(check codex_runtime_evidence_schema_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/runtime/evidence.schema.json "'"${CODEX_HOME}"'"/runtime/evidence.schema.json' )")
results+=("$(check codex_runtime_decision_evidence_schema_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/runtime/evidence/decision-evidence.schema.json "'"${CODEX_HOME}"'"/runtime/evidence/decision-evidence.schema.json' )")
results+=("$(check codex_runtime_routine_gate_receipt_schema_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/runtime/evidence/routine-gate-receipt.schema.json "'"${CODEX_HOME}"'"/runtime/evidence/routine-gate-receipt.schema.json' )")
results+=("$(check codex_zsh_title_runtime_matches_source 'cmp -s "'"${REPO_ROOT}"'"/codex/zsh/codex-session-title.zsh "'"${CODEX_HOME}"'"/zsh/codex-session-title.zsh' )")

results+=("$(check claude_home_exists '[[ -d "'"${CLAUDE_HOME}"'" ]]')")
results+=("$(check claude_main_exists '[[ -f "'"${CLAUDE_HOME}"'"/CLAUDE.md ]]')")
results+=("$(check claude_workflow_exists '[[ -d "'"${CLAUDE_HOME}"'"/workflow ]]')")
results+=("$(check claude_workflow_skills '[[ -f "'"${CLAUDE_HOME}"'"/workflow/skills/verification-before-completion/SKILL.md ]]')")
results+=("$(check claude_integration_block 'rg -n "ccwf:integration:start|ccwf:integration:end" "'"${CLAUDE_HOME}"'"/CLAUDE.md')")
results+=("$(check claude_security_scan_script '[[ -x "'"${CLAUDE_HOME}"'"/workflow/scripts/scan_skill_security.sh ]]')")

claude_shared_skills_manifest="${REPO_ROOT}/claude/shared-skills.txt"
results+=("$(check claude_shared_skills_manifest '[[ -f "'"${claude_shared_skills_manifest}"'" ]]')")
if [[ -f "${claude_shared_skills_manifest}" ]]; then
  while IFS= read -r line || [[ -n "${line}" ]]; do
    skill="${line%%#*}"
    skill="${skill//[[:space:]]/}"
    [[ -z "${skill}" ]] && continue
    if [[ ! "${skill}" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]]; then
      results+=("FAIL:claude_shared_skill_name_valid")
      continue
    fi
    results+=("$(check "claude_shared_skill_${skill}_matches_source" 'diff -rq -x __pycache__ "'"${REPO_ROOT}"'"/codex/skills/'"${skill}"' "'"${CLAUDE_HOME}"'"/skills/'"${skill}"'')")
  done < "${claude_shared_skills_manifest}"
fi

claude_managed_settings_ok() {
  python3 - "${REPO_ROOT}/claude/settings.managed.json" "${CLAUDE_HOME}/settings.json" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    managed = json.load(handle)["permissions"]
with open(sys.argv[2], encoding="utf-8") as handle:
    permissions = json.load(handle).get("permissions", {})
missing = [entry for key, entries in managed.items() for entry in entries if entry not in permissions.get(key, [])]
sys.exit(1 if missing else 0)
PY
}
results+=("$(run_check claude_settings_managed_permissions claude_managed_settings_ok)")
results+=("$(run_check claude_skill_link_targets_readable python3 "${REPO_ROOT}/scripts/claude_skill_link_reads.py" --claude-home "${CLAUDE_HOME}")")

repo_skills_dir="${REPO_ROOT}/codex/skills"
codex_skills_dir="${CODEX_HOME}/skills"
if [[ -d "${repo_skills_dir}" ]]; then
  repo_skills_count="$(find "${repo_skills_dir}" -mindepth 1 -maxdepth 1 -type d ! -name '.*' | wc -l | tr -d ' ')"
else
  repo_skills_count=0
fi
if [[ -d "${codex_skills_dir}" ]]; then
  codex_skills_count="$(find "${codex_skills_dir}" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')"
else
  codex_skills_count=0
fi
missing_managed_skills=0
if should_skip "skills_managed_present"; then
  results+=("SKIP:skills_managed_present")
elif [[ ! -d "${repo_skills_dir}" || ! -d "${codex_skills_dir}" ]]; then
  results+=("FAIL:skills_managed_present")
else
  while IFS= read -r skill_dir; do
    skill_name="$(basename "${skill_dir}")"
    if [[ ! -d "${codex_skills_dir}/${skill_name}" ]]; then
      missing_managed_skills=$((missing_managed_skills + 1))
    fi
  done < <(find "${repo_skills_dir}" -mindepth 1 -maxdepth 1 -type d ! -name '.*' | sort)
  if [[ "${missing_managed_skills}" -eq 0 ]]; then
    results+=("PASS:skills_managed_present")
  else
    results+=("FAIL:skills_managed_present")
  fi
fi
results+=("$(run_check codex_skill_compatibility skill_compatibility_ok)")

codex_version="unavailable"
LOCAL_PROBE_RECEIPT="${CODEX_HOME}/harness/host-probe-receipt.json"
if should_skip "codex_version"; then
  results+=("SKIP:codex_version")
elif [[ "${cmd_codex_result}" == PASS:* ]]; then
  if codex_version_output="$("${CODEX_BIN}" --version 2>/dev/null | awk '{print $2}')" && [[ -n "${codex_version_output}" ]]; then
    codex_version="${codex_version_output}"
    codex_version_ok="false"
    for accepted_prefix in "${ACCEPTED_CODEX_VERSION_PREFIXES[@]}"; do
      if [[ "${codex_version}" == "${accepted_prefix}"* ]]; then
        codex_version_ok="true"
        break
      fi
    done
    # A version outside the list is accepted on this machine when the host probes
    # were run on it here (scripts/codex_upgrade.sh); the next check judges their results.
    if [[ "${codex_version_ok}" != "true" ]]; then
      local_probe_version="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("host_version",""))' "${LOCAL_PROBE_RECEIPT}" 2>/dev/null || true)"
      if [[ -n "${local_probe_version}" && "${local_probe_version}" == "${codex_version}" ]]; then
        codex_version_ok="true"
      fi
    fi
    if [[ "${codex_version_ok}" == "true" ]]; then
      results+=("PASS:codex_version")
    else
      results+=("FAIL:codex_version")
    fi
  else
    results+=("FAIL:codex_version")
  fi
elif [[ "${cmd_codex_result}" == SKIP:* ]]; then
  results+=("SKIP:codex_version")
else
  results+=("FAIL:codex_version")
fi

# Version rule: an accepted Codex version is not enough. Every function the
# conformance table claims as enforced on Codex needs a passing host probe
# receipt taken on the version that is installed now.
if should_skip "codex_host_probe_receipt"; then
  results+=("SKIP:codex_host_probe_receipt")
elif [[ "${codex_version}" == "unavailable" ]]; then
  results+=("SKIP:codex_host_probe_receipt")
elif python3 "${REPO_ROOT}/scripts/dhf_conformance.py" --repo-root "${REPO_ROOT}" require-receipt --host codex-cli --host-version "${codex_version}" --local-receipt "${LOCAL_PROBE_RECEIPT}" >/dev/null; then
  results+=("PASS:codex_host_probe_receipt")
else
  results+=("FAIL:codex_host_probe_receipt")
fi

# agy: when agy is on this machine, the global DHF adapter (Restrict and Observe) must be
# able to run and fail closed. agy lets every call through when its hook cannot
# start, so doctor checks the installation from outside agy. The installed agy
# version also needs passing host probe receipts, as Codex does above.
if should_skip "agy_guard_installation"; then
  results+=("SKIP:agy_guard_installation")
elif ! command -v agy >/dev/null 2>&1; then
  results+=("SKIP:agy_guard_installation")
elif python3 "${REPO_ROOT}/scripts/dhf_conformance.py" --repo-root "${REPO_ROOT}" doctor --host agy-cli --gemini-home "${GEMINI_HOME}" >/dev/null; then
  results+=("PASS:agy_guard_installation")
else
  results+=("FAIL:agy_guard_installation")
fi

if should_skip "agy_host_probe_receipt"; then
  results+=("SKIP:agy_host_probe_receipt")
elif ! command -v agy >/dev/null 2>&1; then
  results+=("SKIP:agy_host_probe_receipt")
elif python3 "${REPO_ROOT}/scripts/dhf_conformance.py" --repo-root "${REPO_ROOT}" require-receipt --host agy-cli --local-receipt "${GEMINI_HOME}/dhf/host-probe-receipt.json" >/dev/null; then
  results+=("PASS:agy_host_probe_receipt")
else
  results+=("FAIL:agy_host_probe_receipt")
fi

if [[ "${cmd_codex_result}" == PASS:* ]] && "${CODEX_BIN}" login status >/dev/null 2>&1; then
  login_status="authenticated"
elif [[ "${cmd_codex_result}" == PASS:* ]]; then
  login_status="not_authenticated"
else
  login_status="unavailable"
fi

failed=0
for line in "${results[@]}"; do
  echo "${line}"
  if [[ "${line}" == FAIL:* ]]; then
    failed=$((failed + 1))
  fi
done

# Hook on/off belongs to the owner (SHI-631): a disabled hook is reported, never a failure.
owner_disabled_hooks="$(python3 - "${REPO_ROOT}/scripts" "${CODEX_HOME}/config.toml" <<'PY' 2>/dev/null || true
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from hook_registration import disabled_managed_commands
config = Path(sys.argv[2])
disabled = disabled_managed_commands(config.read_text(encoding="utf-8")) if config.is_file() else []
print(", ".join(disabled) if disabled else "none")
PY
)"
echo "Owner-disabled hooks (reported, not a failure): ${owner_disabled_hooks:-unknown}"

report_file="${REPO_ROOT}/TEST_VERIFICATION.md"
{
  echo ""
  echo "## Dual Env Verification ($(date '+%Y-%m-%d %H:%M:%S'))"
  echo "- codex_home: ${CODEX_HOME}"
  echo "- claude_home: ${CLAUDE_HOME}"
  echo "- codex_version: ${codex_version}"
  echo "- accepted_codex_version_prefixes: ${ACCEPTED_CODEX_VERSION_PREFIXES[*]}"
  echo "- repo_skills_count: ${repo_skills_count}"
  echo "- codex_skills_count: ${codex_skills_count}"
  echo "- missing_managed_skills: ${missing_managed_skills}"
  echo "- expected_superpowers_commit: ${expected_commit}"
  echo "- auth_status: ${login_status}"
  echo "- owner_disabled_hooks: ${owner_disabled_hooks:-unknown}"
  echo ""
  echo "### Checks"
  for line in "${results[@]}"; do
    status="${line%%:*}"
    name="${line#*:}"
    if [[ "${status}" == "PASS" ]]; then
      echo "- [x] ${name}"
    elif [[ "${status}" == "SKIP" ]]; then
      echo "- [-] ${name} (skipped)"
    else
      echo "- [ ] ${name}"
    fi
  done
} >> "${report_file}"

if [[ ${failed} -gt 0 ]]; then
  if [[ " ${results[*]} " == *" FAIL:claude_skill_link_targets_readable "* ]]; then
    python3 "${REPO_ROOT}/scripts/claude_skill_link_reads.py" --claude-home "${CLAUDE_HOME}" || true
  fi
  for line in "${results[@]}"; do
    if [[ "${line}" == "FAIL:codex_version" || "${line}" == "FAIL:codex_host_probe_receipt" ]]; then
      echo "Codex CLI ${codex_version} has no passing host probe results on this machine. This is not a fault in the repository: Codex was upgraded, and the Guard was not yet tested on the new version. In a terminal, run: scripts/codex_upgrade.sh --probe" >&2
      break
    fi
  done
  echo "Verification failed with ${failed} failed checks." >&2
  exit 1
fi

echo "Verification passed."
if [[ "${login_status}" == "not_authenticated" ]]; then
  echo "Run 'codex login' to authenticate this machine."
fi
