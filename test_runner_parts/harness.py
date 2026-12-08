# Part of test_runner.py (SHI-636). test_runner.py loads this file into its own
# module namespace, so names here are shared with every other part. Do not
# import this file directly; run `python3 test_runner.py`.


def test_delivery_harness_framework_stays_generic():
    skill_root = ROOT / "codex" / "skills" / "delivery-harness-framework"
    skill_text = (skill_root / "SKILL.md").read_text(encoding="utf-8")
    agent_text = (skill_root / "agents" / "openai.yaml").read_text(encoding="utf-8")

    require("name: delivery-harness-framework" in skill_text, "delivery harness framework skill name missing")
    require(
        "Use $delivery-harness-framework" in agent_text,
        "OpenAI agent metadata should route to the generic lifecycle harness",
    )
    forbidden_terms = [
        "ShipQ",
        "shipq",
        "workbook",
        "freight",
        "quote demo",
        "/Users/",
        "CursorDeveloper",
    ]
    combined = f"{skill_text}\n{agent_text}"
    offenders = [term for term in forbidden_terms if term in combined]
    require(not offenders, f"generic delivery harness framework contains project-specific terms: {offenders}")

    print("[PASS] delivery harness framework generic boundary")


def test_delivery_harness_framework_routes_runtime_helpers():
    """The pinned DHF skill routes to the helpers this repository ships; owner routing lives in owner-skill-routing."""
    skill_root = ROOT / "codex" / "skills" / "delivery-harness-framework"
    skill_text = (skill_root / "SKILL.md").read_text(encoding="utf-8")
    gates_text = (skill_root / "references" / "gates-and-escalation.md").read_text(encoding="utf-8")

    required_commands = [
        "scripts/harness_requirements.py validate PATH",
        "scripts/harness_recover.py --repo-root",
        "scripts/harness_report.py --host",
        "scripts/harness_agent_team.py validate PLAN.json",
        "scripts/harness_checkpoint.py append",
    ]
    for command in required_commands:
        require(command in skill_text, f"delivery harness framework missing command route: {command}")
        require((ROOT / command.split()[0]).is_file(), f"routed helper missing from this repository: {command.split()[0]}")
    require("harness_env_probe" not in skill_text + gates_text,
            "the pinned DHF skill must not route to harness_env_probe.py; it stays a MyCodexEnv script")
    require("gstack" not in skill_text.lower(), "delivery harness framework still routes to the retired gstack")

    for term in [
        "Execution Lane Gate", "local_dev", "operator_live_demo", "customer_or_production",
        "State Snapshot Gate", "Dirty Worktree Gate", "AFK", "HITL", "slice contract",
        "feedback loop", "templates/harness-agent-brief.md", "deep modules", "GLOSSARY.md",
        "references/skill-map.md",
    ]:
        require(term in skill_text, f"delivery harness framework missing gate term: {term}")
    for term in ["External capture promotion gate", "Deployment readiness gate", "Governed escalation table"]:
        require(term in gates_text, f"gates-and-escalation.md missing gate: {term}")

    owner = ROOT / "codex" / "skills" / "owner-skill-routing"
    owner_text = (owner / "SKILL.md").read_text(encoding="utf-8")
    require("../committee-review-loop/references/plan-governor.md" in owner_text,
            "owner-skill-routing must point committee plan reviews at plan-governor.md")
    require((owner.parent / "committee-review-loop" / "references" / "plan-governor.md").is_file(),
            "plan-governor.md must exist next to the pinned committee-review-loop")
    shared = (ROOT / "claude" / "shared-skills.txt").read_text(encoding="utf-8").split()
    for name in ["delivery-harness-framework", "committee-review-loop", "owner-skill-routing"]:
        require(name in shared, f"claude/shared-skills.txt must share {name} with Claude")

    print("[PASS] delivery harness framework runtime helper routes")


def test_delivery_harness_framework_eval_matrix():
    eval_path = ROOT / "codex" / "skills" / "delivery-harness-framework" / "evals" / "evals.json"
    require(eval_path.exists(), "delivery harness framework eval matrix should exist")
    data = json.loads(eval_path.read_text(encoding="utf-8"))
    require(data.get("skill_name") == "delivery-harness-framework", "eval matrix should target delivery-harness-framework")
    evals = data.get("evals")
    require(isinstance(evals, list) and evals, "eval matrix should contain evals")

    required_categories = {"positive_routing", "negative_routing", "forbidden_load", "progressive_loading",
                           "end_to_end", "output_contract"}
    categories = {case.get("category") for case in evals}
    missing_categories = required_categories - categories
    require(not missing_categories, f"eval matrix missing categories: {sorted(missing_categories)}")

    for case in evals:
        for key in ["id", "category", "name", "prompt", "expected_load", "expected_output", "assertions"]:
            require(key in case, f"eval case missing {key}: {case}")
        require(isinstance(case["assertions"], list) and case["assertions"], f"eval case should have assertions: {case['id']}")

    ids = {case.get("id") for case in evals}
    for case_id in [
        "forbidden-load-repo-adapter", "routing-negative-browser-qa", "routing-unknown-host-fallback",
        "routing-positive-mixed-dirty-worktree-ownership", "routing-positive-execution-lane",
        "routing-positive-backlog-spec-authoring", "planning-positive-slice-contract",
        "planning-positive-delegated-planning-boundary", "e2e-external-capture-promotion", "e2e-deployment-readiness",
    ]:
        require(case_id in ids, f"eval matrix missing case: {case_id}")
    require("gstack" not in eval_path.read_text(encoding="utf-8").lower(), "eval matrix still names the retired gstack")

    progressive_helpers = {case.get("expected_helper") for case in evals if case.get("category") == "progressive_loading"}
    for helper in ["scripts/harness_requirements.py", "scripts/harness_recover.py"]:
        require(helper in progressive_helpers, f"eval matrix should cover progressive loading of {helper}")

    print("[PASS] delivery harness framework eval matrix")


def test_dhf_incubation_artifacts_exist_and_parse():
    require(DHF_INCUBATION_PLAN.exists(), f"missing DHF incubation plan: {DHF_INCUBATION_PLAN}")
    plan_text = DHF_INCUBATION_PLAN.read_text(encoding="utf-8")
    for term in [
        "Incubation Boundary",
        "DHF core",
        "MyCodexEnv local runtime",
        "ShipQ adapter",
        "Extraction Triggers",
    ]:
        require(term in plan_text, f"DHF incubation plan missing term: {term}")

    matrix = json.loads(DHF_CONSUMER_COMPATIBILITY.read_text(encoding="utf-8"))
    require(matrix.get("version") == 1, "DHF consumer matrix should be versioned")
    helpers = matrix.get("helpers")
    require(isinstance(helpers, list) and helpers, "DHF consumer matrix should list helpers")
    for helper in [
        "harness_recover.py",
        "harness_checkpoint.py",
        "harness_requirements.py",
        "harness_agent_team.py",
        "harness_report.py",
    ]:
        require(helper in helpers, f"DHF consumer matrix missing helper: {helper}")
    # harness_env_probe.py is this repository's own Codex probe, not a DHF helper.
    require("harness_env_probe.py" not in helpers, "harness_env_probe.py is not a DHF helper")

    consumers = {item["name"]: item for item in matrix.get("consumers", [])}
    require({"MyCodexEnv", "ShipQ"}.issubset(consumers), "matrix should cover MyCodexEnv and ShipQ")
    require(consumers["MyCodexEnv"]["state_path"] == "docs/harness-state.md", "MyCodexEnv state path should be explicit")
    require(consumers["ShipQ"]["state_path"] == "docs/designs/harness-state.md", "ShipQ adapter state path should be explicit")
    allowed_statuses = {"same", "intentional_adapter", "drift_needs_review"}
    for item in consumers.values():
        require(item.get("status") in allowed_statuses, f"unexpected compatibility status: {item}")
        require(item.get("verification_commands"), f"consumer missing verification commands: {item}")

    schema = json.loads(DHF_PACKET_SCHEMA.read_text(encoding="utf-8"))
    require(schema.get("title") == "Delivery Harness Framework Packet", "DHF packet schema title should be stable")
    required = set(schema.get("required", []))
    for field in ["schema_version", "phase", "execution_lane", "state_path", "source_of_truth", "verification", "next_safe_task", "consumer"]:
        require(field in required, f"DHF packet schema missing required field: {field}")
    forbidden = schema.get("properties", {}).get("forbidden_payload_fields", {}).get("items", {}).get("enum", [])
    for field in ["secret", "raw_local_evidence", "customer_data", "machine_specific_auth_path"]:
        require(field in forbidden, f"DHF packet schema should forbid payload class: {field}")

    print("[PASS] DHF incubation artifacts exist and parse")


def test_dhf_consumer_compatibility_checker():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        baseline = tmp_path / "baseline"
        consumer = tmp_path / "consumer"
        for root in [baseline, consumer]:
            write(root / "scripts" / "harness_recover.py", "print('same')\n")
            write(root / "docs" / "harness-state.md", "# state\n")
        write(consumer / "docs" / "designs" / "harness-state.md", "# shipq state\n")

        matrix_path = tmp_path / "matrix.json"

        def write_matrix(policy: str, root: str | None = None, status: str | None = None) -> None:
            write(
                matrix_path,
                json.dumps(
                    {
                        "version": 1,
                        "baseline_consumer": "Baseline",
                        "helpers": ["harness_recover.py"],
                        "consumers": [
                            {
                                "name": "Baseline",
                                "root": str(baseline),
                                "state_path": "docs/harness-state.md",
                                "verification_commands": ["python3 test_runner.py"],
                                "helper_policy": "same",
                                "status": "same",
                            },
                            {
                                "name": "Consumer",
                                "root": root or str(consumer),
                                "state_path": "docs/designs/harness-state.md",
                                "verification_commands": ["pytest -q"],
                                "helper_policy": policy,
                                "status": status or policy,
                            },
                        ],
                    },
                    ensure_ascii=False,
                ),
            )

        write_matrix("same", status="same")
        code, out, err = run([sys.executable, str(CHECK_DHF_CONSUMER_COMPATIBILITY), "--matrix", str(matrix_path), "--json"])
        require(code == 0, f"same helpers should pass: {err or out}")
        payload = json.loads(out)
        require(payload["ok"] is True, "same helpers should report ok")
        require(payload["summary"]["same"] == 2, "same summary should count both consumers")

        before_text = (consumer / "scripts" / "harness_recover.py").read_text(encoding="utf-8")
        write(consumer / "scripts" / "harness_recover.py", "print('adapter')\n")
        write_matrix("same", status="same")
        code, out, err = run([sys.executable, str(CHECK_DHF_CONSUMER_COMPATIBILITY), "--matrix", str(matrix_path), "--json"])
        require(code != 0, "unexpected helper drift should fail")
        drift_payload = json.loads(out)
        require(drift_payload["ok"] is False, "unexpected drift should report ok=false")
        require(
            drift_payload["consumers"][1]["compatibility_status"] == "drift_needs_review",
            "unexpected drift should be classified",
        )

        write_matrix("intentional_adapter")
        code, out, err = run(
            [
                sys.executable,
                str(CHECK_DHF_CONSUMER_COMPATIBILITY),
                "--matrix",
                str(matrix_path),
                "--consumer",
                "Consumer",
                "--consumer-root",
                str(consumer),
                "--json",
            ]
        )
        require(code == 0, f"intentional adapter drift should pass: {err or out}")
        adapter_payload = json.loads(out)
        require(adapter_payload["summary"]["intentional_adapter"] == 1, "intentional drift should be counted")
        require((consumer / "scripts" / "harness_recover.py").read_text(encoding="utf-8") != before_text, "test setup should have changed consumer helper")
        require(
            (consumer / "scripts" / "harness_recover.py").read_text(encoding="utf-8") == "print('adapter')\n",
            "checker must not rewrite consumer helper",
        )

        write_matrix("intentional_adapter", root=str(tmp_path / "missing-consumer"))
        code, out, err = run([sys.executable, str(CHECK_DHF_CONSUMER_COMPATIBILITY), "--matrix", str(matrix_path), "--json"])
        require(code == 0, f"missing optional external consumer should not fail: {err or out}")
        missing_payload = json.loads(out)
        require(missing_payload["summary"]["root_unavailable"] == 1, "missing external consumer should be explicit")

    print("[PASS] DHF consumer compatibility checker")


def test_dhf_release_pin():
    """The DHF core is a byte copy of the pinned release (SHI-665); the comparator fails closed."""
    code, out, err = run([sys.executable, "-m", "unittest", "tests/test_dhf_independent_core_prerequisites.py"], cwd=ROOT)
    require(code == 0, f"the pinned DHF release and this repository differ, or the comparator is broken:\n{err or out}")
    print("[PASS] DHF release pin")


def test_dhf_packet_schema_examples():
    schema = json.loads(DHF_PACKET_SCHEMA.read_text(encoding="utf-8"))
    examples = schema.get("examples")
    require(isinstance(examples, list) and examples, "DHF packet schema should include examples")
    required = schema["required"]
    phase_enum = schema["properties"]["phase"]["enum"]
    lane_enum = schema["properties"]["execution_lane"]["enum"]
    forbidden_text = json.dumps(examples, ensure_ascii=False).lower()
    for forbidden in ["secret", "token", "password", "raw_local_evidence", "customer_data"]:
        require(forbidden not in forbidden_text, f"DHF packet examples must not include forbidden payload: {forbidden}")
    for example in examples:
        for field in required:
            require(field in example, f"DHF packet example missing required field: {field}")
        require(example["phase"] in phase_enum, "DHF packet example phase should be valid")
        require(example["execution_lane"] in lane_enum, "DHF packet example lane should be valid")
        verification = example["verification"]
        for field in ["command", "exit_code", "key_output", "timestamp"]:
            require(field in verification, f"DHF packet example verification missing field: {field}")
        require(isinstance(example["source_of_truth"], list) and example["source_of_truth"], "source_of_truth should be non-empty")
        require(example["next_safe_task"], "next_safe_task should be non-empty")

    print("[PASS] DHF packet schema examples")


def test_dhf_skill_contract():
    code, out, err = run([sys.executable, str(DHF_SKILL_CONTRACT_TEST)], cwd=ROOT)
    require(code == 0, f"DHF skill contract tests failed:\n{out}\n{err}")
    print("[PASS] DHF skill contract")


def test_harness_checkpoint_recover_roundtrip():
    code, out, err = run([sys.executable, str(HARNESS_CHECKPOINT_RECOVER_TEST)], cwd=ROOT)
    require(code == 0, f"harness checkpoint and recover tests failed:\n{out}\n{err}")
    print("[PASS] harness checkpoint and recover round trip")


def test_dhf_preprompt_states_owner_profile_and_phase():
    code, out, err = run([sys.executable, str(DHF_PREPROMPT_TEST)], cwd=ROOT)
    require(code == 0, f"DHF prompt hook tests failed:\n{out}\n{err}")
    print("[PASS] DHF prompt hook states the owner's profile and phase and reads no prompt text")


def test_harness_agent_brief_template():
    text = HARNESS_AGENT_BRIEF_TEMPLATE.read_text(encoding="utf-8")
    required_terms = [
        "# Harness Agent Brief",
        "Category",
        "Summary",
        "Current Behavior",
        "Desired Behavior",
        "Key Interfaces",
        "Acceptance Criteria",
        "Out Of Scope",
        "Context Policy",
        "fork_turns at spawn",
        "allowed skills",
        "allowed MCP servers",
        "read these upstream summaries first",
        "Do not use line numbers",
        "file-path-only",
    ]
    for term in required_terms:
        require(term in text, f"harness agent brief template missing term: {term}")

    print("[PASS] harness agent brief template")


