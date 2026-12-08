# Part of test_runner.py (SHI-636). test_runner.py loads this file into its own
# module namespace, so names here are shared with every other part. Do not
# import this file directly; run `python3 test_runner.py`.


ROOT = Path(__file__).resolve().parent
# The public status date lives in one data file; tests compare pages with it (SHI-636).
DHF_PUBLIC_STATUS_FILE = ROOT / "docs" / "dhf-public-status.json"
DHF_STATUS_DATE = json.loads(DHF_PUBLIC_STATUS_FILE.read_text(encoding="utf-8"))["status_date"]
DHF_STATUS_MARKER = f'data-dhf-status="{DHF_STATUS_DATE}"'
BOOTSTRAP = ROOT / "bootstrap.sh"
SYNC = ROOT / "scripts" / "sync_codex_home.sh"
SYNC_CLAUDE = ROOT / "scripts" / "sync_claude_home.sh"
VERIFY = ROOT / "scripts" / "verify_codex_env.sh"
CODEX_CLI_RESOLVER = ROOT / "codex" / "runtime" / "resolve_codex_cli.sh"
CHECK_SKILL_COMPATIBILITY = ROOT / "scripts" / "check_skill_compatibility.py"
CLAUDE_SKILL_LINK_READS = ROOT / "scripts" / "claude_skill_link_reads.py"
CHECK_CODEX_SKILL_LOADER = ROOT / "scripts" / "check_codex_skill_loader.py"
GLOBAL_CODEX_AGENTS = ROOT / "codex" / "AGENTS.md"
SHIPQ_LIFECYCLE_SKILL = ROOT / "codex" / "skills" / "shipq-lifecycle-harness" / "SKILL.md"
DELIVERY_HARNESS_SKILL = ROOT / "codex" / "skills" / "delivery-harness-framework" / "SKILL.md"
OWNER_SKILL_ROUTING = ROOT / "codex" / "skills" / "owner-skill-routing" / "SKILL.md"
MANAGE_AGENTS = ROOT / "scripts" / "manage_agents.py"
HARNESS_EVIDENCE = ROOT / "scripts" / "harness_evidence.py"
HARNESS_REPORT = ROOT / "scripts" / "harness_report.py"
HARNESS_AGENT_TEAM = ROOT / "scripts" / "harness_agent_team.py"
HARNESS_CHECKPOINT = ROOT / "scripts" / "harness_checkpoint.py"
HARNESS_REQUIREMENTS = ROOT / "scripts" / "harness_requirements.py"
HARNESS_LEDGER = ROOT / "scripts" / "harness_ledger.py"
HARNESS_RECOVER = ROOT / "scripts" / "harness_recover.py"
HARNESS_ENV_PROBE = ROOT / "scripts" / "harness_env_probe.py"
CODEX_SUBCONSCIOUS = ROOT / "scripts" / "codex_subconscious.py"
HARNESS_EVAL = ROOT / "scripts" / "harness_eval.py"
HARNESS_TRANSITION = ROOT / "scripts" / "harness_transition.py"
COMPACTION_PROBE = ROOT / "codex" / "hooks" / "compaction_probe.py"
COMPACTION_RECORDER = ROOT / "codex" / "hooks" / "compaction_recorder.py"
CONTEXT_METER = ROOT / "codex" / "hooks" / "context_meter.py"
SESSION_BEARING = ROOT / "codex" / "hooks" / "session_bearing.py"
HARNESS_STATUS = ROOT / "scripts" / "harness_status.py"
CHECK_DHF_CONSUMER_COMPATIBILITY = ROOT / "scripts" / "check_dhf_consumer_compatibility.py"
HEADROOM_FILTER = ROOT / "scripts" / "headroom_filter.py"
AUDIT_SKILLS = ROOT / "scripts" / "audit_skills.py"
SYNC_LOCAL_MAIN_IF_SAFE = ROOT / "scripts" / "sync_local_main_if_safe.py"
HARNESS_REQUIREMENTS_TEMPLATE = ROOT / "codex" / "skills" / "delivery-harness-framework" / "templates" / "harness-requirements.md"
HARNESS_AGENT_BRIEF_TEMPLATE = ROOT / "codex" / "skills" / "delivery-harness-framework" / "templates" / "harness-agent-brief.md"
DHF_CONSUMER_COMPATIBILITY = ROOT / "docs" / "dhf-consumer-compatibility.json"
DHF_INCUBATION_PLAN = ROOT / "docs" / "plans" / "2026-06-15-dhf-incubation-plan.md"
DHF_PACKET_SCHEMA = ROOT / "codex" / "runtime" / "dhf-packet.schema.json"
SURFACES_MANIFEST = ROOT / "docs" / "surfaces.json"
CHECK_SURFACES = ROOT / "scripts" / "check_surfaces.py"
HARNESS_COST_REPORT = ROOT / "scripts" / "harness_cost_report.py"
HARNESS_REFRESH_IDENTITY = ROOT / "scripts" / "harness_refresh_identity.py"
HARNESS_COST_ROLLOUT_FIXTURE = ROOT / "tests" / "fixtures" / "rollout" / "token-count-event.jsonl"
CONFIG_IDENTITY_FIXTURES = ROOT / "tests" / "fixtures" / "config-identity"
HARNESS_AGENT_TEAM_FIXTURES = ROOT / "tests" / "fixtures" / "agent-team"
SKILL_GOVERNANCE_DOC = ROOT / "docs" / "skill-governance-20260608.md"
LIFECYCLE_SKILL_ROUTING_DOC = ROOT / "docs" / "LIFECYCLE_SKILL_ROUTING.md"
WRITING_SKILL_ROUTING_EVAL = ROOT / "docs" / "evals" / "writing-skill-routing-v1.json"
WRITING_SKILL_BEHAVIOR_RUNNER = ROOT / "scripts" / "run_writing_skill_behavior_eval.py"
LIFECYCLE_SKILL_ROUTING_HTML = ROOT / "docs" / "lifecycle-skill-routing-en.html"
BRANCH_CLEANUP = ROOT / "codex" / "skills" / "repo-branch-governance" / "scripts" / "cleanup_merged_branches.sh"
CI_WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"
PUBLIC_INDEX_HTML = ROOT / "docs" / "index.html"
PUBLIC_INDEX_EN_HTML = ROOT / "docs" / "index-en.html"
PUBLIC_INDEX_ZH_HTML = ROOT / "docs" / "index-zh.html"
PAGES_CNAME = ROOT / "docs" / "CNAME"
LIFECYCLE_FLOW_HTML = ROOT / "docs" / "project-lifecycle-harness-flow-cn.html"
BEGINNER_GUIDE_CN_HTML = ROOT / "docs" / "delivery-harness-beginner-guide-cn.html"
BEGINNER_GUIDE_EN_HTML = ROOT / "docs" / "delivery-harness-beginner-guide-en.html"
LIFECYCLE_FLOW_EN_HTML = ROOT / "docs" / "project-lifecycle-harness-flow-en.html"
LIFECYCLE_SKILLS_HTML = ROOT / "docs" / "project-lifecycle-harness-flow-skills.html"
LIFECYCLE_SKILLS_ZH_STATUS_HTML = ROOT / "docs" / "project-lifecycle-harness-flow-skills-zh-status-style.html"
LIFECYCLE_SKILLS_EN_STATUS_HTML = ROOT / "docs" / "project-lifecycle-harness-flow-skills-en-status-style.html"
LIFECYCLE_SKILLS_EN_ARCHIVE_HTML = ROOT / "docs" / "project-lifecycle-harness-flow-skills-en.html"
HARNESS_GUARD = ROOT / "codex" / "hooks" / "harness_guard.py"
TASK_STATE = ROOT / "codex" / "hooks" / "task_state.py"
HARNESS_OBSERVER = ROOT / "codex" / "hooks" / "harness_observer.py"
CODEX_TASK = ROOT / "codex" / "bin" / "codex-task"
HARNESS_SCOPE = ROOT / "codex" / "runtime" / "harness-scope.json"
HARNESS_GUARD_TARGETS = ROOT / "codex" / "runtime" / "harness-guard-targets.json"
GENERIC_DHF_PREPROMPT = ROOT / "codex" / "hooks" / "dhf_preprompt.py"
PLAN_GOVERNOR = ROOT / "scripts" / "plan_governor.py"
PLAN_GOVERNOR_SCHEMAS = [
    ROOT / "codex" / "runtime" / "evidence" / "plan-scope-envelope.schema.json",
    ROOT / "codex" / "runtime" / "evidence" / "plan-finding-decision.schema.json",
    ROOT / "codex" / "runtime" / "evidence" / "plan-governor-receipt.schema.json",
]
DHF_SKILL_CONTRACT_TEST = ROOT / "tests" / "test_dhf_skill_contract.py"
HARNESS_CHECKPOINT_RECOVER_TEST = ROOT / "tests" / "test_harness_checkpoint_recover.py"
DHF_PREPROMPT_TEST = ROOT / "tests" / "test_dhf_preprompt.py"


