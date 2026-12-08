# Part of test_runner.py (SHI-636). test_runner.py loads this file into its own
# module namespace, so names here are shared with every other part. Do not
# import this file directly; run `python3 test_runner.py`.


def test_verify_supports_skip_check_argument():
    code, out, err = run([str(VERIFY), "--help"])
    require(code == 0, "verify help should render successfully")
    text = f"{out}\n{err}"
    require("--skip-check <name>" in text, "verify help should document skip-check")
    script_text = VERIFY.read_text(encoding="utf-8")
    require("SKIP:" in script_text, "verify script should emit SKIP status for skipped checks")
    require(
        'should_skip "skills_managed_present"' in script_text,
        "skills_managed_present must honor --skip-check like ordinary checks",
    )
    print("[PASS] verify skip-check support")


def test_shared_skill_check_ignores_python_cache():
    """A __pycache__ that only one side has does not make the shared Claude skill differ; a changed file does."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo, codex_home, claude_home = tmp_path / "repo", tmp_path / ".codex", tmp_path / ".claude"
        write(repo / "locks" / "superpowers.lock", "commit=test-commit\n")
        write(repo / "claude" / "shared-skills.txt", "demo\n")
        (codex_home / "skills").mkdir(parents=True)
        for side in (repo / "codex" / "skills" / "demo", claude_home / "skills" / "demo"):
            write(side / "SKILL.md", "---\nname: demo\n---\n")
            write(side / "scripts" / "x.py", "X = 1\n")
        write(claude_home / "skills" / "demo" / "scripts" / "__pycache__" / "x.cpython-39.pyc", "cache")
        tested = "claude_shared_skill_demo_matches_source"
        args = [str(VERIFY), "--repo-root", str(repo), "--codex-home", str(codex_home), "--claude-home", str(claude_home),
                *[arg for name in sorted(verify_check_names() | {"codex_skill_compatibility"}) for arg in ("--skip-check", name)]]
        code, out, err = run(args)
        require_only_skipped(out, {tested})
        require(f"PASS:{tested}" in out, f"a __pycache__ on one side must not fail the shared skill check: {err or out}")
        write(claude_home / "skills" / "demo" / "SKILL.md", "---\nname: changed\n---\n")
        code, out, err = run(args)
        require(code != 0 and f"FAIL:{tested}" in out, f"a changed skill file must fail the shared skill check: {err or out}")
    print("[PASS] shared Claude skill check ignores __pycache__")


def test_verify_skips_managed_skill_presence_behavior():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        codex_home = tmp_path / ".codex"
        claude_home = tmp_path / ".claude"
        (repo / "codex" / "skills" / "managed-skill").mkdir(parents=True)
        (codex_home / "skills").mkdir(parents=True)
        claude_home.mkdir()
        write(repo / "locks" / "superpowers.lock", "commit=test-commit\n")

        other_checks = verify_check_names() | {"codex_skill_compatibility"}
        other_checks.discard("skills_managed_present")
        skip_other_args = [arg for name in sorted(other_checks) for arg in ("--skip-check", name)]

        base_args = [
            str(VERIFY),
            "--repo-root",
            str(repo),
            "--codex-home",
            str(codex_home),
            "--claude-home",
            str(claude_home),
            *skip_other_args,
        ]
        ordinary_code, ordinary_out, _ = run(base_args)
        require(
            ordinary_code != 0 and "FAIL:skills_managed_present" in ordinary_out,
            "missing managed skills should fail when the named check is not skipped",
        )

        skipped_code, skipped_out, skipped_err = run([*base_args, "--skip-check", "skills_managed_present"])
        status_lines = [line for line in skipped_out.splitlines() if line.endswith("skills_managed_present")]
        require(
            status_lines == ["SKIP:skills_managed_present"],
            f"skipped managed-skill presence check should emit only SKIP, got: {status_lines}",
        )
        require_only_skipped(ordinary_out, {"skills_managed_present"})
        require(skipped_code == 0, f"named skip should not count as a verification failure: {skipped_err or skipped_out}")
        require("Verification passed." in skipped_out, "all-skipped fixture should reach the success contract")

        missing_repo = tmp_path / "missing-skill-dirs-repo"
        missing_codex_home = tmp_path / ".codex-without-skills"
        write(missing_repo / "locks" / "superpowers.lock", "commit=test-commit\n")
        missing_args = [
            str(VERIFY),
            "--repo-root",
            str(missing_repo),
            "--codex-home",
            str(missing_codex_home),
            "--claude-home",
            str(claude_home),
            *skip_other_args,
            "--skip-check",
            "skills_managed_present",
        ]
        missing_code, missing_out, missing_err = run(missing_args)
        require(
            missing_code == 0,
            f"named skip should tolerate absent repo/runtime skill directories: {missing_err or missing_out}",
        )
        require(
            [line for line in missing_out.splitlines() if line.endswith("skills_managed_present")]
            == ["SKIP:skills_managed_present"],
            "missing skill directories should still produce the exact named SKIP status",
        )

    print("[PASS] verify skips managed skill presence behavior")


def test_codex_version_policy_accepts_current_cli():
    verify_text = VERIFY.read_text(encoding="utf-8")
    install_text = (ROOT / "scripts" / "install_prereqs.sh").read_text(encoding="utf-8")

    for script_name, script_text in [
        ("verify_codex_env.sh", verify_text),
        ("install_prereqs.sh", install_text),
    ]:
        require("ACCEPTED_CODEX_VERSION_PREFIXES" in script_text, f"{script_name} should declare accepted Codex versions")
        require(
            '"0.104.0" "0.130.0" "0.131.0" "0.133.0" "0.135.0" "0.136.0" "0.137.0"' in script_text,
            f"{script_name} should accept current codex-cli 0.137.0",
        )
        require('"0.144."' in script_text, f"{script_name} should accept Codex 0.144.x")
        require('"0.147.0"' in script_text, f"{script_name} should accept the probe-verified Codex 0.147.0")
        require('"0.172.0"' in script_text, f"{script_name} should accept the host-verified Codex 0.172.0")
        require('"0.173.0"' in script_text, f"{script_name} should accept the host-verified Codex 0.173.0")
        require("codex_version_ok" in script_text, f"{script_name} should evaluate version prefixes explicitly")

    require("skills_managed_present" in verify_text, "verify should require managed repo skills to exist")
    require("codex_skill_compatibility" in verify_text, "verify should run complete skill compatibility checks")
    require("skills_count_match" not in verify_text, "verify should not fail only because runtime has extra skills")

    print("[PASS] codex version policy accepts current CLI")


def test_codex_upgrade_tests_the_new_version_and_goes_back_when_a_probe_fails():
    """scripts/codex_upgrade.sh with stand-ins for npm, codex and the probe script."""
    script = ROOT / "scripts" / "codex_upgrade.sh"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        home = tmp_path / ".codex"
        state = tmp_path / "version"
        log = tmp_path / "npm.log"
        write_executable(tmp_path / "npm", f"#!/usr/bin/env bash\necho \"$*\" >> {shlex.quote(str(log))}\necho \"${{3##*@}}\" > {shlex.quote(str(state))}\n")
        write_executable(tmp_path / "codex", f"#!/usr/bin/env bash\necho \"codex-cli $(cat {shlex.quote(str(state))})\"\n")
        write_executable(tmp_path / "probes.py", "import json, os, sys\n"
                         "target = sys.argv[sys.argv.index('--receipt') + 1]\n"
                         "assert '--owner-steps' in sys.argv and '--governed-repo' in sys.argv\n"
                         "json.dump({'host_version': open(os.environ['STATE']).read().strip(), 'verdict': os.environ['VERDICT']}, open(target, 'w'))\n"
                         "if os.environ['VERDICT'] == 'interrupt':\n"
                         "    import signal, time\n"
                         "    os.kill(os.getppid(), signal.SIGTERM)\n"
                         "    time.sleep(2)\n"
                         "sys.exit(0 if os.environ['VERDICT'] == 'pass' else 1)\n")
        env = os.environ.copy()
        env.update({"CODEX_HOME": str(home), "CODEX_UPGRADE_NPM": str(tmp_path / "npm"), "CODEX_UPGRADE_CODEX": str(tmp_path / "codex"),
                    "CODEX_UPGRADE_PROBES": str(tmp_path / "probes.py"), "STATE": str(state)})
        kept = home / "harness" / "host-probe-receipt.json"
        failed = home / "harness" / "host-probe-receipt.failed.json"

        def calls():
            return log.read_text(encoding="utf-8").splitlines() if log.exists() else []

        state.write_text("1.2.3\n", encoding="utf-8")
        for bad in ("latest", "1.2", "1.2.4; rm -rf x", ""):
            code, out, err = run([str(script), bad], env=dict(env, VERDICT="pass"))
            require(code == 2 and "Usage:" in err and not calls(), f"{bad!r} is not a version and must not reach npm: {code} {err}")

        code, out, err = run([str(script), "1.2.4"], env=dict(env, VERDICT="pass"))
        require(code == 0 and calls() == ["install -g @openai/codex@1.2.4"] and "The upgrade is complete." in out,
                f"a version whose probes pass must stay installed: {code} {out} {err}")
        require(json.loads(kept.read_text(encoding="utf-8"))["host_version"] == "1.2.4" and not failed.exists(),
                "passing results must be kept for verify_codex_env.sh")

        code, out, err = run([str(script), "1.2.5"], env=dict(env, VERDICT="fail"))
        require(code == 1 and calls()[1:] == ["install -g @openai/codex@1.2.5", "install -g @openai/codex@1.2.4"],
                f"a version whose probes fail must be replaced by the one before it: {code} {calls()} {err}")
        require("Going back to 1.2.4" in err and state.read_text(encoding="utf-8").strip() == "1.2.4", f"the message must name the version: {err}")
        require(json.loads(kept.read_text(encoding="utf-8")) == {"host_version": "1.2.4", "verdict": "pass"},
                "failed results of another version must not replace the kept results")
        require(json.loads(failed.read_text(encoding="utf-8"))["host_version"] == "1.2.5", "results that fail must be kept apart, for reading")

        # The script is ended while the probes run (a closed terminal, Ctrl-C): the version before must come back.
        before = len(calls())
        code, out, err = run([str(script), "1.2.6"], env=dict(env, VERDICT="interrupt"))
        require(code != 0 and calls()[before:] == ["install -g @openai/codex@1.2.6", "install -g @openai/codex@1.2.4"]
                and state.read_text(encoding="utf-8").strip() == "1.2.4",
                f"an upgrade that is interrupted must not leave the untested version installed: {code} {calls()[before:]} {err}")

        before = len(calls())
        code, out, err = run([str(script), "--probe"], env=dict(env, VERDICT="fail"))
        require(code == 1 and len(calls()) == before and "not every host probe passed" in err, f"--probe must not install anything: {code} {err}")
        require(json.loads(kept.read_text(encoding="utf-8")) == {"host_version": "1.2.4", "verdict": "fail"}
                and "no longer count" in err,
                f"a newer failure on the same version must withdraw the earlier passing results: {kept.read_text(encoding='utf-8')} {err}")
        code, out, err = run([str(script), "--probe"], env=dict(env, VERDICT="pass"))
        require(code == 0 and len(calls()) == before and not failed.exists() and "every host probe passed" in out, f"{code} {out} {err}")
    print("[PASS] codex upgrade tests the new version and goes back when a probe fails")


def test_codex_cli_resolver_skips_broken_candidates():
    require(CODEX_CLI_RESOLVER.exists(), f"missing Codex CLI resolver: {CODEX_CLI_RESOLVER}")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        broken_bin = tmp_path / "broken-bin"
        fallback_bin = tmp_path / "fallback-bin"
        broken_bin.mkdir()
        fallback_bin.mkdir()
        write_executable(
            broken_bin / "codex",
            "#!/usr/bin/env bash\necho 'missing embedded binary' >&2\nexit 127\n",
        )
        write_executable(
            fallback_bin / "codex",
            "#!/usr/bin/env bash\n[[ \"$1\" == \"--version\" ]] || exit 64\necho 'codex-cli 0.144.1'\n",
        )
        env = os.environ.copy()
        env["PATH"] = f"{broken_bin}:/usr/bin:/bin"
        env["CODEX_CLI_FALLBACKS"] = str(fallback_bin / "codex")
        proc = subprocess.run(
            [str(CODEX_CLI_RESOLVER)],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        require(proc.returncode == 0, f"resolver should find functional fallback: {proc.stderr or proc.stdout}")
        require(proc.stdout.strip() == str(fallback_bin / "codex"), "resolver should skip the broken PATH entry")

    print("[PASS] Codex CLI resolver skips broken candidates")


def test_skill_compatibility_checker_contract():
    require(CHECK_SKILL_COMPATIBILITY.exists(), f"missing skill compatibility checker: {CHECK_SKILL_COMPATIBILITY}")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        codex_home = tmp_path / ".codex"
        valid_skill = repo / "codex" / "skills" / "alias-skill"
        write(
            valid_skill / "SKILL.md",
            "---\nname: canonical-skill\ndescription: Compatibility smoke fixture.\n---\n\nSee [details](references/details.md).\n",
        )
        write(valid_skill / "references" / "details.md", "# Details\n")
        write(valid_skill / "scripts" / "ok.py", "print('ok')\n")
        write(
            repo / "codex" / "skills" / ".system" / "system-skill" / "SKILL.md",
            "---\nname: system-skill\ndescription: App-server managed system fixture.\n---\n",
        )
        write(
            codex_home / "skills" / "alias-skill" / "SKILL.md",
            (valid_skill / "SKILL.md").read_text(encoding="utf-8"),
        )
        write(
            codex_home / "skills" / "alias-skill" / "references" / "details.md",
            "# Details\n",
        )
        write(codex_home / "skills" / "alias-skill" / "scripts" / "ok.py", "print('ok')\n")

        code, out, err = run(
            [
                sys.executable,
                str(CHECK_SKILL_COMPATIBILITY),
                "--repo-root",
                str(repo),
                "--codex-home",
                str(codex_home),
                "--claude-home",
                str(tmp_path / ".claude"),
                "--json",
            ]
        )
        require(code == 0, f"valid aliased skill should pass with a warning: {err or out}")
        payload = json.loads(out)
        require(payload["summary"]["errors"] == 0, "valid fixture should have no compatibility errors")
        require(payload["summary"]["warnings"] == 1, "name/parent alias should be reported as one warning")
        require(payload["managed_runtime"]["missing"] == [], "managed runtime skill should be present")
        require(payload["managed_runtime"]["drifted"] == [], "managed runtime skill should match source")
        require(
            payload["managed_runtime"]["checked"] == 1,
            "ephemeral .system skills should be loader-gated instead of requiring persistent runtime files",
        )

        write(
            repo / "codex" / "skills" / "source-only-skill" / "SKILL.md",
            "---\nname: source-only-skill\ndescription: Source-only smoke fixture.\n---\n",
        )
        code, out, err = run(
            [
                sys.executable,
                str(CHECK_SKILL_COMPATIBILITY),
                "--repo-root",
                str(repo),
                "--codex-home",
                str(codex_home),
                "--source-only",
                "--json",
            ]
        )
        require(code == 0, f"source-only mode should not require runtime parity: {err or out}")
        payload = json.loads(out)
        require(payload["source_only"] is True, "source-only result should identify its verification mode")
        require(payload["managed_runtime"]["checked"] == 0, "source-only mode should not inspect managed runtime parity")
        require(payload["managed_runtime"]["missing"] == [], "source-only mode should not report runtime missing skills")

        write(
            valid_skill / "SKILL.md",
            "---\nname: canonical-skill\ndescription: Broken fixture.\n---\n\nSee [missing](references/missing.md).\n",
        )
        write(valid_skill / "scripts" / "broken.py", "if True print('broken')\n")
        code, out, err = run(
            [
                sys.executable,
                str(CHECK_SKILL_COMPATIBILITY),
                "--repo-root",
                str(repo),
                "--codex-home",
                str(codex_home),
                "--json",
            ]
        )
        require(code != 0, "missing references and invalid helper syntax should fail compatibility audit")
        payload = json.loads(out)
        error_codes = {item["code"] for item in payload["findings"] if item["severity"] == "error"}
        require("missing_relative_reference" in error_codes, "checker should report missing relative references")
        require("python_syntax_error" in error_codes, "checker should report Python helper syntax errors")

    print("[PASS] skill compatibility checker contract")


def test_skill_link_exceptions_cover_only_listed_links():
    """A listed broken link of a vendored skill is skipped; an unlisted one still fails; a bad list exits."""
    spec = importlib.util.spec_from_file_location("check_skill_compatibility_links", CHECK_SKILL_COMPATIBILITY)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module  # dataclasses look the module up by name
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        skills = repo / "codex" / "skills"
        skill_file = skills / "vendored" / "SKILL.md"
        write(skill_file, "---\nname: vendored\ndescription: fixture\n---\n"
                          "See [host](../../docs/host.md) and [other](../../docs/other.md).\n")
        exceptions = repo / module.LINK_EXCEPTIONS_PATH
        write(exceptions, json.dumps({"exceptions": [
            {"skill": "vendored/SKILL.md", "target": "../../docs/host.md", "reason": "fixture", "upstream": "fixture"}]}))
        listed = module.load_link_exceptions(repo)
        missing = {item.detail.split(": ", 1)[1]
                   for item in module.check_frontmatter_and_references(skill_file, skills, repo, listed)
                   if item.code == "missing_relative_reference" and item.severity == "error"}
        require(missing == {"../../docs/other.md"},
                f"only the listed link may be skipped; the unlisted one must still fail: {missing}")
        write(exceptions, json.dumps({"exceptions": [{"skill": "vendored/SKILL.md"}]}))
        try:
            module.load_link_exceptions(repo)
        except SystemExit as exc:
            require("cannot read" in str(exc), f"a malformed exception list must say so: {exc}")
        else:
            require(False, "a malformed exception list must stop the check")
        exceptions.unlink()
        require(module.load_link_exceptions(repo) == set(), "no exception file means no exceptions")
    print("[PASS] skill link exceptions cover only listed links")


def test_claude_skill_link_targets_need_read_rules():
    """Each symlinked Claude skill needs a Read rule for its resolved target; verify runs the check."""
    spec = importlib.util.spec_from_file_location("claude_skill_link_reads", CLAUDE_SKILL_LINK_READS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside_tmp:
        home = Path(os.path.realpath(tmp))
        outside = Path(os.path.realpath(outside_tmp))
        claude_home = home / ".claude"
        skills = claude_home / "skills"
        require(module.missing_rules(claude_home, home) == [], "no skills directory means nothing to check")
        (skills / "plain").mkdir(parents=True)
        (home / "a" / "covered").mkdir(parents=True)
        (home / "b" / "uncovered").mkdir(parents=True)
        (home / "app" / "Versions" / "1.2" / "skill").mkdir(parents=True)
        (home / "app" / "Versions" / "Current").symlink_to("1.2")
        (outside / "far").mkdir()
        (skills / "covered").symlink_to(home / "a" / "covered")
        (skills / "uncovered").symlink_to(home / "b" / "uncovered")
        (skills / "versioned").symlink_to(home / "app" / "Versions" / "Current" / "skill")
        (skills / "far").symlink_to(outside / "far")
        (skills / "broken").symlink_to(home / "missing")

        def missing():
            return {name: rule for name, _target, rule in module.missing_rules(claude_home, home)}

        require(set(missing()) == {"covered", "uncovered", "versioned", "far"},
                f"without settings.json every live link lacks a rule; a broken link is skipped: {missing()}")
        write(claude_home / "settings.json", "{not json")
        require(len(missing()) == 4, "unreadable settings mean no rules")
        allow = ["Read(~/.claude/skills/**)", "Read(~/a/covered/**)", "Read(~/app/Versions/Current/skill/**)"]
        write(claude_home / "settings.json", json.dumps({"permissions": {"allow": allow}}))
        found = missing()
        require(set(found) == {"uncovered", "versioned", "far"},
                f"Claude Code matches the resolved target, so a rule through a link does not cover it: {found}")
        require(found["uncovered"] == "Read(~/b/uncovered/**)", f"a target under home is suggested with ~/: {found}")
        require(found["far"] == f"Read(/{outside / 'far'}/**)", f"a target outside home is suggested with //: {found}")
        allow[2] = "Read(~/app/Versions/*/skill/**)"
        allow += ["Read(~/b/uncovered/**)", f"Read(/{outside / 'far'}/**)"]
        write(claude_home / "settings.json", json.dumps({"permissions": {"allow": allow}}))
        require(missing() == {}, f"a * segment matches the version directory: {missing()}")
        allow.pop()
        write(claude_home / "settings.json", json.dumps({"permissions": {"allow": allow}}))
        code, _out, err = run([sys.executable, "-B", str(CLAUDE_SKILL_LINK_READS),
                               "--claude-home", str(claude_home), "--home", str(home)])
        require(code == 1 and f"Read(/{outside / 'far'}/**)" in err and "claude/settings.managed.json" in err,
                f"the check must fail and name the rule to add: {code} {err}")
    script_text = VERIFY.read_text(encoding="utf-8")
    require("run_check claude_skill_link_targets_readable" in script_text,
            "verify_codex_env.sh must run the skill link read check")
    print("[PASS] claude skill link targets need read rules")


def test_codex_skill_loader_system_snapshot_rule():
    """The host owns skills/.system; its bundled set changes between host versions.

    Codex CLI 0.172.0 stopped shipping plugin-creator and the loader gate, which
    only runs on a machine with Codex, failed on the upgrade.
    """
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import check_codex_skill_loader as gate
    finally:
        sys.path.pop(0)
    base = Path("/h/skills/.system")
    snapshot = {base / name / "SKILL.md" for name in ("imagegen", "openai-docs", "plugin-creator")}
    listed = {base / name / "SKILL.md" for name in ("imagegen", "openai-docs", "review-agent")}
    dropped = gate.classify_system_skills(snapshot, listed, listed)
    require(dropped == {"missing": [], "not_shipped": [str(base / "plugin-creator" / "SKILL.md")], "disabled": []},
            f"a snapshot skill the host no longer ships is reported, not failed: {dropped}")
    disabled = gate.classify_system_skills(snapshot, listed, listed - {base / "imagegen" / "SKILL.md"})
    require(disabled["disabled"] == [str(base / "imagegen" / "SKILL.md")],
            f"a system skill the host lists but disables still fails the gate: {disabled}")
    none_loaded = gate.classify_system_skills(snapshot, set(), set())
    require(len(none_loaded["missing"]) == 3 and none_loaded["not_shipped"] == [],
            f"when the host lists no system skill at all, every snapshot skill is missing: {none_loaded}")
    require(gate.classify_system_skills(set(), listed, listed) == {"missing": [], "not_shipped": [], "disabled": []},
            "an empty snapshot asks for nothing")
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / ".codex"
        managed = gate.expected_paths(ROOT, home)
        require(managed and not any("/.system/" in str(path) for path in managed),
                "skills/.system is not among the skills this repository manages")
        require(gate.system_skill_paths(ROOT, home), "the repository still records a .system snapshot")
    print("[PASS] Codex skill loader treats skills/.system as host-owned")


def test_codex_skill_loader_gate():
    require(CHECK_CODEX_SKILL_LOADER.exists(), f"missing Codex skill loader gate: {CHECK_CODEX_SKILL_LOADER}")
    code, codex_bin, _ = run([str(CODEX_CLI_RESOLVER)])
    if code != 0:
        raise SkipTest("functional Codex CLI unavailable for app-server skill loader gate")
    sandbox_exec = Path("/usr/bin/sandbox-exec")
    if sandbox_exec.is_file():
        code, out, err = run(
            [str(sandbox_exec), "-p", "(version 1)(allow default)(deny network*)", "/usr/bin/true"]
        )
        detail = err or out
        if code != 0 and "Operation not permitted" in detail:
            raise SkipTest("nested sandbox unavailable; rerun with --host-only outside the sandbox")
        require(code == 0, f"sandbox-exec capability probe failed: {detail}")
    with tempfile.TemporaryDirectory() as tmp:
        codex_home = Path(tmp) / ".codex"
        code, out, err = run(
            [
                str(SYNC),
                "--repo-root",
                str(ROOT),
                "--codex-home",
                str(codex_home),
                "--skip-superpowers-sync",
            ]
        )
        require(code == 0, f"temp Codex sync should pass before loader gate: {err or out}")
        code, out, err = run(
            [
                sys.executable,
                str(CHECK_CODEX_SKILL_LOADER),
                "--repo-root",
                str(ROOT),
                "--codex-home",
                str(codex_home),
                "--codex-bin",
                codex_bin,
                "--json",
            ]
        )
        require(code == 0, f"Codex app-server should load every expected skill: {err or out}")
        payload = json.loads(out)
        require(payload["loader_errors"] == 0, "Codex loader should report no skill errors")
        require(payload["missing_expected_paths"] == [], "Codex loader should expose every expected skill path")
        require(payload["disabled_expected_paths"] == [], "Codex loader should enable every expected skill path")
        if payload["system_skills_not_shipped_by_host"]:
            print("[INFO] .system snapshot skills this host version does not ship: "
                  + ", ".join(Path(path).parent.name for path in payload["system_skills_not_shipped_by_host"]))

    print("[PASS] Codex app-server skill loader gate")


def test_dual_committee_review_loop_skill_contract():
    skill_root = ROOT / "codex" / "skills" / "dual-committee-review-loop"
    skill_path = skill_root / "SKILL.md"
    eval_path = skill_root / "evals" / "evals.json"
    protocol_path = skill_root / "references" / "claude-cli-protocol.md"

    require(skill_path.exists(), "dual committee review loop skill should exist")
    skill_text = skill_path.read_text(encoding="utf-8")
    protocol_text = protocol_path.read_text(encoding="utf-8")

    required_skill_terms = [
        "name: dual-committee-review-loop",
        "Use when",
        "Codex",
        "Claude CLI",
        "committee-review-loop",
        "Codex review phase",
        "Claude review phase",
        "Codex re-review phase",
        "max_rounds",
        "stop",
        "command",
        "exit_code",
        "key_output",
        "timestamp",
        "Do not send secrets",
        "Do not modify Claude global config",
    ]
    for term in required_skill_terms:
        require(term in skill_text, f"dual committee review loop skill missing term: {term}")
    require("双向复审" in skill_text, "dual skill description should include Chinese dual-review trigger")
    require(
        "/Users/kezheng" not in protocol_text,
        "dual skill Claude protocol should not hardcode a personal home directory",
    )

    require(eval_path.exists(), "dual committee review loop eval matrix should exist")
    data = json.loads(eval_path.read_text(encoding="utf-8"))
    require(data.get("skill_name") == "dual-committee-review-loop", "eval matrix should target dual skill")
    evals = data.get("evals")
    require(isinstance(evals, list) and evals, "dual skill eval matrix should contain evals")

    required_categories = {"positive_routing", "negative_routing", "forbidden_load", "progressive_loading", "end_to_end"}
    categories = {case.get("category") for case in evals}
    missing_categories = required_categories - categories
    require(not missing_categories, f"dual skill eval matrix missing categories: {sorted(missing_categories)}")

    for case in evals:
        for key in ["id", "category", "name", "prompt", "expected_load", "expected_output", "assertions"]:
            require(key in case, f"dual skill eval case missing {key}: {case}")
        require(isinstance(case["assertions"], list) and case["assertions"], f"dual skill eval case should have assertions: {case['id']}")

    end_to_end_cases = [case for case in evals if case.get("category") == "end_to_end"]
    require(
        any("Codex -> Claude CLI -> Codex" in case.get("expected_output", "") for case in end_to_end_cases),
        "dual skill eval matrix should cover real Codex -> Claude CLI -> Codex round trip",
    )
    positive_ids = {case.get("id") for case in evals if case.get("category") == "positive_routing"}
    require(
        "routing-positive-chinese-dual-review" in positive_ids,
        "dual skill eval matrix should cover Chinese dual-review routing",
    )
    require(
        any("committee_skill_access" in " ".join(case.get("assertions", [])) for case in end_to_end_cases),
        "dual skill eval matrix should assert Claude reports committee_skill_access",
    )
    loop_control_text = "\n".join(
        f"{case.get('prompt', '')}\n{case.get('expected_output', '')}\n{' '.join(case.get('assertions', []))}"
        for case in evals
    )
    require("max_rounds" in loop_control_text, "dual skill eval matrix should cover max_rounds termination")

    print("[PASS] dual committee review loop skill contract")


def test_verify_requires_superpowers_plugin_install_not_only_marketplace():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        codex_home = tmp_path / ".codex"
        claude_home = tmp_path / ".claude"
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()

        code, out, err = run(
            [
                str(SYNC),
                "--repo-root",
                str(ROOT),
                "--codex-home",
                str(codex_home),
                "--skip-superpowers-sync",
            ]
        )
        require(code == 0, f"codex sync should succeed before plugin verify test: {err or out}")
        code, out, err = run(
            [
                str(SYNC_CLAUDE),
                "--repo-root",
                str(ROOT),
                "--claude-home",
                str(claude_home),
            ]
        )
        require(code == 0, f"claude sync should succeed before plugin verify test: {err or out}")
        seed_superpowers_plugin_checkout(codex_home)
        write_git_stub(bin_dir)
        for scenario, installed_plugins in [
            ("not installed", "[]"),
            (
                "installed at stale 6.1.1 version",
                '[{"pluginId":"superpowers@superpowers-dev","installed":true,"enabled":true,"version":"6.1.1"}]',
            ),
        ]:
            write_executable(
                bin_dir / "codex",
                f"""#!/usr/bin/env bash