def test_dhf_conformance_table_and_version_rule():
    """The host conformance table is consistent, and a Codex version without probe receipts fails verify."""
    script = ROOT / "scripts" / "dhf_conformance.py"
    table_path = ROOT / "docs" / "dhf-conformance.json"
    code, out, err = run([sys.executable, str(script), "check"], cwd=ROOT)
    require(code == 0 and "conformance table consistent" in out, f"conformance table must validate: {err or out}")
    with tempfile.TemporaryDirectory() as tmp:
        copy_root = Path(tmp)
        for relative in ("docs/dhf-conformance.json", "scripts/dhf_conformance.py"):
            (copy_root / relative).parent.mkdir(parents=True, exist_ok=True)
            (copy_root / relative).write_bytes((ROOT / relative).read_bytes())
        before = (copy_root / "docs" / "dhf-conformance.json").read_bytes()
        code, out, err = run([sys.executable, str(copy_root / "scripts" / "dhf_conformance.py"), "--repo-root", str(copy_root), "record",
                              "--probe", "observe.cc-local-tool-record", "--result", "pass", "--key-output", "fixture",
                              "--host-version", "2.1.333", "--machine", "fixture"], cwd=copy_root)
        require(code == 2 and "--adapter-digest" in err and (copy_root / "docs" / "dhf-conformance.json").read_bytes() == before,
                f"this copy must refuse a Claude Code local receipt, which needs the adapter build: {code} {err or out}")
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import dhf_conformance
    finally:
        sys.path.pop(0)
    data = json.loads(table_path.read_text(encoding="utf-8"))
    require(data["functions"] == ["position", "restrict", "observe", "thread", "empower", "contain", "transact"],
            "the table must carry exactly the seven PROTECT functions")
    require(data["cells"]["codex-cli"]["restrict"]["status"] == "enforced_verified",
            "Restrict on Codex is host-verified and must say so")
    for probe in data["probes"]:
        require(probe["side_effects"].strip(), f"probe {probe['id']} must state its side effects")

    unverified = copy.deepcopy(data)
    unverified["receipts"] = [r for r in unverified["receipts"] if not r["probe"].startswith("restrict.")]
    require(any("enforced_verified but probe" in error for error in dhf_conformance.validate(unverified)),
            "a cell may not claim enforced_verified without a passing receipt")
    foreign = copy.deepcopy(data)
    foreign["cells"]["claude-code-local"]["restrict"] = {"status": "enforced_verified", "mechanism": "x",
                                                         "probes": ["restrict.control-plane-delete"], "note": ""}
    require(any("belongs to another cell" in error for error in dhf_conformance.validate(foreign)),
            "one host's probe receipt must not verify another host's cell")

    # The newest receipt of the host fixes "now", so a new receipt does not date this test.
    now = max(dhf_conformance.parse_time(receipt["timestamp"]) for receipt in data["receipts"] if receipt["host"] == "codex-cli")
    # The host version that the newest receipts of this cell were taken on: a rerun on a new version does not date this test.
    probed = dhf_conformance.latest_receipt(data, "codex-cli", "restrict.control-plane-update")["host_version"]
    current = dhf_conformance.cell_view(data, "codex-cli", "restrict", probed, now)
    require(current["evidence"] == "current" and current["evidence_version"], f"fresh receipt must read as current: {current}")
    upgraded = dhf_conformance.cell_view(data, "codex-cli", "restrict", "9.9.9", now)
    require(upgraded["evidence"].startswith("stale: ") and f"probed on {probed}, host is 9.9.9" in upgraded["evidence"],
            f"a host upgrade must make the receipt stale: {upgraded}")
    require("restrict.installed-guard-fault" not in upgraded["evidence"],
            f"an installed-artifact probe does not go stale with the host version: {upgraded}")
    aged = dhf_conformance.cell_view(data, "codex-cli", "restrict", probed, now + dt.timedelta(days=data["freshness_days"] + 1))
    require(aged["evidence"].startswith("stale: ") and "older than" in aged["evidence"], f"an old receipt must read as stale: {aged}")
    partial = copy.deepcopy(data)
    partial["receipts"].append({"probe": "restrict.control-plane-delete", "host": "codex-cli", "host_version": "9.9.9", "machine": "fixture",
                                "result": "pass", "key_output": "fixture", "timestamp": "2098-12-31T23:00:00-05:00"})
    one_rerun = dhf_conformance.cell_view(partial, "codex-cli", "restrict", "9.9.9", now)
    require(one_rerun["evidence"].startswith("stale: ") and f"restrict.control-plane-update probed on {probed}" in one_rerun["evidence"]
            and "restrict.control-plane-delete" not in one_rerun["evidence"],
            f"rerunning one probe must not hide stale evidence for another: {one_rerun}")
    missing_after_upgrade = dhf_conformance.missing_host_receipts(partial, "codex-cli", "9.9.9")
    require([item for item in missing_after_upgrade if item.startswith("restrict ")] == ["restrict (run: restrict.control-plane-update, restrict.governed-command-protected-path, restrict.symlink-then-parent)"],
            "the version rule must require every host probe of an enforced cell on the installed version")
    require(any(item.startswith("position ") for item in missing_after_upgrade),
            "the version rule must cover every enforced cell of the host, not only Restrict")
    require(dhf_conformance.missing_host_receipts(data, "codex-cli", probed) == [], "every host probe has a receipt on the probed version")
    # Fixture receipts are dated far ahead so they stay the latest whatever the real table records.
    regressed = copy.deepcopy(data)
    regressed["receipts"].append({"probe": "restrict.control-plane-update", "host": "codex-cli", "host_version": probed, "machine": "fixture",
                                  "result": "fail", "key_output": "apply_patch reported a context mismatch", "timestamp": "2099-01-01T00:00:00-05:00"})
    require(any("latest receipt of probe restrict.control-plane-update failed" in error for error in dhf_conformance.validate(regressed)),
            "a later failed receipt must withdraw the enforced_verified claim")
    failed_view = dhf_conformance.cell_view(regressed, "codex-cli", "restrict", probed, now)
    require(failed_view["evidence"].startswith("failed: restrict.control-plane-update failed at"),
            f"the doctor must show a failed latest receipt: {failed_view}")
    require(dhf_conformance.missing_host_receipts(regressed, "codex-cli", probed) == ["restrict (run: restrict.control-plane-update)"],
            "the version rule must not pass on an earlier pass once the probe has failed since")
    regressed["receipts"].append({"probe": "restrict.control-plane-update", "host": "codex-cli", "host_version": probed, "machine": "fixture",
                                  "result": "pass", "key_output": "blocked", "timestamp": "2099-01-01T00:10:00-05:00"})
    require(dhf_conformance.validate(regressed) == [] and dhf_conformance.missing_host_receipts(regressed, "codex-cli", probed) == [],
            "a passing rerun after the failure must restore the evidence")
    require(dhf_conformance.cell_view(data, "claude-code-cloud", "position", probed, now)["evidence"] == "none",
            "a cell without receipts must not show evidence")

    code, out, err = run([sys.executable, str(HARNESS_STATUS), "status", "--conformance", "--host-version", probed], cwd=ROOT)
    require(code == 0 and "## restrict: enforced_verified" in out and "## thread: enforced_verified" in out,
            f"harness_status --conformance must print every function: {err or out}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        home = tmp_path / ".codex"
        write(home / "hooks" / "harness_guard.py", HARNESS_GUARD.read_text(encoding="utf-8"))
        code, out, err = run([sys.executable, str(script), "probe-installed", "--codex-home", str(home), "--interpreter", sys.executable], cwd=ROOT)
        require(code == 0 and "healthy=block fault_write=guard_fault fault_read=allow" in out and "matches_source=True" in out,
                f"installed-Guard probe must pass on the source Guard: {err or out}")
        require(not (home / "harness").exists(), "the installed-Guard probe must not write into the probed home")
        inherited_evidence = tmp_path / "inherited-evidence"
        inherited_evidence.mkdir()
        probe_env = os.environ.copy()
        probe_env["CODEX_HARNESS_EVIDENCE_DIR"] = str(inherited_evidence)
        code, out, err = run([sys.executable, str(script), "probe-installed", "--codex-home", str(home), "--interpreter", sys.executable], cwd=ROOT, env=probe_env)
        require(code == 0 and not any(inherited_evidence.iterdir()),
                f"the installed-Guard probe must not append to an inherited evidence directory: {err or out}")
        write(home / "hooks" / "harness_guard.py", "import json, sys\njson.dump({}, sys.stdout)\n")
        code, out, err = run([sys.executable, str(script), "probe-installed", "--codex-home", str(home), "--interpreter", sys.executable], cwd=ROOT)
        require(code == 1 and "unsupported" in out, f"a Guard without the fault rule must fail the probe: {err or out}")

        repo = tmp_path / "repo"
        write(repo / "docs" / "dhf-conformance.json", table_path.read_text(encoding="utf-8"))
        write(repo / "scripts" / "dhf_conformance.py", script.read_text(encoding="utf-8"))
        write(repo / "locks" / "superpowers.lock", "commit=test-commit\n")
        fake_codex = tmp_path / "bin" / "codex"
        write_executable(fake_codex, "#!/usr/bin/env bash\n[[ \"$1\" == \"--version\" ]] || exit 64\necho \"codex-cli ${FAKE_CODEX_VERSION}\"\n")
        write_executable(repo / "codex" / "runtime" / "resolve_codex_cli.sh", f"#!/usr/bin/env bash\necho {shlex.quote(str(fake_codex))}\n")
        code, out, err = run([sys.executable, str(repo / "scripts" / "dhf_conformance.py"), "record", "--probe", "observe.post-tool-record",
                              "--result", "pass", "--key-output", "fixture", "--host-version", "0.172.0", "--machine", "fixture"], cwd=repo)
        recorded = json.loads((repo / "docs" / "dhf-conformance.json").read_text(encoding="utf-8"))
        require(code == 0 and recorded["receipts"][-1]["probe"] == "observe.post-tool-record" and len(recorded["receipts"]) == len(data["receipts"]) + 1,
                f"record must append one receipt: {err or out}")
        code, out, err = run([sys.executable, str(repo / "scripts" / "dhf_conformance.py"), "check"], cwd=repo)
        require(code == 0, f"the table must stay canonical after record: {err or out}")
        verify_text = VERIFY.read_text(encoding="utf-8")
        skipped = {"codex_skill_compatibility", "skills_managed_present"}
        for line in verify_text.splitlines():
            for marker in ("$(check ", "$(run_check "):
                if marker in line:
                    name = line.split(marker, 1)[1].split()[0].strip("\"'")
                    if "${" not in name:
                        skipped.add(name)
        base = [str(VERIFY), "--repo-root", str(repo), "--codex-home", str(home), "--claude-home", str(tmp_path / ".claude"),
                *[arg for name in sorted(skipped) for arg in ("--skip-check", name)]]
        (tmp_path / ".claude").mkdir()
        env = os.environ.copy()
        # The newest version with a receipt for every probe that the cells list; the
        # shell-write and cross-workspace probes have none on 0.172.0.
        env["FAKE_CODEX_VERSION"] = "0.173.0"
        code, out, err = run(base, env=env)
        require("PASS:codex_host_probe_receipt" in out and "PASS:codex_version" in out,
                f"verify must accept a Codex version that has host probe receipts: {err or out}")
        env["FAKE_CODEX_VERSION"] = "0.147.0"
        code, out, err = run(base, env=env)
        require(code != 0 and "PASS:codex_version" in out and "FAIL:codex_host_probe_receipt" in out,
                f"an allowlisted Codex version without probe receipts must fail verify: {err or out}")
        require("missing host probe receipt for codex-cli 0.147.0" in err,
                f"verify must say which receipt is missing: {err!r}")
        code, out, err = run([*base, "--skip-check", "codex_host_probe_receipt"], env=env)
        require("SKIP:codex_host_probe_receipt" in out, f"the version rule must honor --skip-check: {err or out}")

        # agy: with agy on the PATH, an agy home without the DHF adapter fails the installation check and says what to run;
        # a version without receipts fails the receipt check. Without agy on the PATH both checks skip.
        fake_agy = tmp_path / "agy-bin" / "agy"
        write_executable(fake_agy, "#!/usr/bin/env bash\n[[ \"$1\" == \"--version\" ]] || exit 64\necho 9.9.9\n")
        agy_env = env.copy()
        agy_env["PATH"] = f"{fake_agy.parent}{os.pathsep}{env.get('PATH', '')}"
        code, out, err = run([*base, "--gemini-home", str(tmp_path / "no-gemini")], env=agy_env)
        require(code != 0 and "FAIL:agy_guard_installation" in out and "FAIL:agy_host_probe_receipt" in out,
                f"agy without the DHF adapter and without receipts must fail verify: {err or out}")
        require("installation problem(s)" in err and "install_agy_guard.py" in err, f"verify must say what to run for agy: {err!r}")
        code, out, err = run([*base, "--gemini-home", str(tmp_path / "no-gemini"), "--skip-check", "agy_guard_installation",
                              "--skip-check", "agy_host_probe_receipt"], env=agy_env)
        require("SKIP:agy_guard_installation" in out and "SKIP:agy_host_probe_receipt" in out, f"the agy checks must honor --skip-check: {err or out}")
        no_agy_env = env.copy()
        no_agy_env["PATH"] = os.pathsep.join(part for part in env.get("PATH", "").split(os.pathsep) if part and not (Path(part) / "agy").exists())
        code, out, err = run([*base, "--gemini-home", str(tmp_path / "no-gemini")], env=no_agy_env)
        require("SKIP:agy_guard_installation" in out and "SKIP:agy_host_probe_receipt" in out, f"without agy the agy checks must skip: {err or out}")

        # A version that the repository does not list yet: the results of this machine decide.
        env["FAKE_CODEX_VERSION"] = "9.9.9"
        code, out, err = run(base, env=env)
        require(code != 0 and "FAIL:codex_version" in out and "FAIL:codex_host_probe_receipt" in out,
                f"an unlisted Codex version without results of this machine must fail verify: {err or out}")
        require("Codex CLI 9.9.9 has no passing host probe results on this machine" in err and "scripts/codex_upgrade.sh --probe" in err,
                f"verify must say in plain words what happened and what to run: {err!r}")
        required = [probe for cell in data["cells"]["codex-cli"].values() for probe in cell.get("probes", [])]
        local_results = home / "harness" / "host-probe-receipt.json"

        def write_local(version, failing=()):
            write(local_results, json.dumps({"schema_version": 1, "host": "codex-cli", "host_version": version, "machine": "fixture",
                                             "timestamp": "2099-01-01T00:00:00Z",
                                             "results": {probe: {"result": "fail" if probe in failing else "pass", "key_output": "x"} for probe in required}}))

        write_local("9.9.9")
        code, out, err = run(base, env=env)
        require("PASS:codex_version" in out and "PASS:codex_host_probe_receipt" in out,
                f"passing results of this machine on the installed version must satisfy both checks: {err or out}")
        write_local("9.9.9", failing=("observe.post-tool-record",))
        code, out, err = run(base, env=env)
        require(code != 0 and "FAIL:codex_host_probe_receipt" in out and "observe (run: observe.post-tool-record)" in err,
                f"a failed result of this machine must fail verify and be named: {err or out}")
        # On a version that the table covers, a newer attempt of this machine that could not run withdraws the table's pass.
        env["FAKE_CODEX_VERSION"] = probed
        write(local_results, json.dumps({"schema_version": 1, "host": "codex-cli", "host_version": probed, "machine": "fixture",
                                         "timestamp": "2099-01-01T00:00:00Z",
                                         "results": {"restrict.symlink-then-parent": {"result": "not_run", "key_output": "the link exists already"}}}))
        code, out, err = run(base, env=env)
        require(code != 0 and "FAIL:codex_host_probe_receipt" in out and "restrict (run: restrict.symlink-then-parent)" in err,
                f"a probe that could not run in the newest attempt of this machine must not pass on an older receipt: {err or out}")
        local_results.unlink()
        code, out, err = run(base, env=env)
        require("PASS:codex_host_probe_receipt" in out, f"without results of this machine the table decides: {err or out}")
        env["FAKE_CODEX_VERSION"] = "9.9.9"
        write_local("9.9.8")
        code, out, err = run(base, env=env)
        require(code != 0 and "FAIL:codex_version" in out and "FAIL:codex_host_probe_receipt" in out,
                f"results of another Codex version must not count: {err or out}")
        local_results.unlink()

        code, out, err = run([sys.executable, str(repo / "scripts" / "dhf_conformance.py"), "record", "--probe", "restrict.control-plane-delete",
                              "--result", "fail", "--key-output", "apply_patch reported a missing file", "--host-version", "0.172.0",
                              "--machine", "fixture", "--timestamp", "2026-11-27T09:00:00-05:00"], cwd=repo)
        demoted = json.loads((repo / "docs" / "dhf-conformance.json").read_text(encoding="utf-8"))
        require(code == 1 and demoted["receipts"][-1]["result"] == "fail"
                and demoted["cells"]["codex-cli"]["restrict"]["status"] == "registered_unverified",
                f"recording a failed probe must keep the receipt and demote the cell: {err or out}")
        code, out, err = run([sys.executable, str(repo / "scripts" / "dhf_conformance.py"), "check"], cwd=repo)
        require(code == 0, f"the table must stay valid after a failed receipt is recorded: {err or out}")
    print("[PASS] DHF conformance table, doctor, installed-Guard probe, and Codex version rule")


def test_harness_scope_and_seven_target_manifests():
    require(HARNESS_SCOPE.is_file(), "canonical harness scope manifest must remain available to legacy consumers")
    require(HARNESS_GUARD_TARGETS.is_file(), "canonical seven-target manifest must exist")
    manifest = json.loads(HARNESS_GUARD_TARGETS.read_text(encoding="utf-8"))
    targets = manifest.get("targets")
    require(isinstance(targets, list) and len(targets) == 7, "harness promotion manifest must contain exactly seven targets")
    sources = {item["source"] for item in targets}
    require(
        sources
        == {
            "codex/hooks/task_state.py",
            "codex/hooks/harness_guard.py",
            "codex/hooks/harness_observer.py",
            "codex/hooks/session_bearing.py",
            "codex/bin/codex-task",
            "codex/runtime/harness-scope.json",
            "codex/runtime/harness-guard-targets.json",
        },
        "seven source targets must match the existing promotion transaction",
    )
    require("codex/runtime/tool-policy.json" not in sources, "tool-policy must remain outside the target set")
    require(all((ROOT / item["source"]).is_file() for item in targets), "every target source must exist")

    print("[PASS] harness seven-target promotion manifest")


def test_harness_feedback_conversion_health():
    from scripts.harness_feedback import compute_conversion_health

    healthy = [
        {
            "timestamp": "2026-06-01T00:00:03",
            "event_type": "verification_result",
            "command": "python3 test_runner.py",
            "exit_code": 0,
            "key_output": "[PASS]",
        },
        {"timestamp": "2026-06-01T00:00:02", "event_type": "tool_call", "command": "python3 test_runner.py"},
        {"timestamp": "2026-06-01T00:00:01", "event_type": "tool_call", "command": "rg foo"},
    ]
    require(compute_conversion_health(healthy)["status"] == "healthy", "verification should be productive")

    stalled = [
        {"timestamp": f"2026-06-01T00:00:0{i}", "event_type": "tool_call", "command": "pytest -q"}
        for i in range(6)
    ]
    result = compute_conversion_health(stalled)
    require(result["status"] == "stalled", "repeated unproductive tool calls should be stalled")
    require(
        "many_tool_calls_without_productive_feedback" in result["low_conversion_signals"],
        "stall signal should be named",
    )

    insufficient = [{"timestamp": "2026-06-01T00:00:01", "event_type": "tool_call", "command": "pwd"}]
    require(
        compute_conversion_health(insufficient)["status"] == "insufficient_evidence",
        "small windows should be explicit",
    )

    # SHI-633: the observer cannot see an exit status on the current host and
    # verification receipts go to the State Log, so tool calls alone are not a stall.
    tool_calls_only = [
        {"timestamp": f"2026-06-01T00:00:0{i}", "event_type": "tool_call", "tool_name": "Bash"}
        for i in range(6)
    ]
    quiet = compute_conversion_health(tool_calls_only)
    require(quiet["status"] == "no_signal" and "no verification" in quiet["reason"],
            f"tool calls without any productive record must read as no_signal, not stalled: {quiet}")
    require(compute_conversion_health(stalled)["status"] == "stalled",
            "a repeated identical command without productive feedback still reads as stalled")

    print("[PASS] harness feedback conversion health")


def test_harness_report_cli_summarizes_evidence():
    with tempfile.TemporaryDirectory() as tmp:
        codex_home = Path(tmp) / ".codex"

        code, out, err = run([sys.executable, str(HARNESS_REPORT), "--evidence-dir", str(codex_home / "harness" / "evidence"), "--json"])
        require(code == 0, f"empty report should succeed: {err or out}")
        empty_summary = json.loads(out)
        require(empty_summary["total_events"] == 0, "empty report should have zero total events")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_EVIDENCE),
                "append",
                "--codex-home",
                str(codex_home),
                "--event-type",
                "verification_result",
                "--phase",
                "validation",
                "--cwd",
                str(ROOT),
                "--command",
                "python3 test_runner.py",
                "--exit-code",
                "0",
                "--key-output",
                "[PASS] all tests",
            ]
        )
        require(code == 0, f"verification evidence append failed: {err or out}")
        evidence_file = Path(out)
        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_EVIDENCE),
                "append",
                "--codex-home",
                str(codex_home),
                "--event-type",
                "guardrail_decision",
                "--phase",
                "development",
                "--cwd",
                str(ROOT),
                "--approval-state",
                "blocked",
                "--failure-class",
                "forbidden_input",
                "--message",
                "dynamic execution denied",
            ]
        )
        require(code == 0, f"guardrail evidence append failed: {err or out}")
        with evidence_file.open("a", encoding="utf-8") as handle:
            legacy_event = {
                "schema_version": 1,
                "timestamp": "2000-01-01T00:00:00+00:00",
                "event_type": "checkpoint",
                "cwd": str(ROOT),
                "phase": "handoff",
                "message": "legacy checkpoint without evidence kind",
            }
            handle.write(json.dumps(legacy_event, ensure_ascii=False, sort_keys=True) + "\n")
            handle.write("{bad json\n")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_REPORT),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
                "--cwd",
                str(ROOT),
                "--phase",
                "validation",
                "--json",
            ]
        )
        require(code == 0, f"filtered report should succeed: {err or out}")
        summary = json.loads(out)
        require(summary["total_events"] == 1, f"expected one validation event, got {summary['total_events']}")
        require(summary["malformed_count"] == 1, "malformed JSONL line should be counted")
        require(summary["phase_counts"]["validation"] == 1, "validation phase should be counted")
        require("evidence_kind_counts" in summary, "report JSON should include evidence kind counts")
        require(summary["evidence_kind_counts"]["routine"] >= 1, "verification receipt should count as routine evidence")
        require("conversion_health" in summary, "report JSON should include conversion health")
        require(
            summary["conversion_health"]["status"] in {"healthy", "watch", "stalled", "insufficient_evidence"},
            "conversion status should be valid",
        )
        require(
            summary["recent_verifications"][0]["command"] == "python3 test_runner.py",
            "recent verification should include command",
        )

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_REPORT),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
                "--evidence-kind",
                "routine",
                "--json",
            ]
        )
        require(code == 0, f"routine evidence report should succeed: {err or out}")
        routine_summary = json.loads(out)
        require(routine_summary["total_events"] == 1, "routine report should only include routine evidence")
        require(
            routine_summary["event_type_counts"]["verification_result"] == 1,
            "routine report should include verification receipt",
        )

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_REPORT),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
                "--evidence-kind",
                "decision",
                "--json",
            ]
        )
        require(code == 0, f"decision evidence report should succeed: {err or out}")
        decision_summary = json.loads(out)
        require(decision_summary["total_events"] == 1, "decision report should only include decision evidence")
        require(
            decision_summary["event_type_counts"]["guardrail_decision"] == 1,
            "decision report should include guardrail decision",
        )

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_REPORT),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
                "--evidence-kind",
                "unknown",
                "--json",
            ]
        )
        require(code == 0, f"unknown evidence report should succeed: {err or out}")
        unknown_summary = json.loads(out)
        require(unknown_summary["total_events"] == 1, "unknown report should include only legacy evidence")
        require(unknown_summary["evidence_kind_counts"]["unknown"] == 1, "legacy evidence should count as unknown")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_REPORT),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
                "--event-type",
                "guardrail_decision",
            ]
        )
        require(code == 0, f"markdown report should succeed: {err or out}")
        require("Conversion Health" in out, "markdown report should include conversion health section")
        require("Recent Guardrail Or Sandbox Failure" in out, "markdown report should include failure section")
        require("dynamic execution denied" in out, "markdown report should include guardrail message")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_REPORT),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
                "--cwd",
                str(ROOT),
                "--limit",
                "1",
                "--json",
            ]
        )
        require(code == 0, f"limited report should succeed: {err or out}")
        limited_summary = json.loads(out)
        require(
            limited_summary["conversion_health"]["window_event_count"] >= 2,
            "conversion health should use post-filter pre-limit events",
        )

    print("[PASS] harness report CLI summarizes evidence")