def prepare_test_loaded_readback(prepared: list[str]) -> None:
    if not prepared or str(prepared[0]) != str(SYNC) or "--codex-home" not in prepared:
        return
    codex_home = Path(prepared[prepared.index("--codex-home") + 1])
    manifest_path = codex_home / "harness" / "sync-manifest.json"
    receipt_path = codex_home / "harness" / "loaded-receipt.json"
    if not manifest_path.is_file():
        checkpoint = codex_home.parent / "loaded-readback-checkpoint.json"
        write(
            checkpoint,
            json.dumps(
                {
                    "command": "sync_codex_home.sh --bootstrap-loaded-readback",
                    "exit_code": 0,
                    "key_output": "test fixture owner bootstrap",
                    "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
                }
            ),
        )
        prepared.extend(["--bootstrap-loaded-readback", "--operator-checkpoint", str(checkpoint)])
    elif not receipt_path.exists():
        observer = codex_home / "hooks" / "harness_observer.py"
        if observer.is_file():
            write(
                receipt_path,
                json.dumps(
                    {
                        "schema_version": 1,
                        "hook_path": str(observer.resolve()),
                        "self_digest": hashlib.sha256(observer.read_bytes()).hexdigest(),
                        "session_id": "test-fixture",
                        "event_kind": "PostToolUse",
                        "written_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    },
                    sort_keys=True,
                )
                + "\n",
            )


def run_process(cmd, cwd=None, env=None, *, approve_source=True, prepare_loaded_readback=True):
    prepared = list(cmd)
    if approve_source and prepared and str(prepared[0]) == str(SYNC) and "--repo-root" in prepared:
        repo_index = prepared.index("--repo-root") + 1
        prepared[repo_index] = str(phase0_approved_source(Path(prepared[repo_index])))
    if prepare_loaded_readback:
        prepare_test_loaded_readback(prepared)
    return subprocess.run(prepared, cwd=cwd, capture_output=True, text=True, check=False, env=env)


def run(cmd, cwd=None, env=None, *, approve_source=True):
    proc = run_process(cmd, cwd=cwd, env=env, approve_source=approve_source)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def run_with_input(cmd, input_text, env=None):
    proc = subprocess.run(cmd, input=input_text, capture_output=True, text=True, check=False, env=env)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def require(condition, message):
    if not condition:
        print(f"[FAIL] {message}")
        sys.exit(1)


def verify_check_names() -> set[str]:
    """Every check name that scripts/verify_codex_env.sh can print, read from its source."""
    names = set()
    for line in VERIFY.read_text(encoding="utf-8").splitlines():
        for marker in ("$(check ", "$(run_check ", 'should_skip "'):
            if marker in line:
                name = line.split(marker, 1)[1].split()[0].strip("\"';")
                if "${" not in name:
                    names.add(name)
    return names


def require_only_skipped(out: str, tested: set[str]) -> None:
    """A fixture verify run skips every check but the tested ones; a check that ran means verify_check_names missed it."""
    ran = sorted(line for line in out.splitlines()
                 if line.startswith(("PASS:", "FAIL:")) and line.split(":", 1)[1] not in tested)
    require(not ran, f"verify ran checks that the fixture meant to skip: {ran}. "
                     "verify_check_names() in test_runner_parts/core.py must find each check name of scripts/verify_codex_env.sh")


class SkipTest(Exception):
    pass


CONFIG_TEMPLATE = ROOT / "codex" / "config.template.toml"
HOOK_REGISTRATION = ROOT / "scripts" / "hook_registration.py"
MANAGED_HOOK_TABLES_FIXTURE = (
    "\n[[hooks.SessionStart]]\nmatcher = \"startup\"\n[[hooks.SessionStart.hooks]]\ntype = \"command\"\n"
    "command = \"/usr/bin/python3 ~/.codex/hooks/session_bearing.py\"\n"
    "\n[[hooks.PreToolUse]]\nmatcher = \"*\"\n[[hooks.PreToolUse.hooks]]\ntype = \"command\"\n"
    "command = \"/usr/bin/python3 ~/.codex/hooks/harness_guard.py\"\n"
    "\n[[hooks.PostToolUse]]\nmatcher = \"*\"\n[[hooks.PostToolUse.hooks]]\ntype = \"command\"\n"
    "command = \"/usr/bin/python3 ~/.codex/hooks/harness_observer.py\"\n"
)


def load_source_hooks():
    """DHF hook registration from its single source, in the legacy hooks.json shape."""
    import tomllib

    return {"hooks": tomllib.loads(CONFIG_TEMPLATE.read_text(encoding="utf-8")).get("hooks", {})}


def require_tool_or_skip(tool: str) -> str:
    code, out, err = run(["bash", "-lc", f"command -v {tool}"])
    if code != 0:
        raise SkipTest(f"missing setup tool {tool}")
    return out


class TestRunResult:
    def __init__(self, ran_names: list[str], failures: list[tuple[str, str]], skipped_names: list[str] | None = None) -> None:
        self.ran_names = ran_names
        self.failures = failures
        self.skipped_names = skipped_names or []

    @property
    def ran(self) -> int:
        return len(self.ran_names)

    @property
    def failed(self) -> int:
        return len(self.failures)

    @property
    def skipped(self) -> int:
        return len(self.skipped_names)

    @property
    def passed(self) -> int:
        return self.ran - self.failed - self.skipped


def run_all(tests: list, *, fail_output=None) -> TestRunResult:
    if fail_output is None:
        fail_output = sys.stdout

    ran_names: list[str] = []
    failures: list[tuple[str, str]] = []
    skipped_names: list[str] = []
    for fn in tests:
        name = getattr(fn, "__name__", repr(fn))
        ran_names.append(name)
        try:
            fn()
        except KeyboardInterrupt:
            raise
        except SkipTest as exc:
            skipped_names.append(name)
            print(f"[SKIP] {name}: {exc}", file=fail_output)
        except (Exception, SystemExit) as exc:
            failures.append(
                (
                    name,
                    "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)),
                )
            )
            print(f"[FAIL] {name}: {exc}", file=fail_output)
    return TestRunResult(ran_names, failures, skipped_names)


def run_registered_tests(tests: list, *, output=None, error_output=None, require_no_skips: bool = False) -> int:
    if output is None:
        output = sys.stdout
    if error_output is None:
        error_output = sys.stderr

    result = run_all(tests, fail_output=output)
    print(f"ran={result.ran} passed={result.passed} skipped={result.skipped} failed={result.failed}", file=output)
    required_tests_skipped = require_no_skips and result.skipped
    if result.failed or result.ran != len(tests) or required_tests_skipped:
        for name, tb in result.failures:
            print(f"\n----- {name} -----\n{tb}", file=error_output)
        if result.ran != len(tests):
            print(f"expected={len(tests)} ran={result.ran}", file=error_output)
        if required_tests_skipped:
            print(f"required tests skipped: {', '.join(result.skipped_names)}", file=error_output)
        return 1

    print("[PASS] all tests", file=output)
    return 0


# Tests must not write the real Codex home. The observer writes its loaded
# receipt to $CODEX_HOME/harness/loaded-receipt.json and falls back to
# ~/.codex, so a test that runs it without CODEX_HOME rewrites the receipt that
# sync_codex_home.sh reads back (loaded_readback_mismatch). A Codex session on
# this machine may write the same file while the suite runs; its receipt names
# the installed hook, so only a write that names another hook path counts.
def real_codex_home() -> Path:
    return Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).expanduser()