if [[ "$1" == "--version" ]]; then
  echo "codex 0.142.0"
  exit 0
fi
if [[ "$1 $2" == "login status" ]]; then
  exit 0
fi
if [[ "$1 $2 $3" == "plugin marketplace list" ]]; then
  echo '{{"marketplaces":[{{"name":"superpowers-dev","root":"{codex_home / 'superpowers'}"}}]}}'
  exit 0
fi
if [[ "$1 $2" == "plugin list" ]]; then
  echo '{{"installed":{installed_plugins},"available":[]}}'
  exit 0
fi
echo "unexpected codex args: $*" >&2
exit 2
""",
            )

            env = os.environ.copy()
            env["PATH"] = f"{bin_dir}:{env['PATH']}"
            proc = subprocess.run(
                [
                    str(VERIFY),
                    "--repo-root",
                    str(ROOT),
                    "--codex-home",
                    str(codex_home),
                    "--claude-home",
                    str(claude_home),
                    "--skip-check",
                    "app_google_chrome",
                ],
                capture_output=True,
                text=True,
                check=False,
                env=env,
            )
            text = f"{proc.stdout}\n{proc.stderr}"
            require(proc.returncode != 0, f"verify should fail when superpowers plugin is {scenario}")
            require("PASS:codex_superpowers_marketplace_registered" in text, "verify should separately report marketplace registration")
            require("FAIL:codex_superpowers_plugin_installed" in text, f"verify should reject a superpowers plugin that is {scenario}")

    print("[PASS] verify requires superpowers plugin install and target version")


def test_verify_detects_enforcement_script_drift():
    if run(["bash", "-lc", "command -v codex"])[0] != 0:
        raise SkipTest("verify drift test requires codex CLI until verify is skip-safe")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        codex_home = tmp_path / ".codex"
        claude_home = tmp_path / ".claude"

        code, out, err = run(
            [
                str(SYNC),
                "--repo-root",
                str(ROOT),
                "--codex-home",
                str(codex_home),
                "--skip-superpowers-sync",
            ]
        )
        require(code == 0, f"codex sync should succeed before drift test: {err or out}")

        code, out, err = run(
            [
                str(SYNC_CLAUDE),
                "--repo-root",
                str(ROOT),
                "--claude-home",
                str(claude_home),
            ]
        )
        require(code == 0, f"claude sync should succeed before drift test: {err or out}")

        code, out, err = run(
            [
                str(VERIFY),
                "--repo-root",
                str(ROOT),
                "--codex-home",
                str(codex_home),
                "--claude-home",
                str(claude_home),
                "--skip-check",
                "app_google_chrome",
                "--skip-check",
                "chrome_devtools_mcp_bin_exists",
                "--skip-check",
                "codex_superpowers_git",
                "--skip-check",
                "codex_superpowers_commit",
                "--skip-check",
                "codex_superpowers_plugin_manifest_version",
                "--skip-check",
                "codex_superpowers_marketplace_registered",
                "--skip-check",
                "codex_superpowers_plugin_installed",
                "--skip-check",
                "codex_version",
                "--skip-check",
                "codex_host_probe_receipt",
            ]
        )
        require(code == 0, f"freshly synced temp runtime should verify clean:\n{out}\n{err}")

        (codex_home / "hooks" / "harness_guard.py").write_text("# drifted\n", encoding="utf-8")
        code, out, err = run(
            [
                str(VERIFY),
                "--repo-root",
                str(ROOT),
                "--codex-home",
                str(codex_home),
                "--claude-home",
                str(claude_home),
                "--skip-check",
                "app_google_chrome",
                "--skip-check",
                "chrome_devtools_mcp_bin_exists",
                "--skip-check",
                "codex_superpowers_git",
                "--skip-check",
                "codex_superpowers_commit",
                "--skip-check",
                "codex_superpowers_plugin_manifest_version",
                "--skip-check",
                "codex_superpowers_marketplace_registered",
                "--skip-check",
                "codex_superpowers_plugin_installed",
                "--skip-check",
                "codex_version",
                "--skip-check",
                "codex_host_probe_receipt",
            ]
        )
        text = f"{out}\n{err}"
        require(code != 0, "verify must fail when a live enforcement script drifts")
        require(
            "FAIL:codex_hook_harness_guard_runtime_matches_source" in text,
            "verify must identify the hook content mismatch check",
        )

    print("[PASS] verify detects enforcement script drift")


def test_playwright_wrapper_keeps_daily_chrome_out_of_test_launches():
    wrapper = ROOT / "codex/skills/playwright/scripts/playwright_cli.sh"
    with tempfile.TemporaryDirectory(prefix="mce-browser-wrapper-") as directory:
        root = Path(directory)
        home = root / "home"
        home.mkdir()
        bin_dir = root / "bin"
        bin_dir.mkdir()
        fake_npx = bin_dir / "npx"
        fake_npx.write_text("#!/usr/bin/env python3\nimport json,sys\nprint(json.dumps(sys.argv[1:]))\n")
        fake_npx.chmod(0o755)
        base_env = {k: v for k, v in os.environ.items() if not k.startswith(("PLAYWRIGHT_", "PWTEST_CLI_"))}
        base_env.update(HOME=str(home), PATH=str(bin_dir) + os.pathsep + os.environ["PATH"])

        def invoke(arguments, extra=None):
            return subprocess.run(["bash", str(wrapper), *arguments], cwd=root,
                                  env={**base_env, **(extra or {})}, text=True, capture_output=True)

        result = invoke(["-s=owned-test", "open", "about:blank"])
        require(result.returncode == 0, result.stderr)
        args = json.loads(result.stdout)
        require("--browser" in args and args[args.index("--browser") + 1] == "chromium",
                "test launch must explicitly select managed Chromium")
        result = invoke(["-s=owned-test", "close"], {"PLAYWRIGHT_CLI_SESSION": "other"})
        require(result.returncode == 0 and "other" not in result.stdout,
                "explicit short session flag must win; close must not acquire a browser flag")
        require("--browser" not in result.stdout, "close is session-only")
        for arguments, env in [
            (["open", "about:blank", "--browser", "chrome"], {}),
            (["open", "about:blank", "--browser=chrome"], {}),
            (["open", "about:blank", "--browser=chrome-for-testing"], {}),
            (["open", "about:blank", "--browser=chromium", "--browser=chromium"], {}),
            (["open", "about:blank", "--browser="], {}),
            (["open", "about:blank"], {"PLAYWRIGHT_MCP_BROWSER": "chrome"}),
            (["open", "about:blank", "--profile", str(home / "Library/Application Support/Google/Chrome/Default")], {}),
            (["open", "about:blank"], {"PLAYWRIGHT_MCP_USER_DATA_DIR": str(home / "Library/Application Support/Google/Chrome")}),
            (["open", "about:blank", "--extension"], {}),
            (["open", "about:blank", "--cdp", "http://localhost:9222"], {}),
            (["open", "about:blank"], {"PLAYWRIGHT_MCP_EXECUTABLE_PATH": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}),
        ]:
            result = invoke(arguments, env)
            require(result.returncode != 0 and not result.stdout,
                    "unsafe launch must be rejected before npx")
        config = root / "unsafe.json"
        config.write_text(json.dumps({"browser": {"launchOptions": {"executablePath": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}}}))
        for arguments, env in [
            (["open", "about:blank", "--config", str(config)], {}),
            (["open", "about:blank"], {"PLAYWRIGHT_MCP_CONFIG": str(config)}),
        ]:
            result = invoke(arguments, env)
            require(result.returncode != 0 and not result.stdout, "config executable override must be refused")
        for config_path in [root / ".playwright/cli.config.json", home / ".playwright/cli.config.json"]:
            config_path.parent.mkdir(exist_ok=True)
            config_path.write_text(json.dumps({"browser": {"launchOptions": {"channel": "chrome"}}}))
            result = invoke(["open", "about:blank"])
            require(result.returncode != 0 and not result.stdout, "implicit config must not select daily Chrome")
            config_path.unlink()
        result = invoke(["open", "about:blank"], {"PLAYWRIGHT_MCP_BROWSER": "chrome-for-testing"})
        require(result.returncode == 0 and "chromium" in result.stdout, "environment channel must map to a valid CLI browser")
        config.write_text(json.dumps({"browser": {"launchOptions": {"channel": "chrome-for-testing"}}}))
        result = invoke(["open", "about:blank", "--config", str(config)])
        require(result.returncode == 0 and "chromium" in result.stdout, "JSON channel must map to a valid CLI browser")
        config.write_text(json.dumps({"browser": {"contextOptions": {"viewport": {"width": 800, "height": 600}}}}))
        result = invoke(["open", "about:blank", "--config", str(config)])
        require(result.returncode == 0 and "chromium" in result.stdout, "non-launch configuration must be preserved")
    print("[PASS] Playwright wrapper isolates managed browser launches and named-session close")


def test_root_snapshot_includes_untracked_skill_sources():
    with tempfile.TemporaryDirectory() as tmp:
        source = make_real_git_repo(Path(tmp) / "source")
        phase0_git(source, "remote", "add", "origin", "https://example.invalid/fixture.git")
        skill = Path("codex/skills/new-fixture/SKILL.md")
        asset = Path("codex/skills/new-fixture/references/example.txt")
        write(source / skill, "---\nname: new-fixture\ndescription: Snapshot fixture.\n---\n")
        write(source / asset, "untracked supporting file\n")
        write(source / ".gitignore", "private.txt\n")
        phase0_git(source, "add", ".gitignore")
        write(source / skill.parent / "private.txt", "ignored fixture\n")
        write(source / "unrelated.txt", "outside skill scope\n")
        with mock.patch.dict(globals(), {
            "ROOT": source, "_PHASE0_ROOT_SNAPSHOT": None,
            "CODEX_TASK": source / "codex/bin/codex-task",
            "HARNESS_SCOPE": source / "codex/runtime/harness-scope.json",
            "HARNESS_GUARD_TARGETS": source / "codex/runtime/harness-guard-targets.json",
        }), mock.patch(__name__ + ".phase0_commit_approval"):
            try:
                snapshot = phase0_root_snapshot()
                for relative in (skill, asset):
                    require((snapshot / relative).is_file(), f"snapshot missing untracked skill source: {relative}")
                    require((snapshot / relative).read_bytes() == (source / relative).read_bytes(),
                            f"snapshot must preserve skill source bytes: {relative}")
                require(not (snapshot / skill.parent / "private.txt").exists(), "ignored skill files stay excluded")
                require(not (snapshot / "unrelated.txt").exists(), "unrelated untracked files stay excluded")
                require(not phase0_git(source, "ls-files", "--", str(skill)), "snapshot must not stage source files")
            finally:
                if _PHASE0_ROOT_SNAPSHOT is not None:
                    _PHASE0_ROOT_SNAPSHOT.cleanup()
    print("[PASS] root snapshot includes untracked skill sources only")


def test_codex_fluent_active_session_boundaries():
    script = ROOT / "codex" / "skills" / "codex-fluent" / "scripts" / "report_active_sessions.py"
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / ".codex"
        (home / "sessions").mkdir(parents=True)
        for value, expected in ((19, 2), (20, 0), (50, 0), (51, 2)):
            proc = subprocess.run([sys.executable, str(script), "--codex-home", str(home),
                                   "--limit", str(value), "--format", "json"],
                                  capture_output=True, text=True, check=False)
            require(proc.returncode == expected, f"unexpected limit result for {value}")
        valid_zero_age = subprocess.run([sys.executable, str(script), "--codex-home", str(home),
                                         "--older-than-days", "0", "--format", "json"],
                                        capture_output=True, text=True, check=False)
        require(valid_zero_age.returncode == 0, "older-than-days must accept zero")
        invalid_age = subprocess.run([sys.executable, str(script), "--codex-home", str(home),
                                      "--older-than-days", "-1"],
                                     capture_output=True, text=True, check=False)
        require(invalid_age.returncode == 2, "older-than-days must reject negative values")
        require("older-than-days must be at least 0" in invalid_age.stderr,
                "negative-age error must be explicit")
        missing_home = subprocess.run([
            sys.executable, str(script), "--codex-home", str(Path(tmp) / "missing"),
            "--format", "json",
        ], capture_output=True, text=True, check=False)
        require(missing_home.returncode == 2,
                "missing codex home must not look like a successful empty report")
        require("codex home must be an existing directory" in missing_home.stderr,
                "missing codex home error must be explicit")
    print("[PASS] codex-fluent active session boundaries")


def test_codex_fluent_selection_contract():
    with _session_fixture(count=60, eligible=56) as fixture:
        all_rows = _run_report(fixture.home, limit=50, now=fixture.now)
        expected = _expected_size_order(fixture.eligible_rows)
        require(all_rows["candidate_count"] == 56, "eligible count must be complete")
        for limit in (20, 30, 50):
            report = _run_report(fixture.home, limit=limit, now=fixture.now)
            require(report["returned_count"] == limit, f"limit={limit} count drift")
            require(
                [(row["thread_id"], row["primary_rank"])
                 for row in report["candidates"]]
                == [(row.thread_id, rank)
                    for rank, row in enumerate(expected[:limit], 1)],
                f"limit={limit} must return exact top-N IDs and ranks",
            )
        outside = expected[50]
        require(outside.compaction_count >= 2,
                "fixture must include a high-compaction eligible item outside top 50")
        require(outside.thread_id not in {
            row["thread_id"] for row in all_rows["returned_handoff_queue"]
        }, "queue must never audit outside the returned top-N window")
        require(all_rows["queue_scope"] == "returned-window-only",
                "bounded queue disclosure missing")
    print("[PASS] codex-fluent selection contract")


def test_codex_fluent_timestamp_and_source_contract():
    cutoff = dt.datetime(2026, 6, 10, 12, 0, tzinfo=dt.timezone.utc)
    cases = {
        "cutoff-exact": ("2026-06-10T12:00:00Z", True),
        "cutoff-minus-one": ("2026-06-10T11:59:59Z", True),
        "cutoff-plus-one": ("2026-06-10T12:00:01Z", False),
        "offset-equivalent": ("2026-06-10T08:00:00-04:00", True),
        "invalid": ("not-a-time", False),
        "missing": (None, False),
    }
    report = _run_timestamp_cases(cases, now=cutoff + dt.timedelta(days=30))
    require(report["invalid_or_missing_timestamp_count"] == 2,
            "invalid and missing timestamps must be skipped and counted")
    require(_eligibility_map(report) == {
        key: expected for key, (_, expected) in cases.items() if key not in {"invalid", "missing"}
    }, "eligibility must use inclusive UTC cutoff")

    tie_report = _run_equal_size_timestamp_tiebreak_cases()
    tie_rows = tie_report["candidates"]
    require(tie_report["invalid_or_missing_timestamp_count"] == 1,
            "timezone-naive timestamps must be skipped and counted")
    require([row["thread_id"] for row in tie_rows] == [
        "same-a", "same-b", "offset-later",
    ], "equal-size rows must sort by UTC instant, then thread_id for same instants")
    require([row["started_at"] for row in tie_rows] == [
        "2026-05-01T00:00:00.000000Z",
        "2026-05-01T00:00:00.000000Z",
        "2026-05-01T00:30:00.000000Z",
    ], "output must use canonical UTC Z timestamps before applying the tie-break")

    source_report = _run_source_cases([
        {"thread_source": "subagent"},
        {"source": {"subagent": {"parent_thread_id": "p"}}},
        {"source": "unrecognized-shape"},
    ])
    require(source_report["excluded_subagent_count"] == 2,
            "both observed persisted subagent shapes must be excluded")
    unknown = next(row for row in source_report["candidates"]
                   if row["thread_id"] == "unknown-source")
    require(unknown["source_kind"] == "unknown",
            "unknown shape stays eligible and is disclosed, never guessed")
    require(unknown["repo_root"] is None
            and unknown["repo_root_provenance"] == "unknown",
            "ordinary persisted schema must return nullable repo identity")
    print("[PASS] codex-fluent timestamp and source contract")