def test_harness_cost_report_rollout_fixture():
    require(HARNESS_COST_REPORT.is_file(), "missing harness cost reporter")
    require(HARNESS_COST_ROLLOUT_FIXTURE.is_file(), "missing sanitized rollout token-count fixture")
    fixture_event = json.loads(HARNESS_COST_ROLLOUT_FIXTURE.read_text(encoding="utf-8").strip())
    expected_total = fixture_event["payload"]["info"]["total_token_usage"]
    expected_last = fixture_event["payload"]["info"]["last_token_usage"]

    code, out, err = run([
        sys.executable, str(HARNESS_COST_REPORT),
        "--rollout", str(HARNESS_COST_ROLLOUT_FIXTURE), "--json",
    ])
    require(code == 0, f"fixture cost report should succeed: {err or out}")
    result = json.loads(out)
    for source_key, report_key in [
        ("input_tokens", "input"),
        ("cached_input_tokens", "cached_input"),
        ("output_tokens", "output"),
    ]:
        require(result["totals"][report_key] == expected_total[source_key],
                f"cost total mismatch: {report_key}")
        require(result["turns"][-1][report_key] == expected_last[source_key],
                f"turn cost mismatch: {report_key}")
    require(result["totals"]["uncached_input"] ==
            expected_total["input_tokens"] - expected_total["cached_input_tokens"],
            "uncached input must be derived from the upstream totals")
    require(result["turns"][-1]["compaction_ordinal"] == 0,
            "single-event fixture should start at compaction ordinal zero")
    require(result["totals"].get("requests_total") == 1,
            "one cumulative token change must count as one API request")
    require(result["turns"][-1].get("requests") == 1,
            "fixture turn must report its API request count")
    require(result["turns"][-1].get("input_sum") == expected_total["input_tokens"],
            "fixture turn input_sum must reconcile to the cumulative total")
    require(sum(turn.get("input_sum", 0) for turn in result["turns"]) == result["totals"]["input"],
            "fixture turn input sums must equal the final rollout input total")
    require(result["tool_calls"] == {}, "single token-count fixture should have no tool calls")
    require(result["subagent_attribution"] == "not_available",
            "fixture without parent metadata must not guess subagent attribution")
    require(result["subagent_attribution_reason"] ==
            "No independent child rollout can be linked from the parent rollout metadata.",
            "unavailable subagent attribution must explain the observable limit")

    with tempfile.TemporaryDirectory() as tmp:
        baseline_dir = Path(tmp)
        (baseline_dir / "before-old.json").write_text(json.dumps({
            "git_head": "36d51c2",
            "codex_config_sha256": "30dac4fc328443011fa7bdf5dc067a9b2380b263870649500e5cddfc61ec59a7",
        }), encoding="utf-8")
        code, out, err = run([
            sys.executable, str(HARNESS_COST_REPORT),
            "--rollout", str(HARNESS_COST_ROLLOUT_FIXTURE), "--json",
            "--baseline-dir", str(baseline_dir),
            "--git-head", "36d51c2",
            "--codex-config-sha256", "da39d3671936efa89ee4c9a9953dbbb6bbd17393273b6f59758abcda41b4acae",
        ])
        require(code == 0, f"identity drift report should succeed: {err or out}")
        drift_result = json.loads(out)
        require(drift_result.get("identity_drift") is True,
                "changed config identity under one git head must be marked as drift")
        require("WARN identity drift: 30dac4fc -> da39d367" in err,
                "identity drift must emit the old and new hash prefixes")

    with tempfile.TemporaryDirectory() as tmp:
        duplicate_turn_fixture = Path(tmp) / "duplicate-turn.jsonl"
        turn = {"timestamp": "2026-08-22T02:59:50Z", "type": "turn_context",
                "payload": {"turn_id": "turn-a"}}
        empty_turn = {"timestamp": "2026-08-22T03:00:00Z", "type": "turn_context",
                      "payload": {"turn_id": "turn-b"}}
        duplicate_turn_fixture.write_text(
            "\n".join([json.dumps(turn), json.dumps(turn), json.dumps(fixture_event), json.dumps(empty_turn)]) + "\n",
            encoding="utf-8",
        )
        code, out, err = run([
            sys.executable, str(HARNESS_COST_REPORT),
            "--rollout", str(duplicate_turn_fixture), "--json",
        ])
        require(code == 0, f"duplicate turn fixture should succeed: {err or out}")
        duplicate_result = json.loads(out)
        require(len(duplicate_result["turns"]) == 2,
                "repeated turn_context records must not duplicate one logical turn")
        require(duplicate_result["turns"][1] == {
            "index": 2, "turn_id": "turn-b", "status": "no_usage_event"
        }, "turn without token_count must be explicit instead of reporting zero usage")

    code, out, err = run([
        sys.executable, str(HARNESS_COST_REPORT),
        "--rollout", str(HARNESS_COST_ROLLOUT_FIXTURE.with_name("missing.jsonl")), "--json",
    ])
    require(code != 0 and "rollout not found" in err,
            "missing rollout must fail clearly without producing a report")
    print("[PASS] harness cost report rollout fixture")


def test_harness_cost_report_uses_cost_relevant_config_keys():
    fixture_paths = {
        "after-p0-2": CONFIG_IDENTITY_FIXTURES / "after-p0-2.toml",
        "service-tier": CONFIG_IDENTITY_FIXTURES / "service-tier-default.toml",
        "personality": CONFIG_IDENTITY_FIXTURES / "personality-changed.toml",
    }
    require(all(path.is_file() for path in fixture_paths.values()), "missing config identity fixtures")
    spec = importlib.util.spec_from_file_location("harness_cost_report_identity_test", HARNESS_COST_REPORT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    hashes = {name: module.config_hashes(path) for name, path in fixture_paths.items()}
    require(hashes["after-p0-2"]["codex_config_sha256"] ==
            "0247f4ebc0bd25b9b5f68afc130709a2ab41b77a891de081b8412f24a54a9f07",
            "after-p0-2 full config hash mismatch")
    require(hashes["service-tier"]["codex_config_sha256"] ==
            "344f434a2bf02a1a7a3f82a27787f13ee95c3d6c6da88865585ee5440975e54b",
            "service-tier full config hash mismatch")
    require(hashes["after-p0-2"]["codex_config_keys_sha256"] ==
            hashes["service-tier"]["codex_config_keys_sha256"],
            "service_tier must not change cost-relevant identity")
    require(hashes["after-p0-2"]["codex_config_keys_sha256"] !=
            hashes["personality"]["codex_config_keys_sha256"],
            "personality must change cost-relevant identity")

    with tempfile.TemporaryDirectory() as tmp:
        baseline = Path(tmp)
        (baseline / "before.json").write_text(json.dumps({"git_head": "fixture",
            **hashes["after-p0-2"]}), encoding="utf-8")
        code, out, err = run([sys.executable, str(HARNESS_COST_REPORT), "--rollout",
            str(HARNESS_COST_ROLLOUT_FIXTURE), "--json", "--baseline-dir", str(baseline),
            "--git-head", "fixture", "--codex-config", str(fixture_paths["service-tier"])])
        require(code == 0, f"service-tier identity report failed: {err or out}")
        require(json.loads(out)["identity_drift"] is False,
                "equal cost-relevant identity must not report drift")
        code, out, err = run([sys.executable, str(HARNESS_COST_REPORT), "--rollout",
            str(HARNESS_COST_ROLLOUT_FIXTURE), "--json", "--baseline-dir", str(baseline),
            "--git-head", "fixture", "--codex-config", str(fixture_paths["personality"])])
        require(code == 0 and json.loads(out)["identity_drift"] is True,
                f"personality identity drift should be reported: {err or out}")

    print("[PASS] harness cost report uses cost-relevant config keys")


def test_harness_refresh_identity_status_current_head():
    code, out, err = run([sys.executable, str(HARNESS_REFRESH_IDENTITY), "status"])
    require(code == 0, f"current identity status should be fresh: {err or out}")
    lines = out.splitlines()
    require([line.split()[0] for line in lines] == ["A"],
            f"status should report the one layer, A: {lines}")
    require(all("current=" in line and "expected=" in line and line.endswith("state=fresh") for line in lines),
            f"the source digest should be approved: {lines}")

    print("[PASS] harness refresh identity status current HEAD")


def test_harness_refresh_identity_refresh_order_and_approval():
    spec = importlib.util.spec_from_file_location("harness_refresh_identity_refresh_test", HARNESS_REFRESH_IDENTITY)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)

    def refresh(root, message, approve):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            module.refresh(root, message, approve=approve)
        return stdout.getvalue()

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        approvals = root / module.APPROVALS
        approvals.parent.mkdir(parents=True)
        approvals.write_text("# approvals\n", encoding="utf-8")
        line = "sha256:" + "a" * 64 + "  test"
        with mock.patch.object(module, "source_digest", return_value="a" * 64):
            require(module.status(root) == ([f"A current=sha256:absent expected=sha256:{'a' * 64} state=stale"], False),
                    "an unapproved digest must be stale")
            require(refresh(root, "test", False) == line + "\n", "refresh must print the approval line")
            require(approvals.read_text(encoding="utf-8") == "# approvals\n",
                    "refresh without --approve must not write the approval list")
            require(refresh(root, "test", True) == line + "\n" and
                    approvals.read_text(encoding="utf-8") == "# approvals\n" + line + "\n",
                    "refresh with --approve must append the approval line")
            refresh(root, "another message", True)
            require(approvals.read_text(encoding="utf-8") == "# approvals\n" + line + "\n",
                    "an approved digest must not get a second line")
            require(module.status(root)[1] is True, "an approved digest must be fresh")
            for bad in ("", "   ", "two\nlines"):
                try:
                    refresh(root, bad, True)
                except ValueError:
                    continue
                raise AssertionError(f"refresh must refuse the message {bad!r}")
        with mock.patch.object(module, "source_digest", return_value="b" * 64):
            require(module.status(root) == (
                [f"A current=sha256:{'a' * 64} expected=sha256:{'b' * 64} state=stale"], False),
                "a changed source must be stale and name the last approved digest")

    removed = ("_generator", "_capture", "_transition", "_observation_identity", "CORPUS", "OBSERVATIONS")
    require(not any(hasattr(module, name) for name in removed),
            "layers B, C and D were retired with the simplification corpus (SHI-689)")

    print("[PASS] harness refresh identity prints, approves, and reports the source digest")