def real_home_snapshot(codex_home: Path) -> dict:
    receipt = codex_home / "harness" / "loaded-receipt.json"
    try:
        data = receipt.read_bytes()
        return {"sha256": hashlib.sha256(data).hexdigest(), "mtime_ns": receipt.stat().st_mtime_ns}
    except FileNotFoundError:
        return {"sha256": None, "mtime_ns": None}


def real_home_writes(codex_home: Path, before: dict) -> list[str]:
    if real_home_snapshot(codex_home) == before:
        return []
    receipt = codex_home / "harness" / "loaded-receipt.json"
    installed_hook = str((codex_home / "hooks" / "harness_observer.py").resolve())
    try:
        hook_path = json.loads(receipt.read_text(encoding="utf-8")).get("hook_path")
    except (OSError, ValueError, AttributeError):
        hook_path = None
    if hook_path == installed_hook:
        return []
    return [
        f"a test rewrote {receipt} (hook_path={hook_path!r}). "
        "Give every test that runs a Codex hook its own home: env['CODEX_HOME'] = str(Path(tmp) / '.codex')."
    ]


# Docs lane: when a change set only touches documentation, run the registered
# tests that can observe those documents instead of the whole suite. Selection is
# a static reverse-reference lookup over this file: a test is selected when a
# string literal reachable from its body (directly, through module-level
# constants, or through helper functions it calls) names a changed path, one of
# its ancestor directories, its basename, or its top-level segment; and, second
# order, when the test names a script or hook module that itself mentions the
# changed path. Over-inclusion is accepted; exclusion must be provable.
DOCS_LANE_PATH_PREFIXES = ("docs/", "tasks/")
DOCS_LANE_TOP_LEVEL_FILES = ("README.md", "README.zh-CN.md", "AGENTS.md", "CONTEXT.md")
DOCS_LANE_MODULE_ROOTS = ("scripts", "codex/hooks", "codex/runtime")
DOCS_LANE_ALWAYS = ("test_runner_registry_complete", "test_runner_docs_lane_selection_contract")


