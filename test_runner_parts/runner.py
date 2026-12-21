# Part of test_runner.py (SHI-636). test_runner.py loads this file into its own
# module namespace, so names here are shared with every other part. Do not
# import this file directly; run `python3 test_runner.py`.


def test_runner_preflight():
    require(BOOTSTRAP.exists(), f"missing bootstrap: {BOOTSTRAP}")
    require(SYNC.exists(), f"missing sync script: {SYNC}")
    require(SYNC_CLAUDE.exists(), f"missing sync script: {SYNC_CLAUDE}")
    require(VERIFY.exists(), f"missing verify script: {VERIFY}")
    require(MANAGE_AGENTS.exists(), f"missing manage_agents script: {MANAGE_AGENTS}")
    require(HARNESS_EVIDENCE.exists(), f"missing harness evidence helper: {HARNESS_EVIDENCE}")
    require(HARNESS_REPORT.exists(), f"missing harness report helper: {HARNESS_REPORT}")
    require(HARNESS_AGENT_TEAM.exists(), f"missing harness agent team helper: {HARNESS_AGENT_TEAM}")
    require(HARNESS_CHECKPOINT.exists(), f"missing harness checkpoint helper: {HARNESS_CHECKPOINT}")
    require(HARNESS_REQUIREMENTS.exists(), f"missing harness requirements helper: {HARNESS_REQUIREMENTS}")
    require(HARNESS_RECOVER.exists(), f"missing harness recover helper: {HARNESS_RECOVER}")
    require(HARNESS_ENV_PROBE.exists(), f"missing harness env probe helper: {HARNESS_ENV_PROBE}")
    require(HARNESS_STATUS.exists(), f"missing harness unified status helper: {HARNESS_STATUS}")
    require(CHECK_DHF_CONSUMER_COMPATIBILITY.exists(), f"missing DHF compatibility checker: {CHECK_DHF_CONSUMER_COMPATIBILITY}")
    require(HEADROOM_FILTER.exists(), f"missing headroom filter helper: {HEADROOM_FILTER}")
    require(AUDIT_SKILLS.exists(), f"missing skill governance audit helper: {AUDIT_SKILLS}")
    require(SYNC_LOCAL_MAIN_IF_SAFE.exists(), f"missing local main sync helper: {SYNC_LOCAL_MAIN_IF_SAFE}")
    require(HARNESS_REQUIREMENTS_TEMPLATE.exists(), f"missing harness requirements template: {HARNESS_REQUIREMENTS_TEMPLATE}")
    require(HARNESS_AGENT_BRIEF_TEMPLATE.exists(), f"missing harness agent brief template: {HARNESS_AGENT_BRIEF_TEMPLATE}")
    require(DHF_CONSUMER_COMPATIBILITY.exists(), f"missing DHF consumer compatibility matrix: {DHF_CONSUMER_COMPATIBILITY}")
    require(DHF_INCUBATION_PLAN.exists(), f"missing DHF incubation plan: {DHF_INCUBATION_PLAN}")
    require(DHF_PACKET_SCHEMA.exists(), f"missing DHF packet schema: {DHF_PACKET_SCHEMA}")
    require(SKILL_GOVERNANCE_DOC.exists(), f"missing skill governance doc: {SKILL_GOVERNANCE_DOC}")
    require(HARNESS_GUARD.exists(), f"missing harness guard hook: {HARNESS_GUARD}")
    require(HARNESS_OBSERVER.exists(), f"missing harness observer hook: {HARNESS_OBSERVER}")
    print("[PASS] test runner preflight")


def test_runner_harness_isolation():
    calls: list[str] = []

    def good_a():
        calls.append("a")

    def bad():
        calls.append("b")
        raise AssertionError("boom")

    def good_c():
        calls.append("c")

    output = io.StringIO()
    result = run_all([good_a, bad, good_c], fail_output=output)
    require(calls == ["a", "b", "c"], "every registered test must run despite a mid-list failure")
    require(result.ran_names == ["good_a", "bad", "good_c"], "run_all should record actually attempted tests")
    require(len(result.failures) == 1 and result.failures[0][0] == "bad", "failing test must be reported by name")
    require("[FAIL] bad: boom" in output.getvalue(), "run_all should print immediate per-test failure")

    print("[PASS] test runner harness isolation")