def test_harness_agent_team_validator():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        plan_path = tmp_path / "plan.json"

        def demand(level: str = "medium") -> dict[str, str]:
            return {
                "level": level,
                "L": "Adds one validator behavior with tests.",
                "H_tool": "Known Python CLI and test runner.",
                "S_state": "Touches validator, docs, and tests.",
                "N_obs": "Local deterministic JSON.",
            }

        def gate(level: str = "medium", scope: str = "worker", command: str = "python3 test_runner.py") -> dict[str, str]:
            value = {
                "gate_scope": scope,
                "command": command,
                "rationale": "Full local runner covers validator behavior and existing contracts.",
            }
            if level in {"medium", "high"}:
                value["focused_gate_command"] = command
            if level == "high":
                value["full_gate_command"] = "python3 test_runner.py"
                value["new_probe"] = "high-demand missing full gate regression"
            if scope == "integrator":
                value["integrator_gate_command"] = "python3 test_runner.py"
            return value

        def context_policy(
            tier: str,
            *,
            fork_turns: str | int = "none",
            allowed_skills: list[str] | None = None,
            allowed_mcp: list[str] | None = None,
            upstream_inputs: list[str] | None = None,
            reason: str | None = None,
        ) -> dict[str, Any]:
            value: dict[str, Any] = {
                "fork_turns": fork_turns,
                "model_tier": tier,
                "allowed_skills": allowed_skills or [],
                "allowed_mcp": allowed_mcp or [],
                "upstream_inputs": upstream_inputs or [],
            }
            if reason is not None:
                value["reason"] = reason
            return value

        def worker_agent(
            agent_id: str = "worker",
            *,
            write_set: list[str] | None = None,
            verification_command: str = "python3 test_runner.py",
            level: str = "medium",
            gate_scope: str = "worker",
            gate_command: str = "python3 test_runner.py",
        ) -> dict[str, Any]:
            return {
                "id": agent_id,
                "role": "worker",
                "scope": "validator behavior",
                "write_set": write_set or ["scripts/harness_agent_team.py"],
                "verification_command": verification_command,
                "task_demand": demand(level),
                "green_gate": gate(level, gate_scope, gate_command),
                "context_policy": context_policy("worker"),
            }

        valid_plan = {
            "agents": [
                {
                    "id": "worker-runtime",
                    "role": "worker",
                    "scope": "runtime report CLI",
                    "write_set": ["scripts/harness_report.py"],
                    "verification_command": "python3 test_runner.py",
                    "task_demand": demand("medium"),
                    "green_gate": gate("medium"),
                    "context_policy": context_policy(
                        "worker",
                        allowed_skills=["tdd"],
                        allowed_mcp=["filesystem"],
                        upstream_inputs=["artifacts/planner-summary.json"],
                    ),
                    "brief": {
                        "category": "enhancement",
                        "summary": "Add runtime report behavior.",
                        "current_behavior": "Runtime reports summarize existing evidence.",
                        "desired_behavior": "Runtime reports include the requested behavior.",
                        "key_interfaces": ["scripts/harness_report.py CLI"],
                        "acceptance_criteria": ["python3 test_runner.py passes"],
                        "out_of_scope": ["Changing evidence schema"],
                    },
                },
                {
                    "id": "worker-docs",
                    "role": "worker",
                    "scope": "runtime docs",
                    "write_set": ["docs/HARNESS_RUNTIME.md"],
                    "verification_command": "python3 test_runner.py",
                    "task_demand": demand("low"),
                    "green_gate": gate("low"),
                    "context_policy": context_policy("worker"),
                },
                {
                    "id": "qa",
                    "role": "qa",
                    "scope": "read-only verification",
                    "write_set": [],
                    "verification_command": "python3 test_runner.py",
                    "context_policy": context_policy("reviewer"),
                },
            ]
        }
        write(plan_path, json.dumps(valid_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code == 0, f"valid agent team should pass: {err or out}")
        require("Agent team valid" in out and "worker-runtime" in out, "valid summary should be handoff-ready")
        require("demand=medium" in out and "green_gate=python3 test_runner.py" in out, "valid summary should include demand gate")

        code, out, err = run([
            sys.executable,
            str(HARNESS_AGENT_TEAM),
            "brief",
            str(plan_path),
            "--agent",
            "worker-runtime",
            "--repo-root",
            str(ROOT),
        ])
        require(code == 0, f"valid plan brief should render: {err or out}")
        require_in_order(out, ["Objective", "Exact files", "Output format", "Verification command", "Context policy"],
                         "brief sections out of order")
        require("Pass fork_turns=none" in out, "brief should render fork_turns")
        require("Allowed skills: tdd" in out and "Allowed MCP servers: filesystem" in out, "brief should render allowlists")
        require(
            "Read upstream summaries first: artifacts/planner-summary.json. Do not reload their skills." in out,
            "brief should render upstream summary instruction",
        )
        require("security-reviewer" not in out, "brief must not name an unlisted skill")

        write(plan_path, json.dumps({"agents": []}))
        code, out, err = run([
            sys.executable,
            str(HARNESS_AGENT_TEAM),
            "brief",
            str(plan_path),
            "--agent",
            "worker-runtime",
            "--repo-root",
            str(ROOT),
        ])
        require(code != 0 and "ERROR[plan_agents]" in err, "brief must reject a plan that does not validate")

        valid_custom_plan = {"agents": [worker_agent("worker")]}
        valid_custom_plan["agents"][0]["context_policy"] = {
            **context_policy("custom", fork_turns=3, reason="Need the last three turns"),
            "model": "gpt-5.6-sol",
            "model_reasoning_effort": "high",
        }
        write(plan_path, json.dumps(valid_custom_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code == 0, f"valid custom context policy should pass: {err or out}")

        default_lists_plan = {
            "agents": [{
                "id": "qa",
                "role": "qa",
                "scope": "read-only verification",
                "write_set": [],
                "verification_command": "python3 test_runner.py",
                "context_policy": {"fork_turns": "none", "model_tier": "reviewer"},
            }]
        }
        write(plan_path, json.dumps(default_lists_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code == 0, f"omitted context lists should default empty: {err or out}")

        missing_policy_plan = {"agents": [worker_agent("worker")]}
        missing_policy_plan["agents"][0].pop("context_policy")
        write(plan_path, json.dumps(missing_policy_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "ERROR[context_policy_missing]" in err, "missing context policy should fail")

        invalid_reviewer_fork_plan = {
            "agents": [{
                "id": "reviewer",
                "role": "reviewer",
                "scope": "review docs",
                "write_set": [],
                "verification_command": "python3 test_runner.py",
                "context_policy": context_policy("reviewer", fork_turns="last:2", reason="Review recent turns"),
            }]
        }
        write(plan_path, json.dumps(invalid_reviewer_fork_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "ERROR[context_policy_fork]" in err, "reviewer fork should fail")

        worker_all_plan = {"agents": [worker_agent("worker")]}
        worker_all_plan["agents"][0]["context_policy"] = context_policy("worker", fork_turns="all", reason="Need history")
        write(plan_path, json.dumps(worker_all_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "ERROR[context_policy_fork]" in err, "worker all fork should fail")

        worker_deep_fork_plan = {"agents": [worker_agent("worker")]}
        worker_deep_fork_plan["agents"][0]["context_policy"] = context_policy("worker", fork_turns=4, reason="Need four turns")
        write(plan_path, json.dumps(worker_deep_fork_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "ERROR[context_policy_fork]" in err, "worker fork above three should fail")

        worker_missing_reason_plan = {"agents": [worker_agent("worker")]}
        worker_missing_reason_plan["agents"][0]["context_policy"] = context_policy("worker", fork_turns=2)
        write(plan_path, json.dumps(worker_missing_reason_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "ERROR[context_policy_fork]" in err, "non-none fork should require a reason")

        invalid_tier_plan = {"agents": [worker_agent("worker")]}
        invalid_tier_plan["agents"][0]["context_policy"] = context_policy("manager")
        write(plan_path, json.dumps(invalid_tier_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "ERROR[context_policy_tier]" in err, "invalid model tier should fail")

        custom_tier_plan = {"agents": [worker_agent("worker")]}
        custom_tier_plan["agents"][0]["context_policy"] = context_policy("custom")
        write(plan_path, json.dumps(custom_tier_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "ERROR[context_policy_tier]" in err, "custom tier should require model settings")

        reload_plan = {
            "agents": [
                {
                    "id": "explorer",
                    "role": "planner",
                    "scope": "inspect source",
                    "write_set": [],
                    "verification_command": "python3 test_runner.py",
                    "context_policy": context_policy("explorer", allowed_skills=["research"]),
                },
                worker_agent("worker"),
            ]
        }
        reload_plan["agents"][1]["context_policy"] = context_policy(
            "worker",
            allowed_skills=["research"],
            upstream_inputs=["artifacts/explorer-summary.json"],
        )
        write(plan_path, json.dumps(reload_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "ERROR[context_policy_reload]" in err, "upstream skill reload should fail")

        overlap_plan = {
            "agents": [
                worker_agent("w1", write_set=["scripts"]),
                worker_agent("w2", write_set=["scripts/harness_report.py"]),
            ]
        }
        write(plan_path, json.dumps(overlap_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "write_set_overlap" in err, "overlapping workers should fail with conflict detail")

        missing_demand_plan = {"agents": [worker_agent("worker")]}
        missing_demand_plan["agents"][0].pop("task_demand")
        write(plan_path, json.dumps(missing_demand_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "task_demand_missing" in err and "agent=worker" in err, "missing demand should fail")

        invalid_level_plan = {"agents": [worker_agent("worker", level="extreme")]}
        write(plan_path, json.dumps(invalid_level_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "task_demand_level" in err and "agent=worker" in err, "invalid demand level should fail")

        high_missing_gate_plan = {"agents": [worker_agent("worker", level="high")]}
        high_missing_gate_plan["agents"][0]["green_gate"].pop("full_gate_command")
        high_missing_gate_plan["agents"][0]["green_gate"].pop("new_probe")
        write(plan_path, json.dumps(high_missing_gate_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(
            code != 0 and "green_gate_high_full_gate" in err and "green_gate_high_new_probe" in err,
            "high demand should require full gate and new probe",
        )

        medium_missing_focused_plan = {"agents": [worker_agent("worker")]}
        medium_missing_focused_plan["agents"][0]["green_gate"].pop("focused_gate_command")
        write(plan_path, json.dumps(medium_missing_focused_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "green_gate_medium_focused_gate" in err, "medium demand should require focused gate")

        mismatched_worker_gate_plan = {
            "agents": [
                worker_agent(
                    "worker",
                    verification_command="python3 test_runner.py",
                    gate_scope="worker",
                    gate_command="python3 -m pytest focused",
                )
            ]
        }
        write(plan_path, json.dumps(mismatched_worker_gate_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "green_gate_command_mismatch" in err, "worker gate should match verification command")

        integrator_gate_plan = {
            "agents": [
                worker_agent(
                    "worker",
                    verification_command="python3 test_runner.py",
                    gate_scope="integrator",
                    gate_command="python3 -m pytest focused",
                )
            ]
        }
        write(plan_path, json.dumps(integrator_gate_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code == 0 and "gate_scope=integrator" in out, f"integrator gate should be valid: {err or out}")

        read_only_plan = {
            "agents": [
                {
                    "id": "reviewer",
                    "role": "reviewer",
                    "scope": "review docs",
                    "write_set": ["docs/HARNESS_RUNTIME.md"],
                    "verification_command": "python3 test_runner.py",
                    "context_policy": context_policy("reviewer"),
                }
            ]
        }
        write(plan_path, json.dumps(read_only_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "read_only_write_set" in err, "read-only role with write_set should fail")

        read_only_demand_plan = {
            "agents": [
                {
                    "id": "reviewer",
                    "role": "reviewer",
                    "scope": "review docs",
                    "write_set": [],
                    "verification_command": "python3 test_runner.py",
                    "task_demand": demand("low"),
                    "context_policy": context_policy("reviewer"),
                }
            ]
        }
        write(plan_path, json.dumps(read_only_demand_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "read_only_demand_gate" in err, "read-only demand should fail")

        read_only_gate_plan = {
            "agents": [
                {
                    "id": "reviewer",
                    "role": "reviewer",
                    "scope": "review docs",
                    "write_set": [],
                    "verification_command": "python3 test_runner.py",
                    "green_gate": gate("low"),
                    "context_policy": context_policy("reviewer"),
                }
            ]
        }
        write(plan_path, json.dumps(read_only_gate_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "read_only_demand_gate" in err, "read-only green gate should fail")

        missing_brief_field_plan = {
            "agents": [
                {
                    "id": "worker",
                    "role": "worker",
                    "scope": "brief validation",
                    "write_set": ["scripts/harness_agent_team.py"],
                    "verification_command": "python3 test_runner.py",
                    "task_demand": demand("medium"),
                    "green_gate": gate("medium"),
                    "context_policy": context_policy("worker"),
                    "brief": {
                        "category": "enhancement",
                        "summary": "Validate durable briefs.",
                        "current_behavior": "Briefs are not validated.",
                        "key_interfaces": ["scripts/harness_agent_team.py validate"],
                        "acceptance_criteria": ["Missing desired behavior fails"],
                        "out_of_scope": ["Issue tracker integration"],
                    },
                }
            ]
        }
        write(plan_path, json.dumps(missing_brief_field_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "brief_desired_behavior" in err, "missing desired behavior should fail")

        empty_acceptance_plan = {
            "agents": [
                {
                    "id": "worker",
                    "role": "worker",
                    "scope": "brief validation",
                    "write_set": ["scripts/harness_agent_team.py"],
                    "verification_command": "python3 test_runner.py",
                    "task_demand": demand("medium"),
                    "green_gate": gate("medium"),
                    "context_policy": context_policy("worker"),
                    "brief": {
                        "category": "enhancement",
                        "summary": "Validate durable briefs.",
                        "current_behavior": "Briefs are not validated.",
                        "desired_behavior": "Briefs reject empty acceptance criteria.",
                        "key_interfaces": ["scripts/harness_agent_team.py validate"],
                        "acceptance_criteria": [],
                        "out_of_scope": ["Issue tracker integration"],
                    },
                }
            ]
        }
        write(plan_path, json.dumps(empty_acceptance_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "brief_acceptance_criteria" in err, "empty acceptance criteria should fail")

        outside_plan = {
            "agents": [
                worker_agent("worker", write_set=[str(tmp_path / "outside.txt")])
            ]
        }
        write(plan_path, json.dumps(outside_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code != 0 and "path_outside_repo" in err, "repo-outside absolute path should fail")

        protected_state_plan = {
            "agents": [
                worker_agent("worker", write_set=["docs/harness-state.md"])
            ]
        }
        write(plan_path, json.dumps(protected_state_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(
            code != 0 and "protected_integrator_surface" in err and "docs/harness-state.md" in err,
            "worker-owned harness state should fail as protected integrator state",
        )

        protected_parent_plan = {
            "agents": [
                worker_agent("worker", write_set=["docs"])
            ]
        }
        write(plan_path, json.dumps(protected_parent_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(
            code != 0 and "protected_integrator_surface" in err and "docs/harness-state.md" in err,
            "worker-owned docs directory should fail because it covers protected harness state",
        )

        slice_local_handoff_plan = {
            "agents": [
                worker_agent("worker", write_set=["docs/handoffs/parallel-worker.md"])
            ]
        }
        write(plan_path, json.dumps(slice_local_handoff_plan))
        code, out, err = run([sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan_path), "--repo-root", str(ROOT)])
        require(code == 0, f"slice-local handoff write set should remain valid: {err or out}")

        fixture_expectations = {
            "valid-two-agent.json": (0, "Agent team valid"),
            "valid-upstream.json": (0, "Agent team valid"),
            "invalid-missing-policy.json": (1, "ERROR[context_policy_missing]"),
            "invalid-reviewer-fork.json": (1, "ERROR[context_policy_fork]"),
            "invalid-reload.json": (1, "ERROR[context_policy_reload]"),
        }
        for name, (expected_code, expected_text) in fixture_expectations.items():
            fixture = HARNESS_AGENT_TEAM_FIXTURES / name
            require(fixture.is_file(), f"missing agent-team fixture: {name}")
            code, out, err = run([
                sys.executable,
                str(HARNESS_AGENT_TEAM),
                "validate",
                str(fixture),
                "--repo-root",
                str(ROOT),
            ])
            require(code == expected_code and expected_text in (out + err), f"unexpected fixture result: {name}")

        code, out, err = run([
            sys.executable,
            str(HARNESS_AGENT_TEAM),
            "brief",
            str(HARNESS_AGENT_TEAM_FIXTURES / "valid-upstream.json"),
            "--agent",
            "consumer",
            "--repo-root",
            str(ROOT),
        ])
        require(code == 0 and "Allowed skills: tdd" in out, f"valid upstream brief should render: {err or out}")
        require("research" not in out and "analysis" not in out, "brief must not leak upstream skill names")

    print("[PASS] harness agent team validator")


def test_agent_dispatch_gate():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        codex_home = tmp_path / ".codex"
        env = os.environ.copy()
        env["CODEX_HOME"] = str(codex_home)
        repo = tmp_path / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)

        evidence_dir = codex_home / "harness" / "evidence"
        invalid_plan = tmp_path / "invalid-plan.json"
        write(invalid_plan, json.dumps({"agents": []}))
        proc = subprocess.run(
            [sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(invalid_plan), "--repo-root", str(repo), "--emit-evidence",
             "--evidence-dir", str(evidence_dir)],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        require(proc.returncode != 0, "invalid plans must fail before evidence append")
        require(not evidence_dir.exists(), "failed validation must not emit evidence")

        plan = tmp_path / "plan.json"
        write(
            plan,
            json.dumps(
                {
                    "agents": [
                        {
                            "id": "w1",
                            "role": "worker",
                            "scope": "edit module a",
                            "write_set": ["src/a.py"],
                            "verification_command": "pytest -k a",
                            "task_demand": {"level": "low", "L": "2", "H_tool": "low", "S_state": "low", "N_obs": "low"},
                            "green_gate": {
                                "gate_scope": "worker",
                                "command": "pytest -k a",
                                "rationale": "touched a",
                            },
                            "context_policy": {
                                "fork_turns": "none",
                                "model_tier": "worker",
                                "allowed_skills": [],
                                "allowed_mcp": [],
                                "upstream_inputs": [],
                            },
                        }
                    ]
                }
            ),
        )
        proc = subprocess.run(
            [sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan), "--repo-root", str(repo), "--emit-evidence"],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        require(proc.returncode != 0 and "--evidence-dir" in proc.stderr and not codex_home.exists(),
                f"--emit-evidence without --evidence-dir must fail and write nothing: {proc.stderr or proc.stdout}")
        proc = subprocess.run(
            [sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan), "--repo-root", str(repo), "--emit-evidence",
             "--evidence-dir", str(evidence_dir)],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        require(proc.returncode == 0, f"validate --emit-evidence failed: {proc.stderr or proc.stdout}")
        events = [
            json.loads(line)
            for path in evidence_dir.glob("*.jsonl")
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        receipts = [event for event in events if event.get("event_type") == "agent_team_validated"]
        require(len(receipts) == 1, "successful validation must emit exactly one decision receipt")
        receipt = receipts[0]
        metadata = receipt.get("metadata") or {}
        require(metadata.get("agent_count") == 1 and metadata.get("worker_count") == 1, "receipt counts must match")
        require(Path(metadata.get("repo_root", "")).resolve() == repo.resolve(), "receipt repo_root must match")
        require(receipt.get("evidence_kind") == "decision", "agent-team receipt must be decision evidence")
        receipt_file = tmp_path / "receipt.json"
        write(receipt_file, json.dumps(receipt))
        code, out, err = run([sys.executable, str(HARNESS_EVIDENCE), "validate", str(receipt_file)])
        require(code == 0, f"agent-team receipt must validate: {err or out}")

        dispatch = {
            "tool_name": "spawn_agent",
            "cwd": str(repo),
            "tool_input": {"plan_sha256": metadata.get("plan_sha256"), "worker_count": 1},
        }
        require(_run_harness_guard(dispatch, env) == {}, "PreToolUse must defer dispatch policy to the workflow layer")

        blocked_home = tmp_path / "blocked-home"
        blocked_home.write_text("not a directory", encoding="utf-8")
        blocked_env = dict(env, CODEX_HOME=str(blocked_home))
        proc = subprocess.run(
            [sys.executable, str(HARNESS_AGENT_TEAM), "validate", str(plan), "--repo-root", str(repo), "--emit-evidence",
             "--evidence-dir", str(blocked_home / "harness" / "evidence")],
            capture_output=True,
            text=True,
            check=False,
            env=blocked_env,
        )
        require(proc.returncode != 0, "evidence append failure must fail validation")

    print("[PASS] agent-team validation evidence and Guard deferral")


def test_harness_checkpoint_field_limits():
    """State Log entries are capped like ShipQ's; an oversized field is refused and nothing is written (SHI-637)."""
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        repo.mkdir(parents=True)
        code, out, err = run(["git", "init", str(repo)])
        require(code == 0, f"temp git init failed: {err or out}")
        state_file = repo / "docs" / "harness-state.md"
        original = "# Harness State\n\n## Current Snapshot\n- phase: development\n\n## State Log\n"
        write(state_file, original)

        def append(summary: str, surfaces: list[str], key_output: str = "[PASS] ok") -> tuple[int, str, str]:
            command = [sys.executable, str(HARNESS_CHECKPOINT), "append", "--repo-root", str(repo),
                       "--state-file", str(state_file), "--phase", "validation", "--summary", summary,
                       "--verification-command", "python3 test_runner.py", "--verification-exit-code", "0",
                       "--verification-key-output", key_output, "--next-safe-task", "continue"]
            for surface in surfaces:
                command += ["--changed-surface", surface]
            return run(command)

        code, _, err = append("s" * 121, ["a"])
        require(code != 0 and "--summary exceeds 120" in err, f"long summary should be refused: {err}")
        code, _, err = append("ok", [f"s{i}" for i in range(13)])
        require(code != 0 and "--changed-surface exceeds 12" in err, f"13 surfaces should be refused: {err}")
        code, _, err = append("ok", ["a"], key_output="line1\nline2")
        require(code != 0 and "single line" in err, f"multiline key output should be refused: {err}")
        require(state_file.read_text(encoding="utf-8") == original, "a refused checkpoint must not write")
        code, out, err = append("s" * 120, [f"s{i}" for i in range(12)], key_output="k" * 320)
        require(code == 0, f"fields at the caps should be accepted: {err or out}")
    print("[PASS] harness checkpoint field limits")


def test_archive_harness_state_moves_verbatim():
    """The ported ShipQ archive script moves the oldest entries verbatim and keeps the latest (SHI-637)."""
    script = ROOT / "scripts" / "archive_harness_state.py"
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        entries = [f"### 2026-0{5 if i < 6 else 6}-{i + 1:02d}T10:00:00-04:00\n- phase: ship\n- summary: entry {i}\n"
                   for i in range(12)]
        head = "# Harness State\n\n## Current Snapshot\n- phase: ship\n"
        write(repo / "docs" / "harness-state.md", head + "\n## State Log\n\n" + "\n".join(entries))

        code, out, err = run([sys.executable, str(script), "--repo-root", str(repo), "--dry-run", "--verify-only",
                              "--keep-latest", "10"])
        require(code == 0 and "entries_to_move=2" in out, f"dry run should plan two moves: {err or out}")
        require(not (repo / "docs" / "harness-state-archive").exists(), "dry run must not write")

        code, out, err = run([sys.executable, str(script), "--repo-root", str(repo), "--apply", "--keep-latest", "10"])
        require(code == 0, f"apply failed: {err or out}")
        state = (repo / "docs" / "harness-state.md").read_text(encoding="utf-8")
        archive = (repo / "docs" / "harness-state-archive" / "2026-05.md").read_text(encoding="utf-8")
        require(archive == entries[0] + entries[1], "archived entries must be verbatim")
        require(state.index("## Archived State Log Entries") < state.index("## State Log"),
                "pointer table must sit before the State Log")
        require("| 2026-05 | [harness-state-archive/2026-05.md](harness-state-archive/2026-05.md) | 2 |" in state,
                "pointer row should link the month file with its count")
        log = state.split("## State Log", 1)[1]
        require(log.count("### 2026-") == 10 and all(entry in log for entry in entries[2:]),
                "the latest ten entries must stay unchanged")

        code, out, err = run([sys.executable, str(script), "--repo-root", str(repo), "--apply", "--keep-latest", "10"])
        require(code == 0 and "entries_to_move=0" in out, f"second apply should move nothing: {err or out}")

        # A failed state write rolls the archive writes back, so a retry can finish the move.
        sys.path.insert(0, str(ROOT / "scripts"))
        import archive_harness_state as archiver
        write(repo / "docs" / "harness-state.md", state.rstrip("\n") + "\n\n" + "\n".join(
            f"### 2026-07-{day:02d}T10:00:00-04:00\n- summary: late {day}\n" for day in range(1, 4)))
        before = sorted((path.name, path.read_text(encoding="utf-8"))
                        for path in (repo / "docs" / "harness-state-archive").glob("*.md"))
        state_before = (repo / "docs" / "harness-state.md").read_text(encoding="utf-8")
        real_write = archiver._atomic_write

        def failing_write(path, text, *, mode):
            if path.name == "harness-state.md":
                raise OSError("simulated state write failure")
            real_write(path, text, mode=mode)

        archiver._atomic_write = failing_write
        try:
            archiver.apply_archive_plan(repo, Path("docs/harness-state.md"),
                                        archive_dir=Path("docs/harness-state-archive"), keep_latest=10)
            require(False, "the simulated failure should propagate")
        except OSError:
            pass
        finally:
            archiver._atomic_write = real_write
        after = sorted((path.name, path.read_text(encoding="utf-8"))
                       for path in (repo / "docs" / "harness-state-archive").glob("*.md"))
        require(after == before, "archive files must be rolled back after a failed state write")
        require((repo / "docs" / "harness-state.md").read_text(encoding="utf-8") == state_before,
                "the active State Log must be unchanged after a failed move")
        code, out, err = run([sys.executable, str(script), "--repo-root", str(repo), "--apply", "--keep-latest", "10"])
        require(code == 0 and "entries_to_move=3" in out, f"retry after a failed move should succeed: {err or out}")
    print("[PASS] archive harness state moves verbatim")


def test_harness_checkpoint_helper():
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        repo.mkdir(parents=True)
        code, out, err = run(["git", "init", str(repo)])
        require(code == 0, f"temp git init failed: {err or out}")
        state_file = repo / "docs" / "harness-state.md"
        write(
            state_file,
            "# Harness State\n\n"
            "## Current Snapshot\n"
            "- phase: development\n"
            "- next_safe_task: initial\n"
            "- latest_checkpoint: pending\n"
            "- latest_verification: pending\n\n"
            "## State Log\n",
        )
        write(repo / "dirty.txt", "dirty\n")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_CHECKPOINT),
                "append",
                "--repo-root",
                str(repo),
                "--state-file",
                str(state_file),
                "--phase",
                "validation",
                "--summary",
                "checkpoint smoke",
                "--changed-surface",
                "scripts/harness_checkpoint.py",
                "--verification-command",
                "python3 test_runner.py",
                "--verification-exit-code",
                "0",
                "--verification-key-output",
                "[PASS] checkpoint",
                "--next-safe-task",
                "continue validation",
            ]
        )
        require(code == 0, f"valid checkpoint append failed: {err or out}")
        state_text = state_file.read_text(encoding="utf-8")
        require("checkpoint smoke" in state_text, "checkpoint summary should be appended")
        require("- phase: validation" in state_text, "current snapshot phase should update")
        require("dirty_status: dirty" in state_text, "dirty git status should be captured")
        require("command=python3 test_runner.py" in state_text, "latest verification should be updated")
        require(
            "compaction_ordinal" not in state_text and "transition_key" not in state_text and "gate_decision" not in state_text,
            "old checkpoint invocation should remain old-format compatible",
        )

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_CHECKPOINT),
                "append",
                "--repo-root",
                str(repo),
                "--state-file",
                str(state_file),
                "--phase",
                "validation",
                "--summary",
                "compaction checkpoint smoke",
                "--verification-command",
                "python3 test_runner.py",
                "--verification-exit-code",
                "0",
                "--verification-key-output",
                "[PASS] compaction checkpoint",
                "--compaction-ordinal",
                "2",
                "--transition-key",
                "transition-fixture",
                "--gate-decision",
                "continue-to-boundary",
                "--next-safe-task",
                "continue to boundary",
            ]
        )
        require(code == 0, f"compaction checkpoint append failed: {err or out}")
        compaction_state = state_file.read_text(encoding="utf-8")
        require("- compaction_ordinal: 2" in compaction_state, "checkpoint should persist compaction ordinal")
        require("- transition_key: transition-fixture" in compaction_state, "checkpoint should persist transition key")
        require("- gate_decision: continue-to-boundary" in compaction_state, "checkpoint should persist gate decision")

        code, out, err = run(["git", "add", "dirty.txt", "docs/harness-state.md"], cwd=repo)
        require(code == 0, f"temp git add failed: {err or out}")
        code, out, err = run(["git", "commit", "-m", "seed"], cwd=repo)
        if code != 0:
            code, out, err = run(
                [
                    "git",
                    "-c",
                    "user.name=Harness Test",
                    "-c",
                    "user.email=harness-test@example.invalid",
                    "commit",
                    "-m",
                    "seed",
                ],
                cwd=repo,
            )
        require(code == 0, f"temp git commit failed: {err or out}")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_CHECKPOINT),
                "append",
                "--repo-root",
                str(repo),
                "--state-file",
                str(state_file),
                "--phase",
                "validation",
                "--summary",
                "clean checkpoint smoke",
                "--verification-command",
                "python3 test_runner.py",
                "--verification-exit-code",
                "0",
                "--verification-key-output",
                "[PASS] clean checkpoint",
                "--next-safe-task",
                "continue validation",
            ]
        )
        require(code == 0, f"clean checkpoint append failed: {err or out}")
        require("dirty_status: clean" in state_file.read_text(encoding="utf-8"), "clean git status should be captured")

        before = state_file.read_text(encoding="utf-8")
        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_CHECKPOINT),
                "append",
                "--repo-root",
                str(repo),
                "--state-file",
                str(state_file),
                "--phase",
                "validation",
                "--summary",
                "missing verification",
                "--next-safe-task",
                "continue validation",
            ]
        )
        require(code != 0, "missing verification fields should fail")
        require(state_file.read_text(encoding="utf-8") == before, "failed checkpoint should not write partial state")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_CHECKPOINT),
                "append",
                "--repo-root",
                str(repo),
                "--state-file",
                str(state_file),
                "--phase",
                "handoff",
                "--summary",
                "blocked handoff",
                "--next-safe-task",
                "resume after blocker clears",
                "--blocker",
                "waiting for external decision",
                "--allow-unverified",
            ]
        )
        require(code == 0, f"allow-unverified handoff with blocker should pass: {err or out}")
        require("blocked handoff" in state_file.read_text(encoding="utf-8"), "blocked handoff should be appended")

    print("[PASS] harness checkpoint helper")


def test_harness_requirements_validator():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        template_text = HARNESS_REQUIREMENTS_TEMPLATE.read_text(encoding="utf-8")

        def replace_task_demand_section(markdown: str, replacement: str) -> str:
            start = markdown.index("## Task Demand (D_task)")
            end = markdown.index("## Source Of Truth")
            return markdown[:start] + replacement + markdown[end:]

        code, out, err = run([sys.executable, str(HARNESS_REQUIREMENTS), "validate", str(HARNESS_REQUIREMENTS_TEMPLATE)])
        require(code == 0, f"requirements template should validate: {err or out}")
        require("valid" in out, "requirements validator should print valid on success")

        invalid_missing_task_demand = tmp_path / "missing-task-demand.md"
        invalid_missing_task_demand.write_text(replace_task_demand_section(template_text, ""), encoding="utf-8")
        code, out, err = run([sys.executable, str(HARNESS_REQUIREMENTS), "validate", str(invalid_missing_task_demand)])
        require(code != 0 and "missing heading: ## Task Demand (D_task)" in err, "missing task demand heading should fail")

        invalid_empty_task_demand = tmp_path / "empty-task-demand.md"
        invalid_empty_task_demand.write_text(
            replace_task_demand_section(template_text, "## Task Demand (D_task)\n\n"),
            encoding="utf-8",
        )
        code, out, err = run([sys.executable, str(HARNESS_REQUIREMENTS), "validate", str(invalid_empty_task_demand)])
        require(code != 0 and "task demand must be non-empty" in err, "empty task demand should fail")

        valid_task_demand = (
            "## Task Demand (D_task)\n"
            "- estimated_level: medium\n"
            "- L (reasoning/action steps): 10-14 focused implementation and verification steps.\n"
            "- H_tool (tool-selection ambiguity): low because existing helper and tests are known.\n"
            "- S_state (cross-module state tracking): medium because docs, validator, tests, and state must stay aligned.\n"
            "- N_obs (observation/external noise): low because checks are local and deterministic.\n\n"
        )

        invalid_placeholder_level = tmp_path / "placeholder-task-demand-level.md"
        invalid_placeholder_level.write_text(
            replace_task_demand_section(
                template_text,
                "## Task Demand (D_task)\n"
                "- estimated_level: low | medium | high\n"
                "- L (reasoning/action steps): enough steps to justify medium\n"
                "- H_tool (tool-selection ambiguity): low\n"
                "- S_state (cross-module state tracking): medium\n"
                "- N_obs (observation/external noise): low\n\n",
            ),
            encoding="utf-8",
        )
        code, out, err = run([sys.executable, str(HARNESS_REQUIREMENTS), "validate", str(invalid_placeholder_level)])
        require(
            code != 0 and "task demand estimated_level must be one of: low, medium, high" in err,
            "placeholder task demand level should fail",
        )

        invalid_missing_estimated_level = tmp_path / "missing-estimated-level.md"
        invalid_missing_estimated_level.write_text(
            replace_task_demand_section(
                template_text,
                valid_task_demand.replace("- estimated_level: medium\n", ""),
            ),
            encoding="utf-8",
        )
        code, out, err = run([sys.executable, str(HARNESS_REQUIREMENTS), "validate", str(invalid_missing_estimated_level)])
        require(
            code != 0 and "task demand field is required: estimated_level" in err,
            "missing task demand estimated_level should fail",
        )

        invalid_blank_estimated_level = tmp_path / "blank-estimated-level.md"
        invalid_blank_estimated_level.write_text(
            replace_task_demand_section(
                template_text,
                valid_task_demand.replace("- estimated_level: medium", "- estimated_level:"),
            ),
            encoding="utf-8",
        )
        code, out, err = run([sys.executable, str(HARNESS_REQUIREMENTS), "validate", str(invalid_blank_estimated_level)])
        require(
            code != 0 and "task demand field must be non-empty: estimated_level" in err,
            "blank task demand estimated_level should fail",
        )

        field_lines = {
            "L": "- L (reasoning/action steps): 10-14 focused implementation and verification steps.\n",
            "H_tool": "- H_tool (tool-selection ambiguity): low because existing helper and tests are known.\n",
            "S_state": "- S_state (cross-module state tracking): medium because docs, validator, tests, and state must stay aligned.\n",
            "N_obs": "- N_obs (observation/external noise): low because checks are local and deterministic.\n",
        }
        for field, line in field_lines.items():
            invalid_missing_field = tmp_path / f"missing-task-demand-{field}.md"
            invalid_missing_field.write_text(
                replace_task_demand_section(template_text, valid_task_demand.replace(line, "")),
                encoding="utf-8",
            )
            code, out, err = run([sys.executable, str(HARNESS_REQUIREMENTS), "validate", str(invalid_missing_field)])
            require(
                code != 0 and f"task demand field is required: {field}" in err,
                f"missing task demand field should fail: {field}",
            )

        invalid_blank_component = tmp_path / "blank-task-demand-component.md"
        invalid_blank_component.write_text(
            replace_task_demand_section(
                template_text,
                valid_task_demand.replace(
                    "- L (reasoning/action steps): 10-14 focused implementation and verification steps.",
                    "- L (reasoning/action steps):",
                ),
            ),
            encoding="utf-8",
        )
        code, out, err = run([sys.executable, str(HARNESS_REQUIREMENTS), "validate", str(invalid_blank_component)])
        require(code != 0 and "task demand field must be non-empty: L" in err, "blank task demand field should fail")

        valid_populated_task_demand = tmp_path / "populated-task-demand.md"
        valid_populated_task_demand.write_text(
            replace_task_demand_section(template_text, valid_task_demand),
            encoding="utf-8",
        )
        code, out, err = run([sys.executable, str(HARNESS_REQUIREMENTS), "validate", str(valid_populated_task_demand)])
        require(code == 0 and "valid" in out, f"populated task demand should validate: {err or out}")

        invalid_missing_heading = tmp_path / "missing-heading.md"
        invalid_missing_heading.write_text(
            "# Harness Requirements\n\n"
            "## Goal\nShip a runtime slice.\n\n"
            "## Audience\nCodex operator.\n\n"
            "## Scope\n- scripts\n\n"
            "## Non-Goals\n- no remote operations\n\n"
            "## Constraints\n- standard library only\n\n"
            "## Source Of Truth\n- docs\n\n"
            "## Acceptance Criteria\n- [ ] validator catches missing sections\n\n"
            "## Risks\n- stale docs\n\n"
            "## Handoff Notes\n- continue safely\n",
            encoding="utf-8",
        )
        code, out, err = run([sys.executable, str(HARNESS_REQUIREMENTS), "validate", str(invalid_missing_heading)])
        require(code != 0 and "missing heading" in err, "missing verification gate heading should fail")

        invalid_empty_acceptance = tmp_path / "empty-acceptance.md"
        invalid_empty_acceptance.write_text(
            HARNESS_REQUIREMENTS_TEMPLATE.read_text(encoding="utf-8").replace(
                "- [ ] Define at least one concrete, observable acceptance criterion.",
                "",
            ),
            encoding="utf-8",
        )
        code, out, err = run([sys.executable, str(HARNESS_REQUIREMENTS), "validate", str(invalid_empty_acceptance)])
        require(code != 0 and "acceptance criterion" in err, "empty acceptance criteria should fail")

        invalid_missing_verification = tmp_path / "missing-verification.md"
        template_without_verification = HARNESS_REQUIREMENTS_TEMPLATE.read_text(encoding="utf-8")
        for command in [
            "- `<the repository's full test command>`",
            "- `git diff --check`",
        ]:
            template_without_verification = template_without_verification.replace(command, "")
        invalid_missing_verification.write_text(template_without_verification, encoding="utf-8")
        code, out, err = run([sys.executable, str(HARNESS_REQUIREMENTS), "validate", str(invalid_missing_verification)])
        require(code != 0 and "verification command" in err, "missing verification command should fail")

    print("[PASS] harness requirements validator")


def test_harness_ledger_contract():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        requirements = tmp_path / "requirements.md"
        ledger_path = tmp_path / "ledger.json"
        write(
            requirements,
            "# Ledger Contract\n\n"
            "## Goal\nShip a verifiable slice.\n\n"
            "## Audience\nOperator.\n\n"
            "## Scope\nLocal test.\n\n"
            "## Non-Goals\nNo runtime writes.\n\n"
            "## Constraints\nStandard library only.\n\n"
            "## Task Demand (D_task)\n"
            "- estimated_level: low\n"
            "- L (reasoning/action steps): two\n"
            "- H_tool (tool-selection ambiguity): low\n"
            "- S_state (cross-module state tracking): low\n"
            "- N_obs (observation/external noise): low\n\n"
            "## Source Of Truth\n- contract\n\n"
            "## Acceptance Criteria\n"
            "- [ ] First behavior\n"
            "  - run focused gate\n"
            "- [ ] Second behavior\n\n"
            "## Verification Gate\n- `python3 test_runner.py`\n\n"
            "## Risks\nNone.\n\n"
            "## Handoff Notes\nContinue.\n",
        )

        init_cmd = [
            sys.executable,
            str(HARNESS_LEDGER),
            "init",
            "--from",
            str(requirements),
            "--ledger",
            str(ledger_path),
        ]
        code, out, err = run(init_cmd)
        require(code == 0, f"ledger init should succeed: {err or out}")
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        require(ledger["schema_version"] == 1, "ledger schema version should be 1")
        require(len(ledger["entries"]) == 2, "ledger should derive both acceptance criteria")
        require(all(entry["passes"] is False for entry in ledger["entries"]), "new ledger entries must start false")
        require(ledger["entries"][0]["steps"] == ["run focused gate"], "ledger should preserve criterion steps")
        require(len(ledger["content_sha256"]) == 64, "ledger should include a sha256 content hash")

        before = ledger_path.read_bytes()
        before_mtime = ledger_path.stat().st_mtime_ns
        code, out, err = run(init_cmd)
        require(code == 0, f"idempotent ledger init should succeed: {err or out}")
        require(ledger_path.read_bytes() == before, "idempotent init must not rewrite ledger content")
        require(ledger_path.stat().st_mtime_ns == before_mtime, "idempotent init must be a no-op")

        incomplete_pass = [
            sys.executable,
            str(HARNESS_LEDGER),
            "pass",
            "--ledger",
            str(ledger_path),
            "--id",
            "AC001",
            "--verification-command",
            "python3 focused_test.py",
        ]
        code, out, err = run(incomplete_pass)
        require(code != 0, "ledger pass without four verification fields must fail")
        require(ledger_path.read_bytes() == before, "failed pass must not partially write the ledger")

        complete_pass = incomplete_pass + [
            "--exit-code",
            "0",
            "--key-output",
            "focused gate passed",
            "--timestamp",
            "2026-08-02T21:00:00-04:00",
        ]
        code, out, err = run(complete_pass)
        require(code == 0, f"ledger pass with complete receipt should succeed: {err or out}")
        passed = json.loads(ledger_path.read_text(encoding="utf-8"))
        require(passed["entries"][0]["passes"] is True, "pass should flip exactly the requested entry")
        require(passed["entries"][1]["passes"] is False, "pass must not flip another entry")
        require(
            set(passed["entries"][0]["verification"]) == {"command", "exit_code", "key_output", "timestamp"},
            "passed entry should retain all four verification fields",
        )

        verify_cmd = [sys.executable, str(HARNESS_LEDGER), "verify", "--ledger", str(ledger_path)]
        code, out, err = run(verify_cmd)
        require(code == 0, f"untampered ledger should verify: {err or out}")

        tampered = json.loads(ledger_path.read_text(encoding="utf-8"))
        tampered["entries"][0]["description"] = "Tampered behavior"
        write(ledger_path, json.dumps(tampered, indent=2) + "\n")
        code, out, err = run(verify_cmd)
        require(code != 0 and "content hash mismatch" in (err or out), "body edits must fail hash verification")

        write(ledger_path, json.dumps(passed, indent=2) + "\n")
        added = json.loads(ledger_path.read_text(encoding="utf-8"))
        added["entries"].append(
            {"id": "AC003", "description": "Injected", "steps": [], "passes": False, "verification": None}
        )
        write(ledger_path, json.dumps(added, indent=2) + "\n")
        code, out, err = run(verify_cmd)
        require(code != 0 and "content hash mismatch" in (err or out), "entry additions must fail hash verification")

    print("[PASS] harness ledger contract")


def test_harness_eval_tier1():
    fixtures = ROOT / "docs" / "evals"
    tier1_cmd = [
        sys.executable,
        str(HARNESS_EVAL),
        "tier1",
        "--fixtures",
        str(fixtures),
        "--recover-script",
        str(HARNESS_RECOVER),
    ]
    code, out, err = run(tier1_cmd)
    require(code == 0, f"harness tier-1 evals should pass: {err or out}")
    receipts = [json.loads(line) for line in out.splitlines() if line.strip()]
    require([receipt["eval"] for receipt in receipts] == ["recovery", "handoff_lint"],
            "tier-1 should run recovery then handoff lint")
    for receipt in receipts:
        require(receipt["status"] == "PASS", f"tier-1 eval should pass: {receipt}")
        require(set(receipt) == {"eval", "status", "command", "exit_code", "key_output", "timestamp"},
                "each eval receipt should expose exactly the verification fields plus eval/status")
        require(receipt["exit_code"] == 0, "passing eval receipt should carry exit_code 0")
        require(receipt["command"] and receipt["key_output"], "eval receipt command/output must be non-empty")
        require(dt.datetime.fromisoformat(receipt["timestamp"].replace("Z", "+00:00")),
                "eval receipt timestamp should be ISO-8601")

    valid_handoff = fixtures / "handoff-valid.md"
    invalid_handoff = fixtures / "handoff-missing-verification.md"
    lint_base = [sys.executable, str(HARNESS_EVAL), "handoff-lint", "--path"]
    code, out, err = run(lint_base + [str(valid_handoff)])
    require(code == 0 and json.loads(out)["status"] == "PASS", "complete handoff fixture should lint PASS")
    code, out, err = run(lint_base + [str(invalid_handoff)])
    require(code != 0 and json.loads(out)["status"] == "FAIL", "incomplete handoff fixture should lint FAIL")
    require("verification" in json.loads(out)["key_output"], "handoff lint should name missing verification")

    source = HARNESS_EVAL.read_text(encoding="utf-8")
    tier1_body = source[source.index("def command_tier1"):source.index("def command_tier2")]
    require("transition_script" not in tier1_body and "probe_script" not in tier1_body,
            "tier-1 command must retain zero compaction infra dependency")
    print("[PASS] harness eval tier1")


def test_harness_eval_tier2():
    fixtures = ROOT / "docs" / "evals"
    scanner = ROOT / "codex" / "skills" / "codex-fluent" / "scripts" / "report_active_sessions.py"
    command = [
        sys.executable,
        str(HARNESS_EVAL),
        "tier2",
        "--fixtures",
        str(fixtures),
        "--transition-script",
        str(HARNESS_TRANSITION),
        "--probe-script",
        str(COMPACTION_PROBE),
        "--scanner-script",
        str(scanner),
    ]
    code, out, err = run(command)
    require(code == 0, f"harness tier-2 evals should pass: {err or out}")
    receipts = [json.loads(line) for line in out.splitlines() if line.strip()]
    require([item["eval"] for item in receipts] == ["transition_idempotency", "probe_agreement"],
            "tier-2 should run transition idempotency then probe agreement")
    for item in receipts:
        require(item["status"] == "PASS", f"tier-2 eval should pass: {item}")
        require(set(item) == {"eval", "status", "command", "exit_code", "key_output", "timestamp"},
                "tier-2 receipts should expose the exact verification receipt shape")
        require(item["exit_code"] == 0 and item["command"] and item["key_output"],
                "tier-2 PASS receipts require complete evidence")
        require(dt.datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00")),
                "tier-2 receipt timestamp should be ISO-8601")
    require("single successor" in receipts[0]["key_output"],
            "idempotency receipt should assert a single successor")
    require("ordinal=2" in receipts[1]["key_output"],
            "agreement receipt should report the matching ordinal")
    print("[PASS] harness eval tier2")


def test_harness_recovery_smoke():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        codex_home = tmp_path / ".codex"
        repo.mkdir(parents=True)
        code, out, err = run(["git", "init", str(repo)])
        require(code == 0, f"temp git init failed: {err or out}")
        write(repo / "docs" / "repo-index.md", "# Repo Index\n\n## Verification\n- `python3 test_runner.py`\n")
        write(
            repo / "docs" / "harness-state.md",
            "# Harness State\n\n"
            "## Current Snapshot\n"
            "- phase: validation\n"
            "- blocked_sources: none\n"
            "- next_safe_task: run recovery smoke\n"
            "- latest_verification: pending\n\n"
            "## State Log\n",
        )
        write(repo / "dirty.txt", "dirty\n")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_RECOVER),
                "--repo-root",
                str(repo),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
                "--json",
            ]
        )
        require(code == 0, f"empty-evidence recovery should succeed: {err or out}")
        empty_payload = json.loads(out)
        require(empty_payload["phase"] == "validation", "recovery should parse current phase")
        require(empty_payload["dirty_status"] == "dirty", "recovery should report dirty repo")
        require(empty_payload["evidence_status"] == "empty", "empty evidence should be explicit")
        require(empty_payload["next_safe_task"] == "run recovery smoke", "recovery should parse next safe task")
        require(empty_payload["latest_verification"] == {}, "empty evidence should not invent latest verification")
        require(
            empty_payload["conversion_health"]["status"] == "insufficient_evidence",
            "empty recovery evidence should report insufficient conversion evidence",
        )
        require(
            empty_payload["task_demand"] == {"estimated_level": "unknown", "S_state": "unknown"},
            "recovery without a validated requirements artifact should expose unknown task demand",
        )

        def recovery_requirements(level: str, state: str) -> str:
            return (
                "# Recovery Requirements\n\n"
                "## Goal\nRecover task demand.\n\n"
                "## Audience\n- Codex\n\n"
                "## Scope\n- Recovery payload.\n\n"
                "## Non-Goals\n- Policy.\n\n"
                "## Constraints\n- Pipe only.\n\n"
                "## Task Demand (D_task)\n"
                f"- estimated_level: {level}\n"
                "- L (reasoning/action steps): bounded local steps\n"
                "- H_tool (tool-selection ambiguity): low\n"
                f"- S_state (cross-module state tracking): {state}\n"
                "- N_obs (observation/external noise): low\n\n"
                "## Source Of Truth\n- Contract.\n\n"
                "## Acceptance Criteria\n- [ ] Payload exposed.\n\n"
                "## Verification Gate\n- `python3 test_runner.py`\n\n"
                "## Risks\n- Invalid artifacts.\n\n"
                "## Handoff Notes\n- Continue locally.\n"
            )

        plans_dir = repo / "docs" / "plans"
        old_requirements = plans_dir / "old-requirements.md"
        latest_requirements = plans_dir / "latest-requirements.md"
        invalid_requirements = plans_dir / "invalid-newer-requirements.md"
        write(old_requirements, recovery_requirements("low", "old state"))
        write(latest_requirements, recovery_requirements("high", "latest validated state"))
        write(invalid_requirements, "# Invalid newer artifact\n")
        os.utime(old_requirements, (100, 100))
        os.utime(latest_requirements, (200, 200))
        os.utime(invalid_requirements, (300, 300))

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_RECOVER),
                "--repo-root",
                str(repo),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
                "--json",
            ]
        )
        require(code == 0, f"task-demand recovery should succeed: {err or out}")
        demand_payload = json.loads(out)
        require(
            demand_payload["task_demand"]
            == {"estimated_level": "high", "S_state": "latest validated state"},
            "recovery should skip newer invalid requirements and expose the latest validated task demand",
        )

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_EVIDENCE),
                "append",
                "--codex-home",
                str(codex_home),
                "--event-type",
                "tool_call",
                "--phase",
                "development",
                "--cwd",
                str(repo),
                "--tool-name",
                "exec_command",
                "--command",
                "pwd",
            ]
        )
        require(code == 0, f"tool-call evidence append failed: {err or out}")
        evidence_file = Path(out)
        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_RECOVER),
                "--repo-root",
                str(repo),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
                "--json",
            ]
        )
        require(code == 0, f"tool-call-only recovery should succeed: {err or out}")
        tool_only_payload = json.loads(out)
        require(tool_only_payload["evidence_status"] == "present", "tool-call evidence should mark evidence present")
        require(tool_only_payload["latest_verification"] == {}, "tool-call evidence should not masquerade as verification")
        require(
            tool_only_payload["conversion_health"]["status"] == "insufficient_evidence",
            "single tool-call recovery should still be insufficient evidence",
        )

        for _ in range(5):
            code, out, err = run(
                [
                    sys.executable,
                    str(HARNESS_EVIDENCE),
                    "append",
                    "--codex-home",
                    str(codex_home),
                    "--event-type",
                    "tool_call",
                    "--phase",
                    "development",
                    "--cwd",
                    str(repo),
                    "--tool-name",
                    "exec_command",
                    "--command",
                    "pytest -q",
                ]
            )
            require(code == 0, f"repeated tool-call evidence append failed: {err or out}")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_RECOVER),
                "--repo-root",
                str(repo),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
                "--json",
            ]
        )
        require(code == 0, f"stalled recovery should succeed: {err or out}")
        stalled_payload = json.loads(out)
        require(stalled_payload["conversion_health"]["status"] == "stalled", "repeated tool calls should report stalled")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_EVIDENCE),
                "append",
                "--codex-home",
                str(codex_home),
                "--event-type",
                "verification_result",
                "--phase",
                "validation",
                "--cwd",
                str(repo),
                "--command",
                "python3 test_runner.py",
                "--exit-code",
                "0",
                "--key-output",
                "[PASS] recovery smoke",
            ]
        )
        require(code == 0, f"recovery evidence append failed: {err or out}")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_EVIDENCE),
                "append",
                "--codex-home",
                str(codex_home),
                "--event-type",
                "checkpoint",
                "--phase",
                "handoff",
                "--cwd",
                str(repo),
                "--message",
                "decision checkpoint",
            ]
        )
        require(code == 0, f"decision checkpoint append failed: {err or out}")
        legacy_event = {
            "schema_version": 1,
            "timestamp": "2000-01-01T00:00:00+00:00",
            "event_type": "handoff",
            "cwd": str(repo),
            "phase": "handoff",
            "message": "legacy handoff without evidence kind",
        }
        with evidence_file.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(legacy_event, ensure_ascii=False, sort_keys=True) + "\n")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_RECOVER),
                "--repo-root",
                str(repo),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
                "--json",
            ]
        )
        require(code == 0, f"recovery with evidence should succeed: {err or out}")
        payload = json.loads(out)
        require(payload["evidence_status"] == "present", "evidence status should be present")
        require(payload["latest_verification"]["command"] == "python3 test_runner.py", "latest verification command should be reported")
        require(payload["evidence_kind_counts"]["routine"] >= 1, "recovery should count routine evidence")
        require(payload["evidence_kind_counts"]["decision"] >= 1, "recovery should count decision evidence")
        require(payload["evidence_kind_counts"]["unknown"] >= 1, "recovery should count legacy unknown evidence")
        require(
            payload["latest_decision_evidence"]["event_type"] == "checkpoint",
            "recovery should surface the latest decision evidence",
        )
        require(
            payload["conversion_health"]["status"] in {"healthy", "watch"},
            "verification evidence should recover from stalled status",
        )

        with evidence_file.open("a", encoding="utf-8") as handle:
            handle.write("{bad json\n")
        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_RECOVER),
                "--repo-root",
                str(repo),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
                "--json",
            ]
        )
        require(code == 0, f"malformed recovery should succeed: {err or out}")
        malformed_payload = json.loads(out)
        require(
            "malformed_evidence_present" in malformed_payload["conversion_health"]["low_conversion_signals"],
            "malformed recovery should surface conversion signal",
        )
        require(
            malformed_payload["conversion_health"]["status"] in {"watch", "stalled"},
            "malformed recovery should be at least watch unless already stalled",
        )

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_RECOVER),
                "--repo-root",
                str(repo),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
            ]
        )
        require(code == 0, f"markdown recovery should succeed: {err or out}")
        require("conversion_health:" in out, "markdown recovery should include conversion health")

        code, out, err = run(["git", "add", "docs", "dirty.txt"], cwd=repo)
        require(code == 0, f"boundary fixture git add failed: {err or out}")
        code, out, err = run(["git", "commit", "-m", "boundary fixture"], cwd=repo)
        if code != 0:
            code, out, err = run(
                [
                    "git",
                    "-c",
                    "user.name=Harness Test",
                    "-c",
                    "user.email=harness-test@example.invalid",
                    "commit",
                    "-m",
                    "boundary fixture",
                ],
                cwd=repo,
            )
        require(code == 0, f"boundary fixture git commit failed: {err or out}")

        empty_boundary_home = tmp_path / "empty-boundary-home"
        boundary_cmd = [
            sys.executable,
            str(HARNESS_RECOVER),
            "--repo-root",
            str(repo),
            "--evidence-dir",
            str(empty_boundary_home / "harness" / "evidence"),
            "--boundary",
            "--json",
        ]
        code, out, err = run(boundary_cmd)
        require(code == 0, f"boundary recovery without evidence should succeed: {err or out}")
        no_evidence_boundary = json.loads(out)
        require(no_evidence_boundary["boundary_verdict"] == "unknown",
                "boundary without verification evidence must be unknown")

        boundary_home = tmp_path / "boundary-home"
        stale_timestamp = "2000-01-01T00:00:00+00:00"
        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_EVIDENCE),
                "append",
                "--codex-home",
                str(boundary_home),
                "--event-type",
                "verification_result",
                "--phase",
                "validation",
                "--cwd",
                str(repo),
                "--command",
                "python3 test_runner.py",
                "--exit-code",
                "0",
                "--key-output",
                "[PASS] stale boundary fixture",
                "--timestamp",
                stale_timestamp,
            ]
        )
        require(code == 0, f"stale boundary evidence append failed: {err or out}")
        stale_boundary_cmd = [
            sys.executable,
            str(HARNESS_RECOVER),
            "--repo-root",
            str(repo),
            "--evidence-dir",
            str(boundary_home / "harness" / "evidence"),
            "--boundary",
            "--max-verification-age",
            "24",
            "--json",
        ]
        code, out, err = run(stale_boundary_cmd)
        require(code == 0, f"stale boundary recovery should succeed: {err or out}")
        stale_boundary = json.loads(out)
        require(stale_boundary["boundary_verdict"] == "unknown",
                "stale verification evidence must produce unknown boundary")

        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_EVIDENCE),
                "append",
                "--codex-home",
                str(boundary_home),
                "--event-type",
                "verification_result",
                "--phase",
                "validation",
                "--cwd",
                str(repo),
                "--command",
                "python3 test_runner.py",
                "--exit-code",
                "0",
                "--key-output",
                "[PASS] fresh boundary fixture",
            ]
        )
        require(code == 0, f"fresh boundary evidence append failed: {err or out}")
        code, out, err = run(stale_boundary_cmd)
        require(code == 0, f"safe boundary recovery should succeed: {err or out}")
        safe_boundary = json.loads(out)
        require(safe_boundary["boundary_verdict"] == "safe", "clean repo with fresh green evidence must be safe")
        require("verification_is_fresh" in safe_boundary["boundary_reason"],
                "safe boundary should explain evidence freshness")

        write(repo / "dirty-after-boundary.txt", "dirty\n")
        code, out, err = run(stale_boundary_cmd)
        require(code == 0, f"dirty boundary recovery should succeed: {err or out}")
        dirty_boundary = json.loads(out)
        require(dirty_boundary["boundary_verdict"] == "unsafe", "dirty repo boundary must be unsafe")
        require("dirty_worktree" in dirty_boundary["boundary_reason"],
                "unsafe boundary should identify the dirty worktree")

        missing_state_repo = tmp_path / "missing-state"
        missing_state_repo.mkdir()
        write(missing_state_repo / "docs" / "repo-index.md", "# Repo Index\n")
        code, out, err = run(
            [
                sys.executable,
                str(HARNESS_RECOVER),
                "--repo-root",
                str(missing_state_repo),
                "--evidence-dir",
                str(codex_home / "harness" / "evidence"),
            ]
        )
        require(code != 0 and "missing state" in err, "missing harness state should fail")

    print("[PASS] harness recovery smoke")