def is_docs_lane_path(path: str) -> bool:
    return path in DOCS_LANE_TOP_LEVEL_FILES or path.startswith(DOCS_LANE_PATH_PREFIXES)


def _docs_lane_patterns(changed: list[str]) -> set[str]:
    patterns: set[str] = set()
    for path in changed:
        parts = path.split("/")
        patterns.add(path)
        patterns.add(parts[-1])
        for depth in range(2, len(parts)):
            patterns.add("/".join(parts[:depth]) + "/")
        if len(parts) > 1:
            patterns.add(parts[0])  # Path-join style: ROOT / "docs" / "x.md"
    return patterns


_TEST_STRING_REFERENCE_CACHE: dict[tuple[str, str], dict[str, set[str]]] = {}


def _test_string_references(source_paths: Path | list[Path]) -> dict[str, set[str]]:
    # The suite is split across test_runner.py and test_runner_parts/ but runs in
    # one namespace (SHI-636), so the files are read as one module body.
    paths = [source_paths] if isinstance(source_paths, Path) else list(source_paths)
    sources = [path.read_text(encoding="utf-8") for path in paths]
    digest = hashlib.sha256("\0".join(sources).encode("utf-8")).hexdigest()
    cache_key = ("|".join(str(path) for path in paths), digest)
    cached = _TEST_STRING_REFERENCE_CACHE.get(cache_key)
    if cached is not None:
        return cached
    tree = ast.Module(body=[node for source in sources for node in ast.parse(source).body], type_ignores=[])
    constants: dict[str, tuple[list[str], list[str]]] = {}
    functions: dict[str, ast.AST] = {}
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            strings = [c.value for c in ast.walk(node.value) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
            names = [c.id for c in ast.walk(node.value) if isinstance(c, ast.Name)]
            for target in targets:
                if isinstance(target, ast.Name):
                    constants[target.id] = (strings, names)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions[node.name] = node

    def constant_strings(name: str, seen: set[str]) -> list[str]:
        if name in seen or name not in constants:
            return []
        seen.add(name)
        strings, names = constants[name]
        out = list(strings)
        for inner in names:
            out.extend(constant_strings(inner, seen))
        return out

    def function_strings(name: str, seen: set[str]) -> list[str]:
        if name in seen or name not in functions:
            return []
        seen.add(name)
        out: list[str] = []
        for child in ast.walk(functions[name]):
            if isinstance(child, ast.Constant) and isinstance(child.value, str):
                out.append(child.value)
            elif isinstance(child, ast.Name):
                out.extend(constant_strings(child.id, set()))
                if child.id in functions:
                    out.extend(function_strings(child.id, seen))
        return out

    references = {name: set(function_strings(name, set())) for name in functions if name.startswith("test_")}
    _TEST_STRING_REFERENCE_CACHE[cache_key] = references
    return references


def _modules_mentioning(patterns: set[str], root: Path) -> set[str]:
    literal_patterns = {p for p in patterns if p not in {"docs", "tasks"}}
    names: set[str] = set()
    for module_root in DOCS_LANE_MODULE_ROOTS:
        base = root / module_root
        if not base.is_dir():
            continue
        for module in sorted(base.rglob("*.py")):
            if "__pycache__" in module.parts or ".backup." in module.name:
                continue
            try:
                text = module.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if any(p in text for p in literal_patterns):
                relative = module.relative_to(root).as_posix()
                names.update({relative, module.name, module.stem})
    return names


def docs_lane_test_names(changed: list[str], *, root: Path = ROOT, source_path: Path | None = None) -> list[str]:
    if not changed:
        raise ValueError("docs lane requires at least one changed path")
    rejected = [path for path in changed if not is_docs_lane_path(path)]
    if rejected:
        raise ValueError(f"docs lane only accepts documentation paths; not eligible: {rejected}")
    references = _test_string_references(source_path or runner_source_paths())
    patterns = _docs_lane_patterns(changed)
    selected = {name for name, strings in references.items() if any(s in patterns for s in strings)}
    module_names = _modules_mentioning(patterns, root)
    if module_names:
        selected.update(name for name, strings in references.items() if any(s in module_names for s in strings))
    selected.update(DOCS_LANE_ALWAYS)
    return sorted(selected)


def select_registered_tests(tests: list, *, host_only: bool, lane: str = "full", changed: list[str] | None = None) -> list:
    if host_only and lane != "full":
        raise ValueError("--host-only cannot be combined with --lane")
    if host_only:
        missing = [fn.__name__ for fn in HOST_INTEGRATION_TESTS if fn not in tests]
        if missing:
            raise ValueError(f"host integration tests missing from registry: {missing}")
        return list(HOST_INTEGRATION_TESTS)
    if lane == "full":
        return tests
    if lane == "docs":
        names = set(docs_lane_test_names(list(changed or [])))
        return [fn for fn in tests if fn.__name__ in names]
    raise ValueError(f"unknown lane: {lane}")


def parse_runner_args(argv=None):
    parser = argparse.ArgumentParser(description="Run the MyCodexEnv repository test suite.")
    parser.add_argument(
        "--host-only",
        action="store_true",
        help="run only required host integration gates and fail if either gate skips",
    )
    parser.add_argument(
        "--lane",
        choices=("full", "docs"),
        default="full",
        help="full: whole registered suite (default); docs: only tests that can observe the --changed documentation paths",
    )
    parser.add_argument(
        "--changed",
        nargs="*",
        default=[],
        metavar="PATH",
        help="repo-relative paths changed by the change set; required with --lane docs",
    )
    args = parser.parse_args(argv)
    if args.host_only and args.lane != "full":
        parser.error("--host-only cannot be combined with --lane")
    if args.lane == "docs" and not args.changed:
        parser.error("--lane docs requires --changed PATH [PATH ...]")
    return args


def count_top_dirs(path: Path) -> int:
    return len([item for item in path.iterdir() if item.is_dir()])


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_executable(path: Path, content: str) -> None:
    write(path, content)
    path.chmod(0o755)


def require_in_order(text: str, terms: list[str], message: str) -> None:
    cursor = -1
    for term in terms:
        position = text.find(term, cursor + 1)
        require(position != -1, f"{message}: missing or out of order term: {term}")
        cursor = position


def active_toml_lines(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


SUPERPOWERS_V6_SHA = "3dcbd5c4b48e02263fbf4a3c01e3fe4f81d584d9"


def seed_superpowers_plugin_checkout(codex_home: Path) -> Path:
    superpowers_dir = codex_home / "superpowers"
    (superpowers_dir / ".git").mkdir(parents=True, exist_ok=True)
    write(
        superpowers_dir / ".codex-plugin" / "plugin.json",
        json.dumps({"name": "superpowers", "version": "6.2.0", "skills": "./skills/"}),
    )
    write(
        superpowers_dir / ".agents" / "plugins" / "marketplace.json",
        json.dumps(
            {
                "name": "superpowers-dev",
                "plugins": [
                    {
                        "name": "superpowers",
                        "source": {"source": "url", "url": "./"},
                    }
                ],
            }
        ),
    )
    return superpowers_dir


def write_git_stub(bin_dir: Path, expected_sha: str = SUPERPOWERS_V6_SHA) -> None:
    real_git = require_tool_or_skip("git")
    write_executable(
        bin_dir / "git",
        f"""#!/usr/bin/env bash
if [[ "$1" == "-C" ]]; then
  shift
  repo="$1"
  shift
	case "$1" in
	  status)
		    if [[ "$*" == *"-- codex"* || "$*" == *"runtime-approvals/approved-source-digests.txt"* ]]; then
		      exec {real_git} -C "$repo" "$@"
		    fi
	    for arg in "$@"; do
        if [[ "$arg" == "--untracked-files=no" ]]; then
          exit 0
        fi
      done
      echo "?? .DS_Store"
      exit 0
	      ;;
	    ls-files)
	      exec {real_git} -C "$repo" "$@"
	      ;;
	    fetch|checkout)
      exit 0
      ;;
    rev-parse)
      echo "{expected_sha}"
      exit 0
      ;;
    describe)
      echo "v6.2.0"
      exit 0
      ;;
  esac
fi
exec {real_git} "$@"
""",
    )


def make_git_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    (path / ".git").mkdir(parents=True, exist_ok=True)
    return path


def make_real_git_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    code, out, err = run(["git", "init", "-b", "main"], cwd=path)
    require(code == 0, f"git init should work: {err or out}")
    run(["git", "config", "user.email", "test@example.com"], cwd=path)
    run(["git", "config", "user.name", "Test User"], cwd=path)
    return path


def make_bare_origin_from(source: Path, bare_path: Path) -> Path:
    code, out, err = run(["git", "clone", "--bare", str(source), str(bare_path)])
    require(code == 0, f"git clone --bare should work: {err or out}")
    return bare_path


def snapshot_tree(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    snapshot = {}
    for item in sorted(path.rglob("*")):
        if item.is_file():
            snapshot[item.relative_to(path).as_posix()] = hashlib.sha256(item.read_bytes()).hexdigest()
    return snapshot


def seed_runtime_sync_repo(path: Path) -> tuple[Path, str]:
    repo = make_real_git_repo(path)
    write(repo / "codex" / "AGENTS.md", "runtime contract v1\n")
    write(repo / "codex" / "remote-access.md", "remote access v1\n")
    write(repo / "codex" / "remote-hosts.md", "remote hosts v1\n")
    write(repo / "codex" / "hooks" / "task_state.py", "# fixture task state\n")
    write(repo / "codex" / "hooks" / "harness_observer.py", HARNESS_OBSERVER.read_text(encoding="utf-8"))
    write(repo / "codex" / "config.template.toml", "[features]\nhooks = true\n")
    write(repo / "codex" / "skills" / "fixture" / "SKILL.md", "---\nname: fixture\n---\n")
    code, out, err = run(["git", "add", "codex"], cwd=repo)
    require(code == 0, f"runtime sync fixture add should work: {err or out}")
    code, out, err = run(["git", "commit", "-m", "fixture v1"], cwd=repo)
    require(code == 0, f"runtime sync fixture commit should work: {err or out}")
    code, source_commit, err = run(["git", "rev-parse", "HEAD"], cwd=repo)
    require(code == 0, f"runtime sync fixture rev-parse should work: {err or source_commit}")
    return repo, source_commit


def phase0_source_digest(repo: Path) -> str:
    digest = hashlib.sha256()
    proc = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-z", "--", "codex/"],
        capture_output=True,
        check=False,
    )
    require(proc.returncode == 0, f"tracked source enumeration should work: {proc.stderr!r}")
    for relative in sorted(part for part in proc.stdout.split(b"\0") if part):
        path = repo / os.fsdecode(relative)
        if not path.exists() and not path.is_symlink():
            continue
        content = os.fsencode(os.readlink(path)) if path.is_symlink() else path.read_bytes()
        digest.update(relative + b"\0" + str(len(content)).encode("ascii") + b"\0" + content)
    return digest.hexdigest()


_PHASE0_ROOT_SNAPSHOT: tempfile.TemporaryDirectory | None = None


def phase0_git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed in {repo}: {proc.stderr or proc.stdout}")
    return proc.stdout.strip()


def phase0_commit_approval(repo: Path) -> Path:
    manifest = repo / "runtime-approvals" / "approved-source-digests.txt"
    relative = manifest.relative_to(repo).as_posix()
    status = phase0_git(repo, "status", "--porcelain", "--untracked-files=all", "--", relative)
    if status and not status.startswith("?? "):
        raise RuntimeError(f"approval manifest must start clean: {status}")

    digest = phase0_source_digest(repo)
    approval = f"sha256:{digest}  test fixture approval"
    lines = manifest.read_text(encoding="utf-8").splitlines() if manifest.is_file() else [
        "# Phase 0 source digests approved for test fixtures.",
        "# Changes are committed so production tracked-and-clean checks apply.",
    ]
    if approval in lines:
        return repo

    write(manifest, "\n".join([*lines, approval]) + "\n")
    phase0_git(repo, "add", "--", relative)
    phase0_git(
        repo,
        "-c",
        "user.email=phase0-test@localhost",
        "-c",
        "user.name=phase0-test",
        "commit",
        "--only",
        "-m",
        "approve phase0 test fixture",
        "--",
        relative,
    )
    return repo


def phase0_root_snapshot() -> Path:
    global _PHASE0_ROOT_SNAPSHOT
    if _PHASE0_ROOT_SNAPSHOT is not None:
        return Path(_PHASE0_ROOT_SNAPSHOT.name) / "repo"

    snapshot = tempfile.TemporaryDirectory(prefix="phase0-root-snapshot-")
    repo = Path(snapshot.name) / "repo"
    repo.mkdir()
    try:
        tracked = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "-z"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if tracked.returncode != 0:
            raise RuntimeError(f"git ls-files failed in {ROOT}: {tracked.stderr.decode(errors='replace')}")
        untracked_skills = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "-z", "--others", "--exclude-standard", "--", "codex/skills/"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
        )
        for raw_relative in (tracked.stdout + untracked_skills.stdout).split(b"\0"):
            if not raw_relative:
                continue
            relative = Path(raw_relative.decode("utf-8"))
            source = ROOT / relative
            if not source.exists() and not source.is_symlink():
                continue
            target = repo / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target, follow_symlinks=False)
        extra_sources = [
            *sorted((ROOT / "codex" / "agents").glob("*.toml")),
            CODEX_TASK,
            HARNESS_SCOPE,
            HARNESS_GUARD_TARGETS,
        ]
        for source in extra_sources:
            if source.is_file():
                target = repo / source.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)

        phase0_git(repo, "init", "-b", "main")
        phase0_git(repo, "add", "-A")
        phase0_git(
            repo,
            "-c",
            "user.email=phase0-test@localhost",
            "-c",
            "user.name=phase0-test",
            "commit",
            "-m",
            "snapshot tracked worktree",
        )
        origin = phase0_git(ROOT, "config", "--get", "remote.origin.url")
        phase0_git(repo, "remote", "add", "origin", origin)
        phase0_commit_approval(repo)
    except Exception:
        snapshot.cleanup()
        raise

    _PHASE0_ROOT_SNAPSHOT = snapshot
    return repo