def test_runner_harness_catches_system_exit():
    calls: list[str] = []

    def exits():
        calls.append("exit")
        raise SystemExit(7)

    def after():
        calls.append("after")

    output = io.StringIO()
    result = run_all([exits, after], fail_output=output)
    require(calls == ["exit", "after"], "SystemExit from a test must not truncate the runner")
    require(result.ran == 2, "SystemExit case should still count all attempted tests")
    require(len(result.failures) == 1 and result.failures[0][0] == "exits", "SystemExit failure should be named")
    require("SystemExit: 7" in result.failures[0][1], "SystemExit traceback should be retained")

    print("[PASS] test runner catches SystemExit")


def test_runner_main_failure_contract():
    calls: list[str] = []

    def good():
        calls.append("good")

    def bad():
        calls.append("bad")
        raise AssertionError("boom")

    def after():
        calls.append("after")

    output = io.StringIO()
    error_output = io.StringIO()
    code = run_registered_tests([good, bad, after], output=output, error_output=error_output)
    stdout_text = output.getvalue()
    stderr_text = error_output.getvalue()

    require(code == 1, "failed registry run should return non-zero")
    require(calls == ["good", "bad", "after"], "failed registry run must continue through later tests")
    require("ran=3 passed=2 skipped=0 failed=1" in stdout_text, "failed registry run should print summary")
    require("[PASS] all tests" not in stdout_text, "failed registry run must not print pass sentinel")
    require("----- bad -----" in stderr_text, "failed registry run should print traceback header to stderr")
    require("AssertionError: boom" in stderr_text, "failed registry run should retain traceback text")

    print("[PASS] test runner main failure contract")


def test_runner_reports_skips_distinctly():
    output = io.StringIO()

    def good():
        return None

    def skipper():
        raise SkipTest("codex CLI unavailable")

    result = run_all([good, skipper], fail_output=output)
    text = output.getvalue()
    require(result.ran == 2, "runner should count invoked tests")
    require(result.failed == 0, "skipped tests should not count as failed")
    require(result.skipped == 1, "skipped tests should be counted separately")
    require("[SKIP] skipper: codex CLI unavailable" in text, "runner should print skip reason")

    registered_output = io.StringIO()
    code = run_registered_tests([good, skipper], output=registered_output, error_output=io.StringIO())
    require(code == 0, "skipped tests should not make the registered runner fail")
    require(
        "ran=2 passed=1 skipped=1 failed=0" in registered_output.getvalue(),
        "registered runner should print skipped count in summary",
    )

    print("[PASS] runner reports skips distinctly")


def test_runner_host_only_profile_contract():
    selected = select_registered_tests(TESTS, host_only=True)
    selected_names = [fn.__name__ for fn in selected]

    require(
        selected_names == [fn.__name__ for fn in HOST_INTEGRATION_TESTS],
        f"host-only profile should select only required host gates: {selected_names}",
    )
    require(
        select_registered_tests(TESTS, host_only=False) == TESTS,
        "default profile should preserve the complete registered suite",
    )

    print("[PASS] test runner host-only profile contract")


def test_runner_required_profile_rejects_skips():
    def unavailable_host_gate():
        raise SkipTest("host capability unavailable")

    output = io.StringIO()
    error_output = io.StringIO()
    code = run_registered_tests(
        [unavailable_host_gate],
        output=output,
        error_output=error_output,
        require_no_skips=True,
    )

    require(code == 1, "required profile should fail when a host gate skips")
    require(
        "required tests skipped: unavailable_host_gate" in error_output.getvalue(),
        "required profile should name skipped host gates",
    )

    print("[PASS] required test profile rejects skips")


def test_runner_cli_parses_host_only_profile():
    args = parse_runner_args(["--host-only"])
    require(args.host_only is True, "--host-only should enable the required host profile")
    require(parse_runner_args([]).host_only is False, "default CLI should preserve the complete suite")

    print("[PASS] test runner CLI parses host-only profile")