def test_harness_status_compatibility():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        codex_home = tmp_path / ".codex"
        runtime_dir = codex_home / "runtime"
        repo.mkdir(parents=True)
        runtime_dir.mkdir(parents=True)
        code, out, err = run(["git", "init", str(repo)])
        require(code == 0, f"temp git init failed: {err or out}")
        write(repo / "docs" / "repo-index.md", "# Repo Index\n")
        write(
            repo / "docs" / "harness-state.md",
            "# Harness State\n\n"
            "- phase: validation\n"
            "- blocked_sources: none\n"
            "- next_safe_task: verify unified status\n"
            "- latest_verification: pending\n",
        )
        write(codex_home / "config.toml", 'sandbox_mode = "workspace-write"\napproval_policy = "never"\n[features]\nhooks = true\n' + MANAGED_HOOK_TABLES_FIXTURE)
        write(runtime_dir / "tool-policy.json", (ROOT / "codex" / "runtime" / "tool-policy.json").read_text(encoding="utf-8"))
        write(runtime_dir / "evidence.schema.json", (ROOT / "codex" / "runtime" / "evidence.schema.json").read_text(encoding="utf-8"))
        write(runtime_dir / "evidence" / "decision-evidence.schema.json", (ROOT / "codex" / "runtime" / "evidence" / "decision-evidence.schema.json").read_text(encoding="utf-8"))
        write(runtime_dir / "evidence" / "routine-gate-receipt.schema.json", (ROOT / "codex" / "runtime" / "evidence" / "routine-gate-receipt.schema.json").read_text(encoding="utf-8"))

        recover_args = ["--repo-root", str(repo), "--evidence-dir", str(codex_home / "harness" / "evidence"), "--json"]
        code, legacy_recover, err = run([sys.executable, str(HARNESS_RECOVER), *recover_args])
        require(code == 0, f"legacy recover fixture failed: {err or legacy_recover}")
        code, unified_recover, err = run([sys.executable, str(HARNESS_STATUS), "status", *recover_args])
        require(code == 0, f"unified recover fixture failed: {err or unified_recover}")
        require(json.loads(unified_recover) == json.loads(legacy_recover), "status JSON must equal legacy recovery JSON")

        runtime_args = ["--codex-home", str(codex_home), "--json"]
        code, legacy_runtime, err = run([sys.executable, str(HARNESS_ENV_PROBE), *runtime_args])
        require(code == 0, f"legacy runtime fixture failed: {err or legacy_runtime}")
        code, unified_runtime, err = run([sys.executable, str(HARNESS_STATUS), "status", "--runtime", *runtime_args])
        require(code == 0, f"unified runtime fixture failed: {err or unified_runtime}")
        require(json.loads(unified_runtime) == json.loads(legacy_runtime), "status --runtime JSON must equal legacy env JSON")

        evidence_args = ["--evidence-dir", str(codex_home / "harness" / "evidence"), "--cwd", str(repo), "--limit", "5", "--json"]
        code, legacy_evidence, err = run([sys.executable, str(HARNESS_REPORT), *evidence_args])
        require(code == 0, f"legacy evidence fixture failed: {err or legacy_evidence}")
        code, unified_evidence, err = run([sys.executable, str(HARNESS_STATUS), "status", "--evidence", *evidence_args])
        require(code == 0, f"unified evidence fixture failed: {err or unified_evidence}")
        require(json.loads(unified_evidence) == json.loads(legacy_evidence), "status --evidence JSON must equal legacy report JSON")

        code, out, err = run([sys.executable, str(HARNESS_STATUS), "status", "--runtime", "--evidence"])
        require(code != 0, "status runtime and evidence modes must be mutually exclusive")

        for mode, legacy in (([], HARNESS_RECOVER), (["--runtime"], HARNESS_ENV_PROBE), (["--evidence"], HARNESS_REPORT)):
            code, legacy_help, err = run([sys.executable, str(legacy), "--help"])
            require(code == 0, f"legacy help failed: {err or legacy_help}")
            code, unified_help, err = run([sys.executable, str(HARNESS_STATUS), "status", *mode, "--help"])
            require(code == 0, f"unified mode help failed: {err or unified_help}")
            require(
                unified_help.split("\n\n", 1)[1] == legacy_help.split("\n\n", 1)[1],
                f"status mode {mode} must forward legacy --help content",
            )

    print("[PASS] harness unified status compatibility")