def phase0_approved_source(repo: Path) -> Path:
    resolved = repo.resolve()
    return phase0_root_snapshot() if resolved == ROOT.resolve() else phase0_commit_approval(resolved)


def seed_phase0_source_repo(path: Path) -> tuple[Path, str]:
    repo, _ = seed_runtime_sync_repo(path)
    code, source_commit, err = run(["git", "rev-parse", "HEAD"], cwd=repo)
    require(code == 0, f"phase0 fixture rev-parse should work: {err or source_commit}")
    return repo, source_commit


def phase0_sync_env(home_root: Path, **updates: str) -> dict[str, str]:
    env = os.environ.copy()
    env.update(
        {
            "HOME": str(home_root / "home"),
            "PHASE0_SOURCE_ROLE": "caller_worktree",
        }
    )
    env.update(updates)
    return env


def seed_phase0_transaction_repo(path: Path) -> Path:
    repo, _ = seed_phase0_source_repo(path)
    write(repo / "codex" / "config.template.toml", "[features]\nhooks = true\n")
    write(repo / "codex" / "skills" / "fixture" / "SKILL.md", "---\nname: fixture\n---\n")
    write(repo / "codex" / "hooks" / "a.py", "new a\n")
    write(repo / "codex" / "hooks" / "b.py", "new b\n")
    write(repo / "codex" / "runtime" / "policy.json", '{"version": 2}\n')
    write(repo / "codex" / "zsh" / "helper.zsh", "# helper v2\n")
    code, out, err = run(["git", "add", "codex"], cwd=repo)
    require(code == 0, f"transaction fixture add should work: {err or out}")
    code, out, err = run(["git", "commit", "-m", "transaction fixture"], cwd=repo)
    require(code == 0, f"transaction fixture commit should work: {err or out}")
    origin = make_bare_origin_from(repo, path.parent / f"{path.name}-origin.git")
    code, out, err = run(["git", "remote", "add", "origin", str(origin)], cwd=repo)
    require(code == 0, f"transaction fixture origin should work: {err or out}")
    return repo