def test_runner_cli_parses_lane_profile():
    args = parse_runner_args(["--lane", "docs", "--changed", "docs/index.html", "tasks/todo.md"])
    require(args.lane == "docs" and args.changed == ["docs/index.html", "tasks/todo.md"], "--lane docs should carry changed paths")
    require(parse_runner_args([]).lane == "full", "default lane should be the complete suite")
    for argv in (["--lane", "docs"], ["--host-only", "--lane", "docs", "--changed", "docs/index.html"], ["--lane", "nope"]):
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                parse_runner_args(argv)
        except SystemExit:
            continue
        require(False, f"runner CLI should reject {argv}")

    print("[PASS] test runner CLI parses lane profile")


def test_runner_docs_lane_selection_contract():
    for path, expected in (
        ("docs/index.html", True),
        ("docs/agents/repository.md", True),
        ("tasks/todo.md", True),
        ("README.md", True),
        ("AGENTS.md", True),
        ("codex/AGENTS.md", False),
        ("scripts/check_surfaces.py", False),
        ("test_runner.py", False),
        (".github/workflows/ci.yml", False),
    ):
        require(is_docs_lane_path(path) is expected, f"docs lane eligibility wrong for {path}")

    registered = {fn.__name__ for fn in TESTS}
    for changed in (["docs/index.html"], ["docs/harness-state.md"], ["tasks/todo.md"]):
        names = docs_lane_test_names(changed)
        require(set(names) <= registered, f"docs lane selected unregistered tests for {changed}")
        require("test_runner_registry_complete" in names, "docs lane must keep the registry gate")
        require(len(names) < len(TESTS), f"docs lane should be a strict subset for {changed}")
    public = docs_lane_test_names(["docs/shipq-dhf-safe-controlled-recovery.html"])
    require("test_dhf_case_pages_evidence_contract" in public, "case page change must run the case page contract")
    require("test_check_surfaces_validates_public_nav" in public, "public page change must run the surface check")
    require("test_dhf_preprompt_states_owner_profile_and_phase" not in public, "public page change must not run the prompt hook tests")
    require("test_sync_renders_template_and_copies_skills" not in public, "public page change must not run runtime sync tests")
    state = docs_lane_test_names(["docs/harness-state.md"])
    require("test_harness_checkpoint_helper" in state, "harness-state change must run the checkpoint helper via its script")

    for bad in ([], ["scripts/check_surfaces.py"], ["docs/index.html", "codex/AGENTS.md"]):
        try:
            docs_lane_test_names(bad)
        except ValueError:
            continue
        require(False, f"docs lane must reject {bad}")

    selected = select_registered_tests(TESTS, host_only=False, lane="docs", changed=["docs/shipq-dhf-safe-controlled-recovery.html"])
    require([fn.__name__ for fn in selected] == [fn.__name__ for fn in TESTS if fn.__name__ in set(public)], "lane selection must preserve registry order")

    print("[PASS] test runner docs lane selection contract")