def test_harness_env_probe():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        codex_home = tmp_path / ".codex"
        runtime_dir = codex_home / "runtime"
        runtime_dir.mkdir(parents=True)

        def write_runtime_schemas(target_runtime: Path) -> None:
            write(
                target_runtime / "evidence.schema.json",
                (ROOT / "codex" / "runtime" / "evidence.schema.json").read_text(encoding="utf-8"),
            )
            write(
                target_runtime / "evidence" / "decision-evidence.schema.json",
                (ROOT / "codex" / "runtime" / "evidence" / "decision-evidence.schema.json").read_text(encoding="utf-8"),
            )
            write(
                target_runtime / "evidence" / "routine-gate-receipt.schema.json",
                (ROOT / "codex" / "runtime" / "evidence" / "routine-gate-receipt.schema.json").read_text(encoding="utf-8"),
            )

        write(
            codex_home / "config.toml",
            'model = "gpt-5.4"\n'
            'sandbox_mode = "workspace-write"\n'
            'approval_policy = "on-request"\n\n'
            "[features]\n"
            "hooks = true\n" + MANAGED_HOOK_TABLES_FIXTURE,
        )
        write(runtime_dir / "tool-policy.json", (ROOT / "codex" / "runtime" / "tool-policy.json").read_text(encoding="utf-8"))
        write_runtime_schemas(runtime_dir)

        code, out, err = run([sys.executable, str(HARNESS_ENV_PROBE), "--codex-home", str(codex_home), "--json"])
        require(code == 0, f"env probe should pass: {err or out}")
        payload = json.loads(out)
        require(payload["config"]["observable"] is True, "sandbox config should be observable when fields exist")
        require(payload["config"]["sandbox_mode"] == "workspace-write", "sandbox_mode should be reported")
        require(payload["hooks"]["enabled"] is True, "hooks should be reported enabled")
        require(payload["runtime"]["policy_phases_present"] is True, "policy phases should be present")
        require(payload["runtime"]["decision_evidence_schema"] is True, "decision evidence schema should be reported")
        require(payload["runtime"]["routine_gate_receipt_schema"] is True, "routine gate receipt schema should be reported")

        no_sandbox_home = tmp_path / ".codex-no-sandbox"
        no_sandbox_runtime = no_sandbox_home / "runtime"
        no_sandbox_runtime.mkdir(parents=True)
        write(no_sandbox_home / "config.toml", 'model = "gpt-5.4"\n[features]\nhooks = true\n' + MANAGED_HOOK_TABLES_FIXTURE)
        write(no_sandbox_runtime / "tool-policy.json", (ROOT / "codex" / "runtime" / "tool-policy.json").read_text(encoding="utf-8"))
        write_runtime_schemas(no_sandbox_runtime)
        code, out, err = run([sys.executable, str(HARNESS_ENV_PROBE), "--codex-home", str(no_sandbox_home), "--json"])
        require(code == 0, f"env probe without sandbox fields should still pass: {err or out}")
        payload = json.loads(out)
        require(payload["config"]["observable"] is False, "missing sandbox fields should be explicit")
        require("not declared" in payload["config"]["observable_reason"], "missing sandbox reason should be clear")

        missing_runtime_home = tmp_path / ".codex-missing-runtime"
        write(missing_runtime_home / "config.toml", 'sandbox_mode = "workspace-write"\napproval_policy = "on-request"\n')
        write(missing_runtime_home / "runtime" / "tool-policy.json", "{}")
        code, out, err = run([sys.executable, str(HARNESS_ENV_PROBE), "--codex-home", str(missing_runtime_home), "--json"])
        require(code != 0 and "evidence.schema.json" in err, "missing runtime file should fail")

    print("[PASS] harness env probe")