def run_phase0_full_sync(repo: Path, codex_home: Path, case_root: Path, **env_updates: str):
    env = phase0_sync_env(
        case_root,
        **env_updates,
    )
    return run_process(
        [
            str(SYNC),
            "--repo-root",
            str(repo),
            "--codex-home",
            str(codex_home),
            "--skip-superpowers-sync",
        ],
        env=env,
    )


def run_manage_agents(*args):
    return run([sys.executable, str(MANAGE_AGENTS), *args])


def _file_fingerprint(path):
    stat = path.stat()
    return {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
        "mode": stat.st_mode,
    }


def _fixture_tree_fingerprint(root):
    files = sorted(path for path in root.rglob("*") if path.is_file())
    return {
        str(path.relative_to(root)): _file_fingerprint(path)
        for path in files
    }


def _harness_guard_test_env(tmp_path):
    runtime_dir = tmp_path / ".codex" / "runtime"
    runtime_dir.mkdir(parents=True)
    (runtime_dir / "tool-policy.json").write_text(
        (ROOT / "codex" / "runtime" / "tool-policy.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["CODEX_HOME"] = str(tmp_path / ".codex")
    env.pop("CODEX_HARNESS_PHASE", None)
    return env


def _run_harness_guard(payload, env):
    code, out, err = run_with_input(
        [sys.executable, str(HARNESS_GUARD)],
        json.dumps(payload),
        env=env,
    )
    require(code == 0, f"guard run failed: {err or out}")
    return json.loads(out)


def _marker_transcript_path(codex_home, session_id, day="2026/08/04"):
    path = codex_home / "sessions" / Path(day) / f"rollout-fixture-{session_id}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _write_marker_transcript(
    path,
    *,
    session_id,
    root_session_id=None,
    cwd,
    thread_source="user",
    source=None,
    messages=None,
    prefix_events=None,
):
    meta = {
        "type": "session_meta",
        "payload": {
            "id": session_id,
            "session_id": root_session_id or session_id,
            "cwd": str(cwd),
            "thread_source": thread_source,
        },
    }
    if source is not None:
        meta["payload"]["source"] = source
    events = [meta]
    events.extend(prefix_events or [])
    for content, confirmed in messages or []:
        if isinstance(content, str):
            content = [{"type": "input_text", "text": content}]
        events.append(
            {
                "type": "response_item",
                "payload": {"type": "message", "role": "user", "content": content},
            }
        )
        if confirmed:
            events.append({"type": "event_msg", "payload": {"type": "user_message"}})
    path.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
    return path


def plan_governor_scope_fixture(repo_anchor: str) -> dict:
    return {
        "schema_version": 1,
        "scope_id": "single-org-mvp",
        "scope_version": 1,
        "session_binding": hashlib.sha256(b"plan-governor:session-123").hexdigest(),
        "repo_anchor": repo_anchor,
        "mode": "implementation",
        "product_stage": "mvp",
        "supported_scenarios": ["single organization", "single authorization realm"],
        "non_goals": ["cross-organization OAuth", "distributed authority"],
        "manual_controls": ["human finance approval"],
        "risk_policy": {
            "credible_catastrophe_requires": ["in-scope asset", "causal path", "concrete preconditions"]
        },
        "complexity_budget": {
            "new_services": 0,
            "new_trust_roots": 0,
            "new_identity_systems": 0,
            "new_state_machines": 1,
            "new_states": 4,
            "new_operational_roles": 1,
            "new_external_dependencies": 0,
            "repeated_finding_category_count": 1,
        },
        "allowed_claims": ["source_implemented", "rollout_observed"],
        "confirmation_source": "user_message",
        "confirmation_message_sha256": hashlib.sha256(b"confirmed bounded scope").hexdigest(),
        "created_at": "2026-07-26T20:00:00-04:00",
    }


def plan_governor_finding_fixture(**overrides) -> dict:
    finding = {
        "finding_id": "finding-1",
        "category": "data-integrity",
        "claim": "Duplicate entry may occur.",
        "in_scope": True,
        "evidence_level": "reproduced",
        "affected_asset": "local plan state",
        "required_preconditions": ["same request submitted twice"],
        "likelihood": "high",
        "impact": "high",
        "irreversibility": False,
        "manual_control_available": False,
        "manual_control_adequate": False,
        "complexity_delta": {
            "new_services": 0,
            "new_trust_roots": 0,
            "new_identity_systems": 0,
            "new_state_machines": 0,
            "new_states": 1,
            "new_operational_roles": 0,
            "new_external_dependencies": 0,
            "repeated_finding_category_count": 0,
        },
        "disposition": "MITIGATE_IN_V1",
        "rationale": "Reproduced in the bounded local path.",
        "owner": "planner",
        "future_trigger": "revisit if the state boundary changes",
        "status": "terminal",
    }
    finding.update(overrides)
    return finding


def load_plan_governor_module():
    spec = importlib.util.spec_from_file_location("plan_governor_test_module", PLAN_GOVERNOR)
    require(spec is not None and spec.loader is not None, "plan governor module must be importable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _tree_bytes(root: Path) -> dict[str, bytes]:
    """Every file below root, by relative path; Python caches are not synced and are left out."""
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file() and "__pycache__" not in p.relative_to(root).parts}


def run_capture_script(capture_args):
    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "capture_text.py"),
        "--json",
    ] + capture_args
    code, out, err = run(cmd)
    if code != 0:
        raise RuntimeError(f"capture script failed: {out or err}")
    try:
        payload = json.loads(out)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"capture output is not JSON: {out}") from exc
    return payload