def test_host_gates_skip_only_when_required_capability_is_unavailable():
    def loader_run(cmd, *args, **kwargs):
        if cmd == [str(CODEX_CLI_RESOLVER)]:
            return 0, "/tmp/codex", ""
        if cmd and str(cmd[0]) == "/usr/bin/sandbox-exec":
            return 71, "", "sandbox-exec: sandbox_apply: Operation not permitted"
        raise AssertionError(f"loader gate crossed unavailable sandbox capability: {cmd}")

    with mock.patch.object(Path, "is_file", return_value=True), mock.patch(
        f"{__name__}.run", side_effect=loader_run
    ):
        try:
            test_codex_skill_loader_gate()
        except SkipTest as exc:
            require("nested sandbox unavailable" in str(exc), "loader gate should explain capability skip")
        else:
            require(False, "loader gate should skip when nested sandbox is unavailable")

    def sync_run(cmd, *args, **kwargs):
        if cmd == ["bash", "-lc", "command -v codex"]:
            return 0, "/tmp/codex", ""
        raise AssertionError(f"full-sync gate crossed unavailable DNS capability: {cmd}")

    with mock.patch(f"{__name__}.run", side_effect=sync_run), mock.patch(
        f"{__name__}.socket.getaddrinfo", side_effect=socket.gaierror("DNS unavailable")
    ):
        try:
            test_verify_after_full_sync()
        except SkipTest as exc:
            require("GitHub DNS unavailable" in str(exc), "full-sync gate should explain capability skip")
        else:
            require(False, "full-sync gate should skip when required DNS is unavailable")

    def broken_sandbox_run(cmd, *args, **kwargs):
        if cmd == [str(CODEX_CLI_RESOLVER)]:
            return 0, "/tmp/codex", ""
        if cmd and str(cmd[0]) == "/usr/bin/sandbox-exec":
            return 2, "", "sandbox-exec: invalid profile"
        raise AssertionError(f"loader gate crossed failed sandbox probe: {cmd}")

    with mock.patch.object(Path, "is_file", return_value=True), mock.patch(
        f"{__name__}.run", side_effect=broken_sandbox_run
    ), redirect_stdout(io.StringIO()):
        try:
            test_codex_skill_loader_gate()
        except SkipTest:
            require(False, "unexpected sandbox failures must not be downgraded to skips")
        except SystemExit as exc:
            require(exc.code == 1, "unexpected sandbox failure should fail the loader gate")
        else:
            require(False, "unexpected sandbox failure should fail the loader gate")

    def broken_sync_run(cmd, *args, **kwargs):
        if cmd == ["bash", "-lc", "command -v codex"]:
            return 0, "/tmp/codex", ""
        return 1, "", "sync failed"

    with mock.patch(f"{__name__}.run", side_effect=broken_sync_run), mock.patch(
        f"{__name__}.socket.getaddrinfo", return_value=[]
    ), redirect_stdout(io.StringIO()):
        try:
            test_verify_after_full_sync()
        except SkipTest:
            require(False, "sync failures after a successful DNS probe must not become skips")
        except SystemExit as exc:
            require(exc.code == 1, "full-sync failure should remain a failed host gate")
        else:
            require(False, "full-sync failure should remain a failed host gate")

    print("[PASS] host gates classify unavailable capabilities as skips")


def test_runner_registry_complete():
    registered = [fn.__name__ for fn in TESTS]
    defined = defined_test_names()
    missing = [name for name in defined if name not in registered]
    extra = [name for name in registered if name not in defined]
    duplicates = sorted({name for name in registered if registered.count(name) > 1})

    require(not missing, f"TESTS registry missing test functions: {missing}")
    require(not extra, f"TESTS registry contains unknown functions: {extra}")
    require(not duplicates, f"TESTS registry contains duplicate functions: {duplicates}")

    print("[PASS] test runner registry complete")


def test_runner_real_codex_home_guard():
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / ".codex"
        receipt = home / "harness" / "loaded-receipt.json"
        installed = home / "hooks" / "harness_observer.py"
        installed.parent.mkdir(parents=True)
        installed.write_text("# installed\n", encoding="utf-8")

        before = real_home_snapshot(home)
        require(before == {"sha256": None, "mtime_ns": None}, "missing receipt should snapshot as absent")
        require(real_home_writes(home, before) == [], "an untouched home must report no write")

        receipt.parent.mkdir(parents=True)
        receipt.write_text(json.dumps({"hook_path": str(HARNESS_OBSERVER.resolve()), "session_id": None}), encoding="utf-8")
        problems = real_home_writes(home, before)
        require(len(problems) == 1 and str(receipt) in problems[0], "a test write must name the receipt")
        require("CODEX_HOME" in problems[0], "the failure must say how to isolate the test")

        before = real_home_snapshot(home)
        require(real_home_writes(home, before) == [], "an unchanged receipt must report no write")

        receipt.write_text(json.dumps({"hook_path": str(installed.resolve()), "session_id": "s"}), encoding="utf-8")
        require(real_home_writes(home, before) == [], "a receipt from the installed hook is a real Codex session")

        receipt.write_text("{bad json", encoding="utf-8")
        require(len(real_home_writes(home, before)) == 1, "an unreadable rewritten receipt must count as a write")

    print("[PASS] test runner real Codex home guard")