def test_verify_missing_codex_reports_failures_without_early_exit():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        codex_home = tmp_path / ".codex"
        claude_home = tmp_path / ".claude"
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        for tool in ["rg", "git", "node", "npm", "npx", "go"]:
            os.symlink(require_tool_or_skip(tool), bin_dir / tool)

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
        require(code == 0, f"codex sync should succeed before missing-codex verify test: {err or out}")
        code, out, err = run(
            [
                str(SYNC_CLAUDE),
                "--repo-root",
                str(ROOT),
                "--claude-home",
                str(claude_home),
            ]
        )
        require(code == 0, f"claude sync should succeed before missing-codex verify test: {err or out}")

        env = os.environ.copy()
        env["PATH"] = f"{bin_dir}:/usr/bin:/bin:/usr/sbin:/sbin"
        env["CODEX_CLI_DISABLE_DEFAULTS"] = "1"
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
                "--skip-check",
                "codex_superpowers_git",
                "--skip-check",
                "codex_superpowers_commit",
            ],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        text = f"{proc.stdout}\n{proc.stderr}"
        require(proc.returncode != 0, "verify should fail when codex CLI is unavailable and not skipped")
        require("FAIL:cmd_codex" in text, "verify should report missing codex as a named check failure")
        require("FAIL:codex_version" in text, "verify should report codex version as unavailable without early exit")
        require("codex: command not found" not in text, "verify should not leak shell command-not-found from direct codex call")
        require("Verification failed with" in text, "verify should still print its normal failure summary")

    print("[PASS] verify missing codex reports failures without early exit")


def test_manage_agents_scan_backup_generate_restore():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        workspace_root = tmp_path / "workspace"
        workspace_root.mkdir(parents=True, exist_ok=True)
        backup_root = workspace_root / ".agents-backups"
        control_root = tmp_path / "control"
        codex_source = control_root / "codex" / "AGENTS.md"
        codex_runtime = tmp_path / ".codex" / "AGENTS.md"
        codex_runtime.parent.mkdir(parents=True, exist_ok=True)
        write(
            codex_source,
            "# Codex Global\n\n## Purpose\n- 通用规则。\n\n## Verification Gate\n- `command`\n- `exit_code`\n- `key_output`\n- `timestamp`\n\n## Remote Operations\n- 远程操作前读取 `~/.codex/remote-access.md`。\n\n## Layering\n- Codex level\n\n## Repo AGENTS Expectations\n- repo-specific\n",
        )
        codex_runtime.write_text("# old runtime\n", encoding="utf-8")
        write(control_root / "codex" / "remote-access.md", "# Remote Access Policy\n")
        write(control_root / "codex" / "remote-hosts.md", "# Remote Hosts Registry\n")
        write(codex_runtime.parent / "remote-access.md", "# old remote access\n")
        write(codex_runtime.parent / "remote-hosts.md", "# old remote hosts\n")

        repo_python = make_git_repo(workspace_root / "repo-python")
        write(repo_python / "README.md", "# Repo Python\n\nA Python service.\n")
        write(repo_python / "pyproject.toml", "[project]\nname = 'repo-python'\n")
        (repo_python / "src").mkdir(parents=True, exist_ok=True)
        (repo_python / "tests").mkdir(parents=True, exist_ok=True)

        repo_node = make_git_repo(workspace_root / "repo-node")
        write(repo_node / "README.md", "# Repo Node\n\nA web app.\n")
        write(
            repo_node / "package.json",
            json.dumps(
                {
                    "name": "repo-node",
                    "scripts": {"dev": "next dev", "build": "next build", "test": "vitest run"},
                }
            ),
        )
        local_agents = repo_node / "services" / "api" / "AGENTS.md"
        write(local_agents, "# Local API Rules\n")
        write(
            repo_node / ".runtime-backups" / "snapshot" / "AGENTS.md",
            "# Backup Only\n",
        )

        session_worktree = make_git_repo(
            workspace_root / "symphony-worktree-session-test"
        )
        write(session_worktree / "elixir" / "AGENTS.md", "# Session Rules\n")

        os.symlink(repo_node, workspace_root / "repo-node-alias")

        code, out, err = run_manage_agents(
            "scan",
            "--workspace-root",
            str(workspace_root),
            "--backup-root",
            str(backup_root),
            "--codex-source",
            str(codex_source),
            "--codex-runtime",
            str(codex_runtime),
        )
        require(code == 0, f"scan failed: {err or out}")
        scan_payload = json.loads(out)
        require(len(scan_payload["repos"]) == 2, f"expected 2 deduped repos, got {len(scan_payload['repos'])}")
        require(
            any(repo["path"].endswith("repo-node") and repo["local_agents"] for repo in scan_payload["repos"]),
            "repo-node local AGENTS should be discovered",
        )
        node_payload = next(
            repo for repo in scan_payload["repos"] if repo["path"].endswith("repo-node")
        )
        require(
            node_payload["local_agents"] == [str(local_agents)],
            "runtime backups should not be treated as local AGENTS",
        )
        require(
            not any("symphony-worktree-session-" in repo["path"] for repo in scan_payload["repos"]),
            "temporary Symphony session worktrees should be skipped",
        )

        backup_id = "test-backup"
        code, out, err = run_manage_agents(
            "backup",
            "--workspace-root",
            str(workspace_root),
            "--backup-root",
            str(backup_root),
            "--codex-source",
            str(codex_source),
            "--codex-runtime",
            str(codex_runtime),
            "--backup-id",
            backup_id,
        )
        require(code == 0, f"backup failed: {err or out}")
        backup_payload = json.loads(out)
        require(backup_payload["backup_id"] == backup_id, "backup id mismatch")
        manifest_path = backup_root / backup_id / "manifest.json"
        require(manifest_path.exists(), "backup manifest should exist")
        report_path = backup_root / backup_id / "report.md"
        require(report_path.exists(), "backup report should exist")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        require(
            any(entry["level"] == "codex_runtime" for entry in manifest["entries"]),
            "manifest should include codex runtime entry",
        )
        require(
            any(entry["original_path"] == str(local_agents) for entry in manifest["entries"]),
            "manifest should include local AGENTS entry",
        )
        require(
            any(
                entry["level"] == "repo_root"
                and entry["original_path"] == str(repo_python / "AGENTS.md")
                and not entry["existed_before"]
                and entry["restore_action"] == "delete"
                for entry in manifest["entries"]
            ),
            "missing root AGENTS should be tracked for delete-on-restore",
        )

        code, out, err = run_manage_agents(
            "backup",
            "--workspace-root",
            str(workspace_root),
            "--backup-root",
            str(backup_root),
            "--codex-source",
            str(codex_source),
            "--codex-runtime",
            str(codex_runtime),
            "--backup-id",
            backup_id,
        )
        require(code != 0, "backup should fail when backup_id already exists")

        code, out, err = run_manage_agents(
            "generate",
            "--workspace-root",
            str(workspace_root),
            "--backup-root",
            str(backup_root),
            "--codex-source",
            str(codex_source),
            "--codex-runtime",
            str(codex_runtime),
            "--backup-id",
            backup_id,
        )
        require(code == 0, f"generate failed: {err or out}")
        require((repo_python / "AGENTS.md").exists(), "repo-python root AGENTS should be generated")
        require((repo_node / "AGENTS.md").exists(), "repo-node root AGENTS should be generated")
        require((repo_node / "services" / "api" / "AGENTS.md").read_text(encoding="utf-8") == "# Local API Rules\n", "local AGENTS should remain untouched")
        require(
            codex_runtime.read_text(encoding="utf-8") == codex_source.read_text(encoding="utf-8"),
            "codex runtime should match codex source after generate",
        )
        require(list(codex_runtime.parent.glob("AGENTS.md.backup.*")), "generate should back up existing codex runtime AGENTS")
        report_text = report_path.read_text(encoding="utf-8")
        require("## Entries" in report_text and "## Generation Actions" in report_text, "report should retain backup entries and generation actions")

        code, out, err = run_manage_agents(
            "verify",
            "--workspace-root",
            str(workspace_root),
            "--backup-root",
            str(backup_root),
            "--codex-source",
            str(codex_source),
            "--codex-runtime",
            str(codex_runtime),
        )
        require(code == 0, f"verify failed: {err or out}")

        write(
            repo_python / "AGENTS.md",
            (repo_python / "AGENTS.md").read_text(encoding="utf-8").replace("README.md", "MISSING.md"),
        )
        write(
            repo_node / "AGENTS.md",
            (repo_node / "AGENTS.md").read_text(encoding="utf-8").replace("npm run test", "npm run lint"),
        )
        code, out, err = run_manage_agents(
            "verify",
            "--workspace-root",
            str(workspace_root),
            "--backup-root",
            str(backup_root),
            "--codex-source",
            str(codex_source),
            "--codex-runtime",
            str(codex_runtime),
        )
        require(code != 0, "verify should fail for invalid generated path or command references")
        require("MISSING.md" in out and "npm run lint" in out, "verify should explain invalid path and command source")

        code, out, err = run_manage_agents(
            "generate",
            "--workspace-root",
            str(workspace_root),
            "--backup-root",
            str(backup_root),
            "--codex-source",
            str(codex_source),
            "--codex-runtime",
            str(codex_runtime),
            "--backup-id",
            backup_id,
        )
        require(code == 0, f"regenerate failed: {err or out}")

        code, out, err = run_manage_agents(
            "restore",
            "--backup-root",
            str(backup_root),
            "--backup-id",
            backup_id,
        )
        require(code == 0, f"restore failed: {err or out}")
        require(not (repo_python / "AGENTS.md").exists(), "repo-python AGENTS should be removed on restore")
        require(not (repo_node / "AGENTS.md").exists(), "repo-node AGENTS should be removed on restore")
        require(codex_runtime.read_text(encoding="utf-8") == "# old runtime\n", "codex runtime should be restored")

    print("[PASS] manage_agents scan/backup/generate/restore")