def defined_test_names() -> list[str]:
    return [
        name
        for name, value in globals().items()
        if name.startswith("test_") and callable(value)
    ]


@dataclass(frozen=True)
class _FixtureSession:
    thread_id: str
    path: Path
    started_at: str | None
    size_bytes: int
    compaction_count: int


@dataclass(frozen=True)
class _SessionFixture:
    home: Path
    now: dt.datetime
    eligible_rows: tuple[_FixtureSession, ...]


def _write_session(
    path,
    *,
    thread_id,
    started_at,
    target_size,
    compaction_count=0,
    source_fields=None,
    omit_timestamp=False,
):
    payload = {"id": thread_id, "cwd": f"/work/{thread_id}"}
    event = {"type": "session_meta", "payload": payload}
    if not omit_timestamp:
        event["timestamp"] = started_at
        payload["timestamp"] = started_at
    payload.update(source_fields or {})
    events = [event]
    events.extend(
        {"timestamp": started_at, "type": "compacted", "payload": {}}
        for _ in range(compaction_count)
    )
    prefix = b"".join(
        (json.dumps(row, separators=(",", ":")) + "\n").encode("utf-8")
        for row in events
    )
    empty_pad = (
        json.dumps(
            {"type": "event_msg", "payload": {"message": ""}},
            separators=(",", ":"),
        )
        + "\n"
    ).encode("utf-8")
    pad_length = target_size - len(prefix) - len(empty_pad)
    require(pad_length >= 0, f"target size too small for {thread_id}")
    pad = (
        json.dumps(
            {"type": "event_msg", "payload": {"message": "x" * pad_length}},
            separators=(",", ":"),
        )
        + "\n"
    ).encode("utf-8")
    content = prefix + pad
    require(len(content) == target_size, f"exact fixture size drift for {thread_id}")
    path.write_bytes(content)
    return _FixtureSession(
        thread_id=thread_id,
        path=path,
        started_at=started_at,
        size_bytes=target_size,
        compaction_count=compaction_count,
    )


