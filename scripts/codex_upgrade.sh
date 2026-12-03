#!/usr/bin/env bash
# Upgrade Codex CLI as one deliberate step, or test the installed version.
#
#   scripts/codex_upgrade.sh <version>   install @openai/codex@<version>, run the host
#                                        probes on it, and go back to the version that
#                                        was installed before when a probe fails
#   scripts/codex_upgrade.sh --probe     run the host probes on the installed version
#
# The probes are scripts/codex_host_probes.py. They need the owner's commands
# (codex-task profile, declare, revoke) on a scratch workspace, so the owner runs
# this script, in a terminal. It does not work inside a Codex session.
# Passing results are kept in ~/.codex/harness/host-probe-receipt.json;
# scripts/verify_codex_env.sh reads them.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CODEX_HOME="${CODEX_HOME:-${HOME}/.codex}"
NPM_BIN="${CODEX_UPGRADE_NPM:-npm}"
CODEX_BIN="${CODEX_UPGRADE_CODEX:-codex}"
PROBES="${CODEX_UPGRADE_PROBES:-${REPO_ROOT}/scripts/codex_host_probes.py}"
RECEIPT="${CODEX_HOME}/harness/host-probe-receipt.json"
FAILED_RECEIPT="${CODEX_HOME}/harness/host-probe-receipt.failed.json"

usage() {
  echo "Usage: codex_upgrade.sh <version, for example 0.173.0> | --probe" >&2
}

installed_version() {
  "${CODEX_BIN}" --version | awk '{print $2}'
}

# Run the probes on the installed version. Results that pass replace the kept
# file; results that do not pass go to the .failed file and the kept file stays.
run_probes() {
  local candidate="${RECEIPT}.new" status=0
  mkdir -p "$(dirname "${RECEIPT}")"
  rm -f "${candidate}"
  python3 -B "${PROBES}" run --codex-bin "${CODEX_BIN}" --owner-steps --governed-repo "${REPO_ROOT}" --receipt "${candidate}" || status=$?
  if [[ ${status} -eq 0 && -f "${candidate}" ]]; then
    mv "${candidate}" "${RECEIPT}"
    rm -f "${FAILED_RECEIPT}"
    return 0
  fi
  if [[ -f "${candidate}" ]]; then
    mv "${candidate}" "${FAILED_RECEIPT}"
    echo "The results that did not pass are in ${FAILED_RECEIPT}" >&2
  fi
  return 1
}

if [[ $# -ne 1 ]]; then
  usage
  exit 2
fi

if [[ "$1" == "--probe" ]]; then
  version="$(installed_version)"
  if run_probes; then
    echo "Codex CLI ${version}: every host probe passed on this machine."
    exit 0
  fi
  echo "Codex CLI ${version}: not every host probe passed. Read the lines marked FAIL or NOT_RUN above." >&2
  exit 1
fi

target="$1"
if [[ ! "${target}" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  usage
  exit 2
fi

previous="$(installed_version)"
if [[ "${previous}" == "${target}" ]]; then
  echo "Codex CLI ${target} is installed already; running the host probes on it."
else
  echo "Installing Codex CLI ${target} (installed now: ${previous})"
  "${NPM_BIN}" install -g "@openai/codex@${target}"
  now="$(installed_version)"
  if [[ "${now}" != "${target}" ]]; then
    echo "After the installation the Codex command reports ${now}, not ${target}. Check which codex is first on PATH." >&2
    exit 1
  fi
fi

if run_probes; then
  echo "Codex CLI ${target}: every host probe passed on this machine. The upgrade is complete."
  exit 0
fi

if [[ "${previous}" != "${target}" ]]; then
  echo "Not every host probe passed on ${target}. Going back to ${previous}." >&2
  "${NPM_BIN}" install -g "@openai/codex@${previous}"
  echo "Codex CLI is ${previous} again." >&2
fi
exit 1