def test_codex_fluent_active_session_report():
    script = ROOT / "codex" / "skills" / "codex-fluent" / "scripts" / "report_active_sessions.py"
    counter = ROOT / "codex" / "hooks" / "compaction_counter.py"
    require(script.exists(), "codex-fluent active-session scanner missing")
    require(counter.exists(), "shared compaction counter missing")
    scanner_source = script.read_text(encoding="utf-8")
    require("from compaction_counter import compaction_event_increment" in scanner_source,
            "active-session scanner should import the shared compaction counter")
    require('event_type == "compacted"' not in scanner_source,
            "active-session scanner must not keep a second compaction classifier")
    with tempfile.TemporaryDirectory() as tmp:
        codex_home = Path(tmp) / ".codex"
        sessions = codex_home / "sessions" / "2026" / "05" / "01"
        sessions.mkdir(parents=True)
        index = codex_home / "session_index.jsonl"
        now = dt.datetime(2026, 7, 10, tzinfo=dt.timezone.utc)

        old = "2026-05-01T00:00:00Z"
        recent = "2026-07-09T00:00:00Z"
        rows = [
            {"timestamp": old, "type": "session_meta", "payload": {
                "id": "thread-large", "timestamp": old, "cwd": "/work/display-only"}},
            {"timestamp": old, "type": "compacted", "payload": {}},
        ]
        large = sessions / "rollout-thread-large.jsonl"
        large.write_text(
            json.dumps(rows[0], separators=(",", ":")) + "\n"
            + json.dumps(rows[1], indent=None) + "\n"
            + json.dumps({"type": "event_msg", "payload": {
                "message": "embedded only: \\\"type\\\":\\\"compacted\\\""}}) + "\n"
            + json.dumps({"type": "event_msg", "payload": {"type": "compacted"}}) + "\n"
            + json.dumps({"type": "compacted", "payload": {"pad": "x" * 4000}}) + "\n",
            encoding="utf-8",
        )
        tie_a = sessions / "rollout-thread-a.jsonl"
        tie_b = sessions / "rollout-thread-b.jsonl"
        for path, thread_id in ((tie_a, "thread-a"), (tie_b, "thread-b")):
            path.write_text(json.dumps({"timestamp": old, "type": "session_meta", "payload": {
                "id": thread_id, "timestamp": old, "cwd": "/work/not-a-repo"}}) + "\n", encoding="utf-8")
        tie_b.write_bytes(tie_b.read_bytes().ljust(tie_a.stat().st_size, b" "))
        (sessions / "rollout-recent.jsonl").write_text(json.dumps({
            "timestamp": recent, "type": "session_meta", "payload": {
                "id": "thread-recent", "timestamp": recent, "cwd": "/work/recent"}}) + "\n", encoding="utf-8")
        (sessions / "rollout-agent.jsonl").write_text(json.dumps({
            "timestamp": old, "type": "session_meta", "payload": {
                "id": "thread-agent", "timestamp": old, "cwd": "/work/agent",
                "thread_source": "subagent"}}) + "\n", encoding="utf-8")
        (sessions / "rollout-malformed.jsonl").write_text("{malformed\n", encoding="utf-8")
        (sessions / "rollout-null-payload-timestamp.jsonl").write_text(json.dumps({
            "timestamp": old,
            "type": "session_meta",
            "payload": {"id": "thread-null-payload-timestamp", "timestamp": None, "cwd": "/work/null"},
        }) + "\n", encoding="utf-8")
        index.write_text(
            json.dumps({"id": "thread-large", "thread_name": "Large task"}) + "\n"
            + "{malformed index\n",
            encoding="utf-8",
        )
        before = _fixture_tree_fingerprint(codex_home)

        proc = subprocess.run([
            sys.executable, str(script), "--codex-home", str(codex_home),
            "--older-than-days", "30", "--limit", "20", "--format", "json",
            "--now", now.isoformat(),
        ], capture_output=True, text=True, check=False,
           env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        require(proc.returncode == 0, f"scanner failed: {proc.stderr}")
        report = json.loads(proc.stdout)
        require(report["data_classification"] == "sensitive-local",
                "JSON report must identify sensitive local metadata")
        candidates = report["candidates"]
        require(any(item["thread_id"] == "thread-null-payload-timestamp" for item in candidates),
                "null payload timestamp must fall back to the valid event timestamp")
        require(all(item["thread_id"] not in {"thread-agent", "thread-recent"} for item in candidates),
                "scanner must exclude subagents and recent sessions")
        large_row = next(item for item in candidates if item["thread_id"] == "thread-large")
        require(large_row["compaction_count"] == 2, "only decoded top-level compactions count")
        spaced_naive_count = large.read_text(encoding="utf-8").count('"type": "compacted"')
        require(spaced_naive_count == 3,
                "fixture must make spaced substring counting overcount the nested payload")
        require(large_row["compaction_count"] != spaced_naive_count,
                "scanner must reject naive spaced substring counting")
        require(large_row["handoff_required"] is True, "second compaction requires handoff")
        require(large_row["repo_root"] is None
                and large_row["repo_root_provenance"] == "unknown",
                "real persisted schema must not invent a canonical repo root")
        unknown = next(item for item in candidates if item["thread_id"] == "thread-a")
        require(unknown["repo_root"] is None and unknown["repo_root_provenance"] == "unknown",
                "scanner must not infer a repo from cwd")
        tie_ids = [item["thread_id"] for item in candidates if item["thread_id"] in {"thread-a", "thread-b"}]
        require(tie_ids == ["thread-a", "thread-b"], "size ties need deterministic thread-id ordering")
        require([item["primary_rank"] for item in candidates] == list(range(1, len(candidates) + 1)),
                "primary size ranks must be contiguous")
        require(all(entry["primary_rank"] == next(
            item["primary_rank"] for item in candidates if item["thread_id"] == entry["thread_id"])
            for entry in report["returned_handoff_queue"]),
                "returned handoff queue must preserve primary ranks")
        require(report["queue_scope"] == "returned-window-only",
                "queue scope must disclose the bounded returned window")
        require(report["skipped_session_lines"] >= 1 and report["skipped_index_lines"] >= 1,
                "malformed session and index lines must be reported")
        after = _fixture_tree_fingerprint(codex_home)
        require(set(before) == set(after), "fixture scan must preserve the complete file path set")
        require(before == after,
                "fixture scan must preserve sha256/size/mtime/mode for every original file")
        # atime is intentionally not asserted: a read-only scanner cannot
        # control OS or mount read-access metadata behavior.
    print("[PASS] codex-fluent active session report")


def test_codex_fluent_report_only_contract():
    root = ROOT / "codex" / "skills" / "codex-fluent"
    skill = (root / "SKILL.md").read_text(encoding="utf-8")
    checklist = (root / "references" / "maintenance-checklist.md").read_text(encoding="utf-8")
    required = [
        "scripts/report_active_sessions.py", "--older-than-days 30", "--limit 30",
        "20", "50", "primary_rank", "returned_handoff_queue", "compaction_count",
        "handoff_required", "report-only", "Do not archive or delete",
        "queue_scope=returned-window-only", "terminal chat handoff",
        "sensitive-local", "do not publish",
    ]
    for term in required:
        require(term in skill, f"codex-fluent missing report contract term: {term}")
    require("Review the 20–50 item returned handoff queue" in checklist,
            "maintenance checklist must review the bounded queue")
    combined = skill + "\n" + checklist
    normalized = " ".join(combined.lower().split())
    forbidden = [
        "always write a handoff document",
        "must write a repo-native handoff",
        "archive authorization implies handoff-file authorization",
    ]
    for phrase in forbidden:
        require(phrase not in combined.lower(),
                f"unconditional file handoff conflicts with chat default: {phrase}")
    require("exact documentation path" in " ".join(combined.split()),
            "file handoff requires exact-path authorization")
    require("archive authorization does not imply file-write authorization" in normalized,
            "archive permission must not imply file-write authorization")
    require("apply authorization does not imply file-write authorization" in normalized,
            "apply permission must not imply file-write authorization")
    require("keep active" in normalized,
            "no file authorization must keep the task active")
    print("[PASS] codex-fluent report-only contract")


def test_global_agents_authorization_and_mode_contract():
    text = (ROOT / "codex" / "AGENTS.md").read_text(encoding="utf-8")
    normalized = " ".join(text.split())
    required = [
        "只有 change、build、fix 或 implementation 请求授权修改",
        "plan、review、diagnose 与 report-only 只允许检查和报告，不得实施修复",
        "同时出现 mutation 与 no-write 约束时，停止修改并向用户确认",
        "只有用户在当前回合直接明确要求新建 task、thread 或 chat 时",
        "compaction 或 anchor mismatch 只生成 fail-closed 的 chat handoff",
        "不得自动创建 successor、archive 或 delete 任务",
        "Repo-native handoff 只有在用户明确授权准确文档路径时才可以写入",
    ]
    for term in required:
        require(term in normalized, f"global AGENTS missing authorization term: {term}")
    forbidden = [
        "COMPACTION_SUCCESSOR_SEQUENCE_V1",
        "ANCHOR_MISMATCH_SEQUENCE_V1",
        "automatic_transition_count",
        "standing, explicit authorization",
    ]
    for term in forbidden:
        require(term not in text, f"global AGENTS still contains automatic-create policy: {term}")
    print("[PASS] global AGENTS authorization and mode contract")


def test_global_agents_layering_workflow_and_size_contract():
    path = ROOT / "codex" / "AGENTS.md"
    text = path.read_text(encoding="utf-8")
    normalized = " ".join(text.split())
    required = [
        "更靠近目标目录的 AGENTS.md 可以覆盖其作用域内冲突的上层指导",
        "不可覆盖的安全要求必须由 developer 或 managed policy、sandbox、rules 或 hooks 强制执行",
        "Skill 按用户点名或实际工作流需要选择",
        "并行 agent 只用于可独立执行、边界清晰且确实可以并行推进的子任务",
        "主代理在每个请求开始时判断子代理是否能实质改善并行速度、上下文隔离、专业准确性或独立验证",
        "适合委派时使用最小充分团队，通常为一至三个子代理",
        "委派不扩大用户授权；主代理负责集成、最终验证与对用户交付",
        "子代理报告是待复核证据，不是完成证明",
        "<项目缩写>-<YYYYMMDD>-<概要>",
        "交付使用覆盖最终相关改动的有效验证证据",
        "## Remote Operations",
        "## Repo AGENTS Expectations",
    ]
    for term in required:
        require(term in normalized, f"global AGENTS missing stable workflow term: {term}")
    forbidden = [
        "Karpathy -> Planner -> TDD -> Verification",
        "UserPromptSubmit",
        "复杂且可并行的任务应以 orchestrator 方式拆给 parallel agents",
    ]
    for term in forbidden:
        require(term not in text, f"global AGENTS still contains fixed workflow detail: {term}")
    require(len(text.splitlines()) <= 90, "global AGENTS should not exceed 90 lines")
    require(len(text.encode("utf-8")) <= 8704, "global AGENTS should not exceed 8704 bytes")
    print("[PASS] global AGENTS layering, workflow, and size contract")


def test_dhf_evidence_child_navigation_and_controlled_recovery_contract():
    docs = ROOT / "docs"
    evidence_pairs = [
        ("dhf-best-care-recover-en.html", "dhf-best-care-recover.html"),
        ("dhf-data-business-value-explainer-en.html", "dhf-data-business-value-explainer.html"),
        ("dhf-safe-data-ai-comparison-en.html", "dhf-safe-data-ai-comparison.html"),
        ("dhf-protect-seven-components-en.html", "dhf-protect-seven-components-cn.html"),
        ("dhf-shipq-development-history-en.html", "dhf-shipq-development-history.html"),
        ("dhf-case-safe-mapping-en.html", "dhf-case-safe-mapping.html"),
        ("dhf-examples-three-lenses-en.html", "dhf-examples-three-lenses.html"),
        ("dhf-examples-three-lenses-safe-en.html", "dhf-examples-three-lenses-safe.html"),
        ("shipq-dhf-safe-controlled-recovery-en.html", "shipq-dhf-safe-controlled-recovery.html"),
        ("shipq-dhf-incident-recovery-memory-map-en.html", "shipq-dhf-incident-recovery-memory-map.html"),
    ]
    labels = {
        "en": ["Home", "Beginner", "Memory Map", "Context", "Lifecycle", "Governance", "Evidence", "Status"],
        "cn": ["首页", "新手指南", "记忆地图", "上下文工程", "生命周期", "治理判定", "证据", "架构状态"],
    }
    hrefs = {
        "en": ["./", "./delivery-harness-beginner-guide-en.html", "./dhf-memory-map-en.html", "./dhf-context-engineering-en.html",
               "./project-lifecycle-harness-flow-en.html", "./dhf-governance-decision-flow-en.html",
               "./dhf-value-evidence-en.html", "./dhf-architecture-status-en.html"],
        "cn": ["./index-zh.html", "./delivery-harness-beginner-guide-cn.html", "./dhf-memory-map.html", "./dhf-context-engineering-cn.html",
               "./project-lifecycle-harness-flow-cn.html", "./dhf-governance-decision-flow-cn.html",
               "./dhf-value-evidence-cn.html", "./dhf-architecture-status-cn.html"],
    }

    for english_name, chinese_name in evidence_pairs:
        for language, name, twin in [
            ("en", english_name, chinese_name),
            ("cn", chinese_name, english_name),
        ]:
            text = (docs / name).read_text(encoding="utf-8")
            nav_match = re.search(r'<nav class="dhf-nav"[^>]*>(.*?)</nav>', text, re.DOTALL)
            require(nav_match is not None, f"{name} missing global navigation")
            nav = nav_match.group(1)
            require_in_order(nav, labels[language], f"{name} global navigation order")
            links_match = re.search(r'<div class="dhf-nav-links">(.*?)</div>', nav, re.DOTALL)
            require(links_match is not None, f"{name} missing global navigation links")
            require(re.findall(r'href="([^"]+)"', links_match.group(1)) == hrefs[language],
                    f"{name} global navigation hrefs drifted")
            require(nav.count("<a ") == 10, f"{name} navigation should contain home, eight routes, and language twin")
            require('aria-current="page"' not in nav, f"{name} is an Evidence child, not a primary route")
            require(f'href="./{twin}"' in nav, f"{name} missing language twin")
            toc_match = re.search(r'<nav class="(?:dhf-toc|toc|rail)"[^>]*>(.*?)</nav>', text, re.DOTALL)
            require(toc_match is not None, f"{name} page navigation is incomplete")
            if 'class="dhf-toc"' in text:
                require(text.count("dhf-has-toc") == 1, f"{name} missing page-navigation layout")
                require(text.count("dhf-col") == 1, f"{name} missing content column")
            targets = re.findall(r'href="#([^"]+)"', toc_match.group(1))
            require(targets, f"{name} page navigation has no targets")
            for target in targets:
                require(text.count(f'id="{target}"') == 1, f"{name} page navigation target must exist once: {target}")
            require(text.count(DHF_STATUS_MARKER) == 1,
                    f"{name} must preserve the canonical DHF status attribute")
            require('href="./dhf-site-status.css?' in text,
                    f"{name} missing shared navigation stylesheet")

    recovery_names = [
        "shipq-dhf-safe-controlled-recovery-en.html",
        "shipq-dhf-safe-controlled-recovery.html",
    ]
    recovery_sections = ["verdict", "selection", "context", "dhf", "safe", "recover", "states", "value", "evidence"]
    recovery_terms = [
        "Recognize", "End further mutation", "Capture", "Obtain", "Verify", "Escalate", "Resume",
        "readback_structure_mismatch", "MISMATCH", "RETRY", "RESTORED", "EXECUTE",
    ]
    for name in recovery_names:
        text = (docs / name).read_text(encoding="utf-8")
        require_in_order(text, [f'id="{section}"' for section in recovery_sections],
                         f"{name} controlled-recovery section order")
        for term in recovery_terms:
            require(term in text, f"{name} missing controlled-recovery fact: {term}")
        for forbidden in ["interview", "INTERVIEW", "面试", "90 秒版本"]:
            require(forbidden not in text, f"{name} retains interview-only content: {forbidden}")
    chinese_recovery = (docs / "shipq-dhf-safe-controlled-recovery.html").read_text(encoding="utf-8")
    require_in_order(chinese_recovery, ["05 · RECOVER", "06 · STATE MODEL", "07 · BUSINESS VALUE", "08 · EVIDENCE"],
                     "Chinese controlled-recovery section numbering")
    english_recovery = (docs / "shipq-dhf-safe-controlled-recovery-en.html").read_text(encoding="utf-8")
    english_shell = re.search(r'<main class="dhf-has-toc"[^>]*>', english_recovery)
    require(english_shell is not None and "margin-inline:auto" in english_shell.group(0)
            and "padding-inline:clamp(" in english_shell.group(0),
            "English controlled-recovery layout must stay centered with responsive gutters")

    archive = ROOT / "tasks" / "archives" / "2026-08-18-dhf-controlled-recovery-interview"
    expected_hashes = {
        "shipq-dhf-safe-controlled-recovery-en.html": "2ae38688ec7b5bc3ddea99c0c469b76456a25c00f21300f4334e00951ca939f6",
        "shipq-dhf-safe-controlled-recovery.html": "6c7a11b3075b290845f9b7ca4cf043286cccfb833a11de521b2b7c1bb37b800b",
    }
    for name, expected_hash in expected_hashes.items():
        path = archive / name
        require(path.is_file(), f"missing pre-edit controlled-recovery archive: {name}")
        require(hashlib.sha256(path.read_bytes()).hexdigest() == expected_hash,
                f"controlled-recovery archive hash drifted: {name}")
    require((archive / "manifest.md").is_file(), "missing controlled-recovery archive manifest")
    require(":target { scroll-margin-top: 5rem; }" in (docs / "dhf-site-status.css").read_text(encoding="utf-8"),
            "page-navigation targets must clear the sticky global navigation")

    print("[PASS] Evidence child navigation and controlled recovery contract")


def test_dhf_evidence_memory_keyword_contract():
    docs = ROOT / "docs"
    stylesheet = docs / "dhf-evidence-memory.css"
    hubs = ["dhf-value-evidence-en.html", "dhf-value-evidence-cn.html"]
    core_terms = ["CAP", "BRIDGE", "SAFE", "TRUST", "PROTECT", "RECOVER"]
    hub_link_contract = {
        "dhf-value-evidence-en.html": [
            ("CAP", "./dhf-shipq-development-history-en.html"),
            ("BRIDGE", "./dhf-shipq-development-history-en.html"),
            ("SAFE", "./dhf-case-safe-mapping-en.html"),
            ("TRUST", "./dhf-data-business-value-explainer-en.html"),
            ("PROTECT", "./dhf-protect-seven-components-en.html"),
            ("RECOVER", "./shipq-dhf-safe-controlled-recovery-en.html"),
            ("BEST", "./dhf-best-care-recover-en.html"),
            ("CARE", "./dhf-best-care-recover-en.html"),
        ],
        "dhf-value-evidence-cn.html": [
            ("CAP", "./dhf-shipq-development-history.html"),
            ("BRIDGE", "./dhf-shipq-development-history.html"),
            ("SAFE", "./dhf-case-safe-mapping.html"),
            ("TRUST", "./dhf-data-business-value-explainer.html"),
            ("PROTECT", "./dhf-protect-seven-components-cn.html"),
            ("RECOVER", "./shipq-dhf-safe-controlled-recovery.html"),
            ("BEST", "./dhf-best-care-recover.html"),
            ("CARE", "./dhf-best-care-recover.html"),
        ],
    }

    for hub_name in hubs:
        text = (docs / hub_name).read_text(encoding="utf-8")
        require(text.count("data-dhf-memory-spine") == 1,
                f"Evidence hub missing unique memory spine: {hub_name}")
        spine_match = re.search(
            r'<(?P<tag>[a-z][a-z0-9-]*)\b[^>]*data-dhf-memory-spine[^>]*>(?P<body>.*?)</(?P=tag)>',
            text,
            re.DOTALL | re.IGNORECASE,
        )
        require(spine_match is not None, f"Evidence hub memory spine must be a complete element: {hub_name}")
        spine = spine_match.group("body")
        require(re.findall(r'data-dhf-memory-key="([A-Z]+)"', spine) == core_terms,
                f"Evidence hub memory spine terms drifted: {hub_name}")
        require(
            re.findall(r'data-dhf-memory-connector="([a-z]+)"', spine) == ["next", "multiply", "next"],
            f"Evidence hub connectors must encode CAP → BRIDGE × SAFE → TRUST: {hub_name}",
        )
        require(spine.count('data-dhf-memory-branch="failure"') == 1,
                f"Evidence hub must mark RECOVER as one conditional failure branch: {hub_name}")
        require(spine.count('data-dhf-memory-layer="runtime"') == 1,
                f"Evidence hub must mark PROTECT as one runtime implementation layer: {hub_name}")
        require(
            re.search(
                r'<a\b[^>]*data-dhf-memory-key="PROTECT"[^>]*data-dhf-memory-layer="runtime"',
                spine,
                re.IGNORECASE,
            ) is not None,
            f"PROTECT must own the runtime implementation marker: {hub_name}",
        )
        require(
            re.search(
                r'<a\b[^>]*data-dhf-memory-key="RECOVER"[^>]*data-dhf-memory-branch="failure"',
                spine,
                re.IGNORECASE,
            ) is not None,
            f"RECOVER must own the conditional failure-branch marker: {hub_name}",
        )
        require(re.findall(r'data-dhf-memory-lens="([A-Z]+)"', spine) == ["BEST", "CARE"],
                f"Evidence hub must expose BEST then CARE: {hub_name}")
        observed_links: list[tuple[str, str]] = []
        for link_match in re.finditer(
            r'<a\b[^>]*data-dhf-memory-(?:key|lens)="(?P<term>[A-Z]+)"[^>]*>',
            spine,
            re.IGNORECASE,
        ):
            tag = link_match.group(0)
            href_match = re.search(r'href="([^"]+)"', tag)
            require(href_match is not None, f"Evidence memory module missing destination: {hub_name}")
            require("target=" not in tag, f"Evidence memory module must use current-window navigation: {hub_name}")
            observed_links.append((link_match.group("term"), href_match.group(1)))
        require(observed_links == hub_link_contract[hub_name],
                f"Evidence memory module destinations drifted: {hub_name}: {observed_links}")

    # Since 2026-08-19 every evidence child page carries all six first-class
    # terms (CAP, BRIDGE, SAFE, TRUST, RECOVER, PROTECT) as navigation links
    # to each term's home page; the page's own terms are marked with
    # data-dhf-memory-emphasis and the rest render dimmed. The contract below
    # pins the emphasised set per page, not the full term list.
    all_terms = ["CAP", "BRIDGE", "SAFE", "TRUST", "RECOVER", "PROTECT"]
    term_home = {
        "en": {
            "CAP": "./dhf-shipq-development-history-en.html",
            "BRIDGE": "./dhf-shipq-development-history-en.html",
            "SAFE": "./dhf-case-safe-mapping-en.html",
            "TRUST": "./dhf-data-business-value-explainer-en.html",
            "RECOVER": "./shipq-dhf-safe-controlled-recovery-en.html",
            "PROTECT": "./dhf-protect-seven-components-en.html",
        },
        "cn": {
            "CAP": "./dhf-shipq-development-history.html",
            "BRIDGE": "./dhf-shipq-development-history.html",
            "SAFE": "./dhf-case-safe-mapping.html",
            "TRUST": "./dhf-data-business-value-explainer.html",
            "RECOVER": "./shipq-dhf-safe-controlled-recovery.html",
            "PROTECT": "./dhf-protect-seven-components-cn.html",
        },
    }
    page_contract = [
        (("dhf-best-care-recover-en.html", "dhf-best-care-recover.html"),
         ["CAP", "BRIDGE", "SAFE", "TRUST", "RECOVER"], ["BEST", "CARE"]),
        (("dhf-data-business-value-explainer-en.html", "dhf-data-business-value-explainer.html"),
         ["SAFE", "TRUST"], ["CARE"]),
        (("dhf-safe-data-ai-comparison-en.html", "dhf-safe-data-ai-comparison.html"),
         ["SAFE", "TRUST"], []),
        (("dhf-protect-seven-components-en.html", "dhf-protect-seven-components-cn.html"),
         ["SAFE", "TRUST", "PROTECT"], ["BEST"]),
        (("dhf-shipq-development-history-en.html", "dhf-shipq-development-history.html"),
         ["CAP", "BRIDGE", "TRUST"], ["BEST"]),
        (("dhf-case-safe-mapping-en.html", "dhf-case-safe-mapping.html"),
         ["SAFE", "TRUST"], ["CARE"]),
        (("dhf-examples-three-lenses-en.html", "dhf-examples-three-lenses.html"),
         ["CAP", "TRUST"], ["CARE"]),
        (("dhf-examples-three-lenses-safe-en.html", "dhf-examples-three-lenses-safe.html"),
         ["SAFE", "TRUST"], ["CARE"]),
        (("shipq-dhf-safe-controlled-recovery-en.html", "shipq-dhf-safe-controlled-recovery.html"),
         ["SAFE", "TRUST", "RECOVER"], ["CARE"]),
        (("shipq-dhf-incident-recovery-memory-map-en.html", "shipq-dhf-incident-recovery-memory-map.html"),
         ["SAFE", "RECOVER"], ["CARE"]),
    ]

    for page_pair, expected_emphasis, expected_lenses in page_contract:
        observed: list[tuple[list[str], list[str]]] = []
        for page_name in page_pair:
            language = "en" if page_name.endswith("-en.html") else "cn"
            text = (docs / page_name).read_text(encoding="utf-8")
            require(text.count("data-dhf-memory-cue") == 1,
                    f"Evidence child missing unique memory cue: {page_name}")
            cue_match = re.search(
                r'<(?P<tag>[a-z][a-z0-9-]*)\b[^>]*data-dhf-memory-cue[^>]*>(?P<body>.*?)</(?P=tag)>',
                text,
                re.DOTALL | re.IGNORECASE,
            )
            require(cue_match is not None, f"Evidence memory cue must be a complete element: {page_name}")
            cue = cue_match.group("body")
            terms = re.findall(r'data-dhf-memory-term="([A-Z]+)"', cue)
            lenses = re.findall(r'data-dhf-memory-lens="([A-Z]+)"', cue)
            require(terms == all_terms,
                    f"Evidence memory cue must carry all six terms in canonical order: {page_name}: {terms}")
            emphasised = re.findall(
                r'data-dhf-memory-term="([A-Z]+)"[^>]*\bdata-dhf-memory-emphasis\b', cue)
            require(sorted(emphasised) == sorted(expected_emphasis),
                    f"Evidence memory emphasis drifted for {page_name}: {emphasised}")
            require(lenses == expected_lenses, f"Evidence memory lenses drifted for {page_name}: {lenses}")
            if "best-care-recover" not in page_name:
                require(len(emphasised) <= 3,
                        f"Evidence child emphasises too many terms: {page_name}")
            for link_match in re.finditer(
                    r'<a\b[^>]*data-dhf-memory-term="(?P<term>[A-Z]+)"[^>]*>', cue, re.IGNORECASE):
                tag = link_match.group(0)
                href_match = re.search(r'href="([^"]+)"', tag)
                require(href_match is not None,
                        f"Evidence memory term must navigate somewhere: {page_name}")
                require(href_match.group(1) == term_home[language][link_match.group("term")],
                        f"Evidence memory term destination drifted: {page_name}: {link_match.group('term')}")
                require("target=" not in tag,
                        f"Evidence memory term must use current-window navigation: {page_name}")
            require(len(re.findall(r'<a\b[^>]*data-dhf-memory-term=', cue)) == len(all_terms),
                    f"Evidence memory terms must all be links: {page_name}")
            observed.append((emphasised, lenses))
        require(observed[0] == observed[1], f"bilingual Evidence memory cues diverged: {page_pair}")

    for protect_name in ["dhf-protect-seven-components-en.html", "dhf-protect-seven-components-cn.html"]:
        protect = (docs / protect_name).read_text(encoding="utf-8")
        require(
            '<div class="dhf-col protect-page"><aside class="dhf-memory-cue"' in protect,
            f"PROTECT memory cue must live inside the content column: {protect_name}",
        )

    require(stylesheet.is_file(), "missing shared Evidence memory stylesheet")
    for page_name in hubs + [name for pair, _, _ in page_contract for name in pair]:
        text = (docs / page_name).read_text(encoding="utf-8")
        require(text.count('href="./dhf-evidence-memory.css?v=20260819a"') == 1,
                f"Evidence page missing shared memory stylesheet: {page_name}")

    print("[PASS] DHF Evidence memory keyword contract")