@contextmanager
def _session_fixture(count=60, eligible=56):
    require(count == 60 and eligible == 56, "fixture contract is exactly 60/56")
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / ".codex"
        sessions = home / "sessions" / "2026" / "05" / "01"
        sessions.mkdir(parents=True)
        now = dt.datetime(2026, 7, 10, tzinfo=dt.timezone.utc)
        old = "2026-05-01T00:00:00Z"
        recent = "2026-07-09T00:00:00Z"
        rows = []
        index_rows = []
        for index in range(count):
            thread_id = f"thread-{index:02d}"
            is_eligible = index < eligible
            is_subagent = index >= 58
            started_at = old if index < 56 or is_subagent else recent
            source_fields = {"thread_source": "subagent"} if is_subagent else {}
            compactions = 2 + (index % 3) if is_eligible else 0
            row = _write_session(
                sessions / f"rollout-{thread_id}.jsonl",
                thread_id=thread_id,
                started_at=started_at,
                target_size=20_000 - (index * 100),
                compaction_count=compactions,
                source_fields=source_fields,
            )
            index_rows.append({"id": thread_id, "thread_name": f"Task {index:02d}"})
            if is_eligible:
                rows.append(row)
        require(len(rows) == eligible, "fixture must expose exactly 56 eligible rows")
        (home / "session_index.jsonl").write_text(
            "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in index_rows),
            encoding="utf-8",
        )
        yield _SessionFixture(home=home, now=now, eligible_rows=tuple(rows))


def _run_report(home, *, limit, now, output_format="json"):
    script = ROOT / "codex" / "skills" / "codex-fluent" / "scripts" / "report_active_sessions.py"
    proc = subprocess.run(
        [
            sys.executable,
            str(script),
            "--codex-home",
            str(home),
            "--older-than-days",
            "30",
            "--limit",
            str(limit),
            "--format",
            output_format,
            "--now",
            now.isoformat(),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    require(proc.returncode == 0, f"scanner failed: {proc.stderr}")
    return json.loads(proc.stdout) if output_format == "json" else proc.stdout


def _expected_size_order(rows):
    return sorted(rows, key=lambda row: (-row.size_bytes, row.started_at or "", row.thread_id))


def _run_timestamp_cases(cases, *, now):
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / ".codex"
        sessions = home / "sessions" / "2026" / "06" / "10"
        sessions.mkdir(parents=True)
        index_rows = []
        for index, (thread_id, (started_at, _)) in enumerate(cases.items()):
            _write_session(
                sessions / f"rollout-{thread_id}.jsonl",
                thread_id=thread_id,
                started_at=started_at,
                target_size=4_000 + index * 100,
                omit_timestamp=started_at is None,
            )
            index_rows.append({"id": thread_id, "thread_name": thread_id})
        (home / "session_index.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in index_rows), encoding="utf-8"
        )
        report = _run_report(home, limit=20, now=now)
        returned_ids = {row["thread_id"] for row in report["candidates"]}
        report["_fixture_eligibility"] = {
            thread_id: thread_id in returned_ids
            for thread_id, (started_at, _) in cases.items()
            if started_at is not None and started_at != "not-a-time"
        }
        return report


def _eligibility_map(report):
    return report["_fixture_eligibility"]


def _run_equal_size_timestamp_tiebreak_cases():
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / ".codex"
        sessions = home / "sessions" / "2026" / "05" / "01"
        sessions.mkdir(parents=True)
        cases = [
            ("same-a", "2026-05-01T02:00:00+02:00"),
            ("same-b", "2026-05-01T00:00:00Z"),
            ("offset-later", "2026-05-01T01:30:00+01:00"),
            ("naive", "2026-05-01T00:00:00"),
        ]
        index_rows = []
        for thread_id, started_at in cases:
            _write_session(
                sessions / f"rollout-{thread_id}.jsonl",
                thread_id=thread_id,
                started_at=started_at,
                target_size=4_096,
            )
            index_rows.append({"id": thread_id, "thread_name": thread_id})
        (home / "session_index.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in index_rows),
            encoding="utf-8",
        )
        return _run_report(
            home,
            limit=20,
            now=dt.datetime(2026, 7, 10, tzinfo=dt.timezone.utc),
        )


def _run_source_cases(source_shapes):
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / ".codex"
        sessions = home / "sessions" / "2026" / "05" / "01"
        sessions.mkdir(parents=True)
        index_rows = []
        ids = ["thread-source", "nested-source", "unknown-source"]
        for index, (thread_id, source_fields) in enumerate(zip(ids, source_shapes, strict=True)):
            _write_session(
                sessions / f"rollout-{thread_id}.jsonl",
                thread_id=thread_id,
                started_at="2026-05-01T00:00:00Z",
                target_size=4_000 + index * 100,
                source_fields=source_fields,
            )
            index_rows.append({"id": thread_id, "thread_name": thread_id})
        (home / "session_index.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in index_rows), encoding="utf-8"
        )
        return _run_report(
            home,
            limit=20,
            now=dt.datetime(2026, 7, 10, tzinfo=dt.timezone.utc),
        )


@contextmanager
def _golden_home():
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / ".codex"
        sessions = home / "sessions" / "2026" / "05" / "01"
        sessions.mkdir(parents=True)
        now = dt.datetime(2026, 7, 10, tzinfo=dt.timezone.utc)
        large = _write_session(
            sessions / "rollout-golden-large.jsonl",
            thread_id="golden-large",
            started_at="2026-05-01T00:00:00Z",
            target_size=4_096,
            compaction_count=2,
        )
        small = _write_session(
            sessions / "rollout-golden-small.jsonl",
            thread_id="golden-small",
            started_at="2026-05-01T00:00:00Z",
            target_size=2_048,
            compaction_count=0,
        )
        (home / "session_index.jsonl").write_text(
            json.dumps({"id": "golden-large", "thread_name": "Golden large"}) + "\n"
            + json.dumps({"id": "golden-small", "thread_name": "Golden small"}) + "\n",
            encoding="utf-8",
        )
        yield _SessionFixture(home=home, now=now, eligible_rows=(large, small))
