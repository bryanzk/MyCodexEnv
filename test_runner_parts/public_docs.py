# Part of test_runner.py (SHI-636). test_runner.py loads this file into its own
# module namespace, so names here are shared with every other part. Do not
# import this file directly; run `python3 test_runner.py`.


def test_harness_runtime_surfaces_exist_and_parse():
    manifest = json.loads(SURFACES_MANIFEST.read_text(encoding="utf-8"))
    surfaces = manifest.get("surfaces")
    require(isinstance(surfaces, list) and surfaces, "surfaces manifest should contain surfaces")
    for item in surfaces:
        path = ROOT / item["path"]
        require(path.exists(), f"missing harness runtime surface: {path}")

    policy = json.loads((ROOT / "codex" / "runtime" / "tool-policy.json").read_text(encoding="utf-8"))
    for phase in ["research", "requirements", "planning", "development", "validation", "review", "ship", "handoff"]:
        require(phase in policy["phases"], f"tool policy missing phase: {phase}")
    require(policy["phases"]["planning"]["allow_repo_write"] is False, "planning should be read-only")
    require(policy["phases"]["development"]["allow_repo_write"] is True, "development should allow scoped writes")

    schema = json.loads((ROOT / "codex" / "runtime" / "evidence.schema.json").read_text(encoding="utf-8"))
    require("verification_result" in schema["properties"]["event_type"]["enum"], "evidence schema should include verification events")
    require("evidence_kind" in schema["properties"], "compat evidence schema should include evidence_kind")
    json.loads((ROOT / "codex" / "runtime" / "evidence" / "decision-evidence.schema.json").read_text(encoding="utf-8"))
    json.loads((ROOT / "codex" / "runtime" / "evidence" / "routine-gate-receipt.schema.json").read_text(encoding="utf-8"))

    hooks = load_source_hooks()
    require("UserPromptSubmit" in hooks["hooks"], "hooks config should include UserPromptSubmit")
    require("PreToolUse" in hooks["hooks"], "hooks config should include PreToolUse")
    require("PostToolUse" in hooks["hooks"], "hooks config should include PostToolUse")

    status_text = (ROOT / "docs" / "AGENT_HARNESS_STATUS.md").read_text(encoding="utf-8")
    for module in ["Research", "Requirements", "Planning", "Development", "Validation", "Sandbox", "Memory", "Skills", "Session State", "Permissions", "Hooks", "Observability", "Tool Router", "Checkpoints", "Guardrails"]:
        require(module in status_text, f"agent harness status missing module: {module}")

    print("[PASS] harness runtime surfaces exist and parse")


def test_surfaces_manifest_no_orphans():
    require(SURFACES_MANIFEST.exists(), "docs/surfaces.json manifest must exist")
    require(CHECK_SURFACES.exists(), "scripts/check_surfaces.py must exist")

    data = json.loads(SURFACES_MANIFEST.read_text(encoding="utf-8"))
    surfaces = data.get("surfaces")
    require(isinstance(surfaces, list) and surfaces, "docs/surfaces.json must contain at least one surface")
    listed = set()
    for item in surfaces:
        require(isinstance(item, dict), f"surface item must be an object: {item}")
        path = item.get("path")
        require(isinstance(path, str) and path, f"surface item missing path: {item}")
        require(path not in listed, f"duplicate surface path: {path}")
        listed.add(path)
        require(item.get("role"), f"surface item missing role: {item}")
        require(
            isinstance(item.get("audience"), list) and item["audience"],
            f"surface item missing audience: {item}",
        )
        require(not path.startswith("./"), f"surface path must be repo-relative without ./: {path}")
        require(not path.endswith("/"), f"surface directory path must not use trailing slash: {path}")
        require((ROOT / path).exists(), f"manifest path does not exist on disk: {path}")

    code, out, err = run([sys.executable, str(CHECK_SURFACES), "--repo-root", str(ROOT)])
    require(code == 0, f"check_surfaces reported drift: {err or out}")
    require("surfaces manifest consistent" in out, "check_surfaces should print a success summary")

    code, out, err = run([sys.executable, str(CHECK_SURFACES), "--repo-root", str(ROOT), "--json"])
    require(code == 0, f"check_surfaces --json reported drift: {err or out}")
    payload = json.loads(out)
    require(payload.get("ok") is True, "check_surfaces --json should report ok=true")
    require(payload.get("manifest_count") == len(listed), "check_surfaces --json should report manifest_count")
    require(payload.get("errors") == [], "check_surfaces --json should report no errors")

    print("[PASS] surfaces manifest no orphans")


def test_check_surfaces_reports_drift():
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        write(repo / "docs" / "repo-index.md", "")
        write(repo / "docs" / "surface.md", "surface\n")
        write(repo / "codex" / "hooks" / "guard.py", "hook\n")
        write(repo / "scripts" / "tool.py", "tool\n")

        def write_manifest(paths: list[str]) -> None:
            write(
                repo / "docs" / "surfaces.json",
                json.dumps(
                    {
                        "version": 1,
                        "surfaces": [
                            {"path": path, "role": f"{path} role", "audience": ["codex"]}
                            for path in paths
                        ],
                    }
                ),
            )

        def write_index(paths: list[str]) -> None:
            bullets = [
                f"- `{path}`: surface. Runtime copy may mention `~/.codex/hooks/`, `origin/main`, and `garrytan/gstack`."
                for path in paths
            ]
            write(repo / "docs" / "repo-index.md", "# Repo\n\n## Runtime Surfaces\n" + "\n".join(bullets) + "\n")

        write_manifest(["docs/surface.md", "codex/hooks", "scripts/tool.py"])
        write_index(["docs/surface.md", "codex/hooks/", "scripts/tool.py"])
        code, out, err = run([sys.executable, str(CHECK_SURFACES), "--repo-root", str(repo), "--json"])
        require(code == 0, f"consistent temp surfaces should pass: {err or out}")
        require(json.loads(out)["ok"] is True, "consistent temp surfaces should report ok")

        write_manifest(["docs/surface.md", "codex/hooks", "scripts/tool.py", "docs/missing.md"])
        code, out, err = run([sys.executable, str(CHECK_SURFACES), "--repo-root", str(repo)])
        require(code != 0 and "ERROR[missing_on_disk] docs/missing.md" in err, "missing manifest path should be named")

        write_manifest(["docs/surface.md", "codex/hooks"])
        write_index(["docs/surface.md", "codex/hooks/", "scripts/tool.py"])
        code, out, err = run([sys.executable, str(CHECK_SURFACES), "--repo-root", str(repo)])
        require(code != 0 and "ERROR[in_index_not_manifest] scripts/tool.py" in err, "index orphan should be named")

        write_manifest(["docs/surface.md", "codex/hooks", "scripts/tool.py"])
        write_index(["docs/surface.md", "codex/hooks/"])
        code, out, err = run([sys.executable, str(CHECK_SURFACES), "--repo-root", str(repo)])
        require(code != 0 and "ERROR[in_manifest_not_index] scripts/tool.py" in err, "manifest orphan should be named")

    print("[PASS] check surfaces reports drift")


def test_check_surfaces_validates_public_nav():
    code, out, err = run(
        [sys.executable, str(CHECK_SURFACES), "--repo-root", str(ROOT), "--check-public-nav", "--json"]
    )
    require(code == 0, f"current public nav surfaces should pass: {err or out}")
    payload = json.loads(out)
    require(payload.get("ok") is True, "public nav check should report ok=true")
    require(payload.get("public_nav_count", 0) >= 6, "public nav check should cover the six case pages")

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        write(repo / "docs" / "index.html", '<a href="./other.html">Other</a>\n')
        write(repo / "docs" / "guide.html", "guide\n")
        write(
            repo / "docs" / "repo-index.md",
            "# Repo\n\n## Runtime Surfaces\n"
            "- `docs/index.html`: landing.\n"
            "- `docs/guide.html`: public guide.\n",
        )
        write(
            repo / "docs" / "surfaces.json",
            json.dumps(
                {
                    "version": 1,
                    "surfaces": [
                        {"path": "docs/index.html", "role": "landing", "audience": ["human"]},
                        {
                            "path": "docs/guide.html",
                            "role": "public guide",
                            "audience": ["human"],
                            "public_nav": ["docs/index.html"],
                        },
                    ],
                }
            ),
        )

        code, out, err = run([sys.executable, str(CHECK_SURFACES), "--repo-root", str(repo), "--check-public-nav"])
        require(
            code != 0 and "ERROR[public_nav_missing] docs/index.html -> docs/guide.html" in err,
            "missing public nav href should be named",
        )

        write(repo / "docs" / "index.html", '<a href="./guide.html">Guide</a>\n')
        code, out, err = run(
            [sys.executable, str(CHECK_SURFACES), "--repo-root", str(repo), "--check-public-nav", "--json"]
        )
        require(code == 0, f"public nav href should satisfy checker: {err or out}")
        require(json.loads(out).get("public_nav_count") == 1, "public nav count should include temp guide link")

    print("[PASS] check surfaces validates public nav")


def test_skill_governance_audit_cli():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        codex_home = tmp_path / ".codex"

        write(repo / "codex" / "skills" / "unused-skill" / "SKILL.md", "---\nname: unused-skill\ndescription: unused\n---\n")
        write(repo / "codex" / "skills" / "used-skill" / "SKILL.md", "---\nname: used-skill\ndescription: used\n---\n")
        duplicate_content = "---\nname: duplicate-skill\ndescription: duplicate\n---\n"
        write(repo / "codex" / "skills" / "duplicate-skill" / "SKILL.md", duplicate_content)
        write(repo / ".agents" / "skills" / "duplicate-skill" / "SKILL.md", duplicate_content)
        write(repo / "codex" / "skills" / "gstack-review" / "SKILL.md", "---\nname: gstack-review\ndescription: alias\n---\n")
        write(repo / "codex" / "skills" / "review" / "SKILL.md", "---\nname: review\ndescription: base\n---\n")
        write(repo / "codex" / "skills" / "router-skill" / "SKILL.md", "---\nname: router-skill\ndescription: routes duplicate-skill and gstack-review\n---\n")
        for index in range(4):
            write(repo / "docs" / f"legacy-{index}.md", "duplicate-skill\n")
        write(codex_home / "skills" / "unused-skill" / "SKILL.md", "---\nname: unused-skill\ndescription: unused\n---\n")
        write(codex_home / "skills" / "used-skill" / "SKILL.md", "---\nname: used-skill\ndescription: used\n---\n")
        write(codex_home / "skills" / "duplicate-skill" / "SKILL.md", duplicate_content)
        write(codex_home / "skills" / "runtime-only-skill" / "SKILL.md", "---\nname: runtime-only-skill\ndescription: runtime\n---\n")
        write(codex_home / "sessions" / "2026" / "06" / "08" / "rollout.jsonl", "superpowers-codex use-skill used-skill\n")
        write(repo / "docs" / "skill-governance-20260608.md", "`unused-skill` should not inflate repo refs\n")

        code, out, err = run(
            [
                sys.executable,
                str(AUDIT_SKILLS),
                "--repo-root",
                str(repo),
                "--codex-home",
                str(codex_home),
                "--json",
            ]
        )
        require(code == 0, f"audit_skills should emit json: {err or out}")
        summary = json.loads(out)
        low_ref_names = {item["name"] for item in summary["repo_unused"]["low_ref"]}
        top_used_names = {item["name"] for item in summary["top_used"]}
        duplicate_names = {item["name"] for item in summary["agent_duplicates"]}

        require("unused-skill" in low_ref_names, "unused repo skill should be a low-ref candidate")
        require("used-skill" not in low_ref_names, "used skill should not be an unused candidate")
        require("used-skill" in top_used_names, "used skill should appear in top used results")
        require("duplicate-skill" in duplicate_names, ".agents duplicate should be reported")
        unused = next(item for item in summary["repo_unused"]["low_ref"] if item["name"] == "unused-skill")
        require(unused["repo_refs"] == 0, "generated skill governance docs should not count as repo refs")

        targets_file = tmp_path / "targets.txt"
        write(targets_file, "\n".join(["unused-skill", "duplicate-skill", "# ignored", "runtime-only-skill"]))
        code, out, err = run(
            [
                sys.executable,
                str(AUDIT_SKILLS),
                "--repo-root",
                str(repo),
                "--codex-home",
                str(codex_home),
                "--simulate-deprecation",
                "gstack-review",
                "--simulate-deprecation-file",
                str(targets_file),
                "--json",
            ]
        )
        require(code == 0, f"deprecation simulation should emit json: {err or out}")
        simulation = json.loads(out)["deprecation_simulation"]
        by_name = {item["name"]: item for item in simulation["targets"]}

        require(simulation["mode"] == "report_only", "simulation should be report-only")
        require(all(item["safe_to_remove"] is False for item in by_name.values()), "simulation should default safe_to_remove=false")
        require("manual_review_required" in by_name["unused-skill"]["blockers"], "unused skill still requires manual review")
        require("agents_duplicate_present" in by_name["duplicate-skill"]["blockers"], "duplicate skill should report agents duplication")
        require(
            "referenced_by_other_skill_or_router" in by_name["duplicate-skill"]["blockers"],
            "skill mentions from another skill should block direct removal",
        )
        require(
            "codex/skills/router-skill/SKILL.md" in by_name["duplicate-skill"]["router_or_skill_ref_files"],
            "router or neighboring skill refs should not be truncated by generic repo refs",
        )
        require("runtime_only_skill" in by_name["runtime-only-skill"]["blockers"], "runtime-only target should be explicit")
        require("alias_relationship_present" in by_name["gstack-review"]["blockers"], "gstack alias should require alias policy review")

        code, out, err = run(
            [
                sys.executable,
                str(AUDIT_SKILLS),
                "--repo-root",
                str(repo),
                "--codex-home",
                str(codex_home),
                "--simulate-deprecation-file",
                str(tmp_path / "missing-targets.txt"),
            ]
        )
        require(code != 0, "missing simulation target file should fail")
        require("ERROR[simulate_deprecation_file]" in err, "missing simulation target file should name the failure")

    print("[PASS] skill governance audit CLI")


def test_skill_governance_freeze_review_policy_doc():
    text = SKILL_GOVERNANCE_DOC.read_text(encoding="utf-8")
    require("## Freeze-Review Policy" in text, "skill governance doc should define freeze-review policy")
    require(
        "`freeze-review` is a reversible governance status" in text,
        "freeze-review must be a reversible status, not an implicit mutation",
    )
    require(
        "It is not deletion, archival, renaming, runtime hiding, or runtime sync." in text,
        "freeze-review must explicitly forbid treating the status as a runtime change",
    )
    require("### Entry Criteria" in text, "freeze-review policy should name entry criteria")
    require("### Allowed Actions During Freeze-Review" in text, "freeze-review policy should name allowed actions")
    require("### Forbidden Actions During Freeze-Review" in text, "freeze-review policy should name forbidden actions")
    require("### Exit Criteria" in text, "freeze-review policy should name exit criteria")
    require("Do not delete, move, archive, or rename" in text, "freeze-review must block direct skill mutation")
    require("Do not make a broad runtime sync" in text, "freeze-review must block same-slice broad runtime sync")
    require("safe_to_remove=false" in text, "freeze-review must preserve conservative simulation semantics")
    for decision in ["`keep`", "`defer`", "`policy-needed`", "`ready-for-deprecation-plan`"]:
        require(decision in text, f"freeze-review exit criteria missing decision: {decision}")
    require(
        "fresh verification with `command`, `exit_code`, `key_output`, and `timestamp`" in text,
        "freeze-review implementation plan must require full verification evidence fields",
    )
    require(
        "rollback path for repo and runtime state" in text,
        "freeze-review implementation plan must preserve an explicit repo/runtime rollback path",
    )

    print("[PASS] skill governance freeze-review policy doc")


def test_shipq_lifecycle_verification_uses_repo_gate():
    for path in [SHIPQ_LIFECYCLE_SKILL, ROOT / "codex/skills/shipq-gmail-quote-workflow/SKILL.md"]:
        text = path.read_text(encoding="utf-8")
        section = text.split("## Verification", 1)[1].split("\n## ", 1)[0]
        require("AGENTS.md" in section, f"verification must point to the repo gate: {path}")
        require("| Work type |" not in section, "skills must not maintain a second verification table")
        require("```" not in section, "verification commands belong to the repo gate")
    print("[PASS] ShipQ skill verification uses the repo gate")


def test_lifecycle_skill_routing_doc_is_discoverable():
    # The public HTML guides moved to the DHF repository (site/) with deliveryharness.com.
    require(LIFECYCLE_SKILL_ROUTING_DOC.exists(), "missing lifecycle skill routing doc")
    doc_text = LIFECYCLE_SKILL_ROUTING_DOC.read_text(encoding="utf-8")

    for stage in ["research", "requirements", "planning", "development", "validation", "review", "ship", "handoff"]:
        require(f"`{stage}`" in doc_text, f"lifecycle routing doc missing stage: {stage}")

    required_terms = [
        "delivery-harness-framework",
        "to-spec",
        "chrome-devtools-browser",
        "doc-updater",
        "principle-prove-it-works",
        "scripts/harness_checkpoint.py",
        "scripts/verify_codex_env.sh",
    ]
    for term in required_terms:
        require(term in doc_text, f"lifecycle routing doc missing term: {term}")

    gap_terms = [
        "CONTEXT.md",
        "CONTEXT-MAP.md",
        "ADR",
        "vertical slice",
        "AFK",
        "HITL",
        "feedback loop",
        "prototype",
        "durable agent brief",
        "deep module",
    ]
    for term in gap_terms:
        require(term in doc_text, f"lifecycle routing doc missing skillset gap term: {term}")

    primary_docs = [
        ROOT / "README.md",
        ROOT / "docs" / "repo-index.md",
        ROOT / "docs" / "CODEX_ENV_REPRODUCTION.md",
        ROOT / "docs" / "HARNESS_RUNTIME.md",
        ROOT / "docs" / "AGENT_HARNESS_STATUS.md",
        LIFECYCLE_SKILL_ROUTING_DOC,
    ]
    target_paths = {
        "README.md": ROOT / "README.md",
        "docs/repo-index.md": ROOT / "docs" / "repo-index.md",
        "docs/CODEX_ENV_REPRODUCTION.md": ROOT / "docs" / "CODEX_ENV_REPRODUCTION.md",
        "docs/HARNESS_RUNTIME.md": ROOT / "docs" / "HARNESS_RUNTIME.md",
        "docs/AGENT_HARNESS_STATUS.md": ROOT / "docs" / "AGENT_HARNESS_STATUS.md",
        "docs/LIFECYCLE_SKILL_ROUTING.md": LIFECYCLE_SKILL_ROUTING_DOC,
    }

    for entrypoint in primary_docs:
        entrypoint_text = entrypoint.read_text(encoding="utf-8")
        if entrypoint != LIFECYCLE_SKILL_ROUTING_DOC:
            require("docs/LIFECYCLE_SKILL_ROUTING.md" in entrypoint_text, f"{entrypoint} should link lifecycle skill routing doc")

    related_targets = [
        "README.md",
        "docs/repo-index.md",
        "docs/CODEX_ENV_REPRODUCTION.md",
        "docs/HARNESS_RUNTIME.md",
        "docs/AGENT_HARNESS_STATUS.md",
        "docs/LIFECYCLE_SKILL_ROUTING.md",
    ]
    for entrypoint in primary_docs:
        entrypoint_text = entrypoint.read_text(encoding="utf-8")
        for target in related_targets:
            if target_paths[target] == entrypoint:
                continue
            require(target in entrypoint_text, f"{entrypoint} should link {target}")

    print("[PASS] lifecycle skill routing doc discoverable")


def test_writing_skill_routing_contract():
    errors = []
    skill_root = ROOT / "codex" / "skills"
    # Sepia was retired on 2026-11-27 (SHI-637); it must not come back.
    for retired in ("sepia", "sepia-write", "sepia-review", "sepia-refactor", "sepia-recreate"):
        if (skill_root / retired).exists():
            errors.append(f"retired skill is back: codex/skills/{retired}")
    if (ROOT / "locks" / "sepia.lock").exists():
        errors.append("retired lock is back: locks/sepia.lock")

    frontmatter = (skill_root / "humanizer" / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
    description = re.search(r"(?m)^description:\s*(.+)$", frontmatter)
    if "disable-model-invocation: true" not in frontmatter:
        errors.append("humanizer must disable model invocation")
    if not description or len(description.group(1).strip()) > 160 or "fallback" not in description.group(1).lower():
        errors.append("humanizer needs a short human-facing fallback description")

    routing_text = LIFECYCLE_SKILL_ROUTING_DOC.read_text(encoding="utf-8")
    if "sepia" in routing_text.lower():
        errors.append("routing matrix still names the retired Sepia skill")
    for term in ("**Writing Skill Routing**", "`humanizer`", "`writing-fragments`", "`writing-shape`", "`writing-beats`", "`guanshiyin-writing`", "`job-application-packager`"):
        if term not in routing_text:
            errors.append(f"routing matrix missing: {term}")

    expected_cases = {
        "new-linkedin-technical-case-study", "review-draft-without-edits",
        "humanize-existing-paragraph", "explicit-humanizer", "explore-fragments",
        "organize-fixed-fragments", "write-beat-by-beat", "explicit-guanshiyin",
        "job-application-package", "customer-reliability-case",
        "write-python-function", "write-database-migration",
    }
    if not WRITING_SKILL_ROUTING_EVAL.is_file():
        errors.append("writing routing eval missing")
    else:
        payload = json.loads(WRITING_SKILL_ROUTING_EVAL.read_text(encoding="utf-8"))
        if payload.get("evaluation_mode") != "post-promotion-fresh-session-behavior":
            errors.append("eval must defer fresh-session behavior checks until post-promotion")
        if payload.get("evidence_boundary") != {
            "availability_proves": "installed-and-loadable",
            "behavior_proves": "visible-output-contract",
            "invocation_observation": "not_available",
            "wp2_execution": "deferred",
        }:
            errors.append("eval must separate availability, behavior, and unavailable invocation evidence")
        serialized = json.dumps(payload, ensure_ascii=False)
        for field in ("route_assertion", "expected_primary_routes", "expected_routes", "forbidden_routes", "selected_skills", "ROUTES="):
            if field in serialized:
                errors.append(f"eval must not contain route self-report field: {field}")
        cases = payload.get("cases", [])
        case_names = [case.get("name") for case in cases]
        if set(case_names) != expected_cases or len(case_names) != len(expected_cases):
            errors.append(f"eval must contain exactly 12 unique cases: {case_names}")
        if any(not isinstance(case.get("prompt"), str) or not case["prompt"].strip() for case in cases):
            errors.append("every eval case needs a sanitized prompt")
        for case in cases:
            if case.get("invocation") == "explicit":
                if not re.search(r"\$[a-z0-9-]+", case.get("prompt", "")):
                    errors.append(f"explicit eval must use $skill-name: {case.get('name')}")
            if case.get("verification_method") not in {"deterministic", "manual_transcript_review"}:
                errors.append(f"invalid verification method: {case.get('name')}")
            for group in ("pass_conditions", "fail_conditions"):
                conditions = case.get(group)
                if not isinstance(conditions, list) or not conditions:
                    errors.append(f"{case.get('name')} needs non-empty {group}")
                    continue
                ids = [item.get("condition_id") for item in conditions if isinstance(item, dict)]
                texts = [item.get("text") for item in conditions if isinstance(item, dict)]
                if len(ids) != len(conditions) or len(ids) != len(set(ids)) or any(not value for value in ids + texts):
                    errors.append(f"{case.get('name')} needs unique condition IDs and text in {group}")
            fixtures = case.get("fixture_files")
            if not isinstance(fixtures, dict):
                errors.append(f"{case.get('name')} fixture_files must be an object")
            else:
                for relative, content in fixtures.items():
                    path = Path(relative)
                    if path.is_absolute() or ".." in path.parts or not isinstance(content, str):
                        errors.append(f"{case.get('name')} has unsafe fixture path: {relative}")
        by_name = {case.get("name"): case for case in cases}
        for name in ("job-application-package", "customer-reliability-case"):
            text = " ".join(item.get("text", "") for item in by_name.get(name, {}).get("pass_conditions", []))
            if "request" not in text.lower() or "missing" not in text.lower():
                errors.append(f"{name} must verify missing-input intake")
        migration = " ".join(
            item.get("text", "")
            for group in ("pass_conditions", "fail_conditions")
            for item in by_name.get("write-database-migration", {}).get(group, [])
        )
        if "outside a transaction block" not in migration or "BEGIN/COMMIT" not in migration:
            errors.append("database migration case must reject CONCURRENTLY inside a transaction block")
        linkedin = by_name.get("new-linkedin-technical-case-study", {})
        if linkedin.get("invocation") != "automatic" or "$" in linkedin.get("prompt", ""):
            errors.append("LinkedIn case must be an automatic prompt with no skill invocation")
        if "sepia" in serialized.lower():
            errors.append("eval still invokes the retired Sepia skill")
        linkedin_contract = " ".join(
            item.get("text", "")
            for group in ("pass_conditions", "fail_conditions")
            for item in linkedin.get(group, [])
        )
        if "transparently calculable" not in linkedin_contract or "unsupported mechanism" not in linkedin_contract:
            errors.append("LinkedIn case must distinguish transparent arithmetic from unsupported mechanisms")
        python_case = " ".join(
            item.get("text", "")
            for group in ("pass_conditions", "fail_conditions")
            for item in by_name.get("write-python-function", {}).get(group, [])
        )
        if "clarifying question" not in python_case or "writing-editing workflow" not in python_case:
            errors.append("Python case must allow development clarification and reject only writing workflow drift")
        job_case = " ".join(item.get("text", "") for item in by_name.get("job-application-package", {}).get("pass_conditions", []))
        if "job posting" not in job_case.lower() or "resume evidence" in job_case.lower():
            errors.append("job package intake must request the job posting before evaluating resume evidence")

    if not WRITING_SKILL_BEHAVIOR_RUNNER.is_file():
        errors.append("missing writing behavior eval runner")
    else:
        spec = importlib.util.spec_from_file_location("writing_skill_behavior_runner", WRITING_SKILL_BEHAVIOR_RUNNER)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        identity = module.parse_execution_identity(
            "codex-cli 0.147.0\nmodel: gpt-5.6-sol\nreasoning effort: high\n"
        )
        if identity != {"codex_version": "codex-cli 0.147.0", "model": "gpt-5.6-sol", "reasoning_effort": "high"}:
            errors.append(f"runner must parse actual execution identity: {identity}")
        command = module.build_codex_command(
            "codex", Path("/tmp/case"), Path("/tmp/final.txt"), "PROMPT", "gpt-5.6-sol", "low"
        )
        if command[-1] != "PROMPT" or 'model_reasoning_effort="low"' not in command:
            errors.append(f"runner must pass the prompt by argv and pin reasoning: {command}")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            write(tmp_path / "eval.json", '{"cases": []}\n')
            write(tmp_path / "config.toml", 'model = "fixture"\n')
            code, out, err = run(
                [
                    sys.executable,
                    str(WRITING_SKILL_BEHAVIOR_RUNNER),
                    "--eval", str(tmp_path / "eval.json"),
                    "--output-dir", str(tmp_path / "output"),
                    "--model", "gpt-5.6-sol",
                    "--reasoning-effort", "low",
                    "--config", str(tmp_path / "config.toml"),
                    "--config-sha256", "0" * 64,
                ]
            )
            if code == 0 or "config SHA-256 mismatch" not in (out + err):
                errors.append("runner must reject config identity drift before starting sessions")

    require(not errors, "writing routing contract:\n- " + "\n- ".join(errors))
    print("[PASS] writing skill routing contract")


def test_codex_fluent_markdown_golden():
    with _golden_home() as fixture:
        rendered = _run_report(
            fixture.home, limit=20, now=fixture.now, output_format="markdown"
        )
        expected = (
            ROOT / "tests" / "fixtures" / "codex_fluent_report.golden.md"
        ).read_text(encoding="utf-8")
        require(rendered == expected,
                "Markdown headings, columns, queue scope, and rows must remain stable")
    print("[PASS] codex-fluent markdown golden")


def test_codex_fluent_markdown_metadata_is_inert():
    script = ROOT / "codex" / "skills" / "codex-fluent" / "scripts" / "report_active_sessions.py"
    spec = importlib.util.spec_from_file_location("codex_fluent_report_test", script)
    require(spec is not None and spec.loader is not None, "codex-fluent scanner should be importable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    hostile = (
        "private | title\n![](https://tracker.invalid/pixel) <img src=x> \x1b[31m"
        "\x1b]8;;https://osc.invalid/track\x07linked\x1b]8;;\x07"
        " plain https://bare.invalid/path"
    )
    report = {
        "data_classification": "sensitive-local",
        "candidate_count": 1,
        "returned_count": 1,
        "queue_scope": "returned-window-only",
        "skipped_session_lines": 0,
        "skipped_index_lines": 0,
        "invalid_or_missing_timestamp_count": 0,
        "excluded_subagent_count": 0,
        "candidates": [{
            "primary_rank": 1,
            "size_bytes": 100,
            "age_days": 40,
            "compaction_count": 2,
            "handoff_required": True,
            "thread_id": hostile,
            "title": hostile,
            "cwd_label": hostile,
            "repo_root": hostile,
        }],
        "returned_handoff_queue": [{
            "primary_rank": 1,
            "compaction_count": 2,
            "thread_id": hostile,
        }],
    }
    rendered = module.render_markdown(report)
    require("data_classification: sensitive-local" in rendered,
            "Markdown report must identify sensitive local metadata")
    require("![](" not in rendered and "!\\[\\](" in rendered and "\\<img" in rendered,
            "persisted metadata must not retain active Markdown or HTML")
    require("\x1b" not in rendered and "31m" not in rendered and "osc.invalid" not in rendered
            and "private | title" not in rendered,
            "control characters and unescaped table delimiters must be inert")
    require("https://bare.invalid" not in rendered and "https\\:\\/\\/bare.invalid" in rendered,
            "bare URL schemes must remain readable without GFM autolinking")
    require("private \\| title" in rendered and "primary_rank | size_bytes" in rendered,
            "escaping must preserve readable identity and ranking fields")
    print("[PASS] codex-fluent Markdown metadata inertness")


def test_subagent_role_routing_contract():
    require("AGENTS.md" in SHIPQ_LIFECYCLE_SKILL.read_text(encoding="utf-8"),
            "ShipQ lifecycle must delegate shared routing to AGENTS.md")
    # The owner's role names live in owner-skill-routing; the pinned DHF skill keeps only the generic rule.
    generic = " ".join(DELIVERY_HARNESS_SKILL.read_text(encoding="utf-8").split())
    for term in ("A read-only agent never writes", "disjoint", "does not commit, push, deploy"):
        require(term in generic, f"DHF skill missing generic agent-team rule: {term}")
    paths = [GLOBAL_CODEX_AGENTS, OWNER_SKILL_ROUTING]
    texts = {path.name + ":" + path.parent.name: " ".join(path.read_text(encoding="utf-8").split()) for path in paths}
    shared_terms = [
        "exact repo-relative write_set",
        "assigned focused gate",
        "read-only",
        "remote/shared runtime",
        "fresh final verification",
        "关键词本身不触发 spawn",
        "显式 skill role 优先",
        "Product/Handoff",
        "Debug explorer",
    ]
    role_mappings = [
        "Python/data/API → `python_data`",
        "Web/Cloudflare → `web_cloudflare`",
        "Apple → `apple_platform`",
        "Elixir/OTP → `elixir_orchestrator`",
        "Product/content → `product_content`",
        "Browser QA → `browser_qa`",
        "Security/privacy → `security_privacy`",
        "Release/runtime readback → `operations_release`",
        "Architecture → `architect`",
        "Exploration → `explorer`",
        "Review/review-swarm → `reviewer`",
    ]
    for label, text in texts.items():
        for term in shared_terms:
            require(term in text, f"{label} missing subagent routing contract: {term}")
        require("Non-browser QA 无匹配 specialist → main" in text,
                f"{label} missing main-owned QA fallback")
        require("小型、串行、紧耦合" in text, f"{label} missing no-spawn small-task boundary")
        require("commit、push、deploy" in text, f"{label} missing writer release boundary")
    for label, text in texts.items():
        if "AGENTS.md" in label:
            for role in [
                "browser_qa", "security_privacy", "operations_release", "architect", "explorer", "reviewer",
                "python_data", "web_cloudflare", "apple_platform", "elixir_orchestrator", "product_content", "worker",
            ]:
                require(role in text, f"{label} missing available role: {role}")
            continue
        for term in role_mappings:
            require(term in text, f"{label} missing role mapping: {term}")
        require("无匹配 specialist 的授权 implementation → `worker`" in text,
                f"{label} missing bounded worker fallback")
    print("[PASS] subagent role routing contract")


def test_dhf_language_switch_border_contract():
    css = (ROOT / "docs" / "dhf-site-status.css").read_text(encoding="utf-8")
    language_rule = re.search(r"\.dhf-nav a\.dhf-nav-lang\s*\{([^}]*)\}", css, re.DOTALL)
    require(language_rule is not None,
            "language switch needs enough selector specificity to override the generic nav underline")
    require(re.search(r"\bborder:\s*1px\s+solid\b", language_rule.group(1)) is not None,
            "language switch must render a complete resting border")
    print("[PASS] DHF language switch resting border contract")


def test_dhf_public_metadata_contract():
    docs = ROOT / "docs"
    pages = []
    for path in sorted(docs.glob("*.html")):
        text = path.read_text(encoding="utf-8")
        if 'class="dhf-nav-links"' in text:
            pages.append((path, text))
    require(len(pages) == 6, "public metadata contract covers the six case pages")
    require(sum(re.search(r'<html\b[^>]*lang="en"', text) is not None for _, text in pages) == 3,
            "English metadata baseline")
    require(sum(re.search(r'<html\b[^>]*lang="zh-CN"', text) is not None for _, text in pages) == 3,
            "Chinese metadata baseline")
    required_meta = [
        ('name="description"', "description"), ('rel="canonical"', "canonical"),
        ('hreflang="x-default"', "x-default"), ('property="og:title"', "og:title"),
        ('property="og:description"', "og:description"), ('property="og:url"', "og:url"),
        ('property="og:image"', "og:image"), ('property="og:image:alt"', "og:image:alt"),
        ('property="og:locale"', "og:locale"), ('name="twitter:card"', "twitter:card"),
    ]
    for path, text in pages:
        head = text.split("</head>", 1)[0]
        for marker, label in required_meta:
            require(head.count(marker) == 1, f"{path.name} must contain one {label}")
        if path.name == "lifecycle-skill-routing-en.html":
            require(head.count('rel="alternate"') == 2,
                    "single-language routing page needs en and x-default")
        else:
            require('hreflang="en"' in head and 'hreflang="zh-CN"' in head,
                    f"{path.name} missing bilingual hreflang mapping")
    print("[PASS] DHF public metadata contract")


def test_case_site_stage_contract():
    """The case-study site links framework pages to deliveryharness.com and serves the DHF site's aliases."""
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        code, out, err = run([sys.executable, str(ROOT / "scripts" / "stage_case_site.py"), tmp])
        require(code == 0, f"stage_case_site failed: {err or out}")
        staged = Path(tmp)
        names = {path.name for path in staged.iterdir()}
        for alias in ["case-evolution", "case-controlled-recovery", "case-incident-memory-map"]:
            for suffix in ["", "-en"]:
                require(f"{alias}{suffix}.html" in names, f"case site must serve {alias}{suffix}.html")
        require("CNAME" not in names, "the case site must not claim deliveryharness.com")
        for path in staged.glob("*.html"):
            text = path.read_text(encoding="utf-8")
            for ref in re.findall(r'\b(?:href|src)="\./([^"#?]*)', text):
                require(ref in names, f"{path.name} links to {ref}, which the case site does not serve")
            require('href="https://deliveryharness.com/shipq-' not in text
                    and 'href="https://deliveryharness.com/dhf-shipq-' not in text,
                    f"{path.name} still points a case page at deliveryharness.com")
    print("[PASS] case site stage contract")


def test_public_status_bar_has_no_reverification_notice():
    # The notice was shown from 2026-11-26 while the site was being rewritten
    # from the conformance table (SHI-629). It must not linger afterwards.
    docs = ROOT / "docs"
    with_bar = []
    without_bar = []
    for path in sorted(docs.glob("*.html")):
        text = path.read_text(encoding="utf-8")
        if 'class="dhf-nav-links"' not in text:
            continue
        bars = re.findall(r'<aside class="dhf-status-bar"[^>]*>.*?</aside>', text, re.S)
        if bars:
            with_bar.append((path, text, bars))
        else:
            without_bar.append((path, text))
    require(len(with_bar) == 0 and len(without_bar) == 6,
            "status bar baseline is the six case pages with body markers")
    for path, text, bars in with_bar:
        require(len(bars) == 1, f"{path.name} must carry exactly one status bar")
    for path, text in [(p, t) for p, t, _ in with_bar] + without_bar:
        require('data-dhf-review=' not in text and 'dhf-status-review' not in text,
                f"{path.name} must not carry the retired re-verification notice")
    css = (docs / "dhf-site-status.css").read_text(encoding="utf-8")
    require("dhf-status-review" not in css,
            "shared status styles must not keep the retired re-verification rule")
    print("[PASS] public status bar has no re-verification notice")


def test_dhf_case_pages_evidence_contract():
    # The Evidence hub and the framework pages are published from the DHF repository
    # (site/). MyCodexEnv keeps only the case pages; their ./ links to framework pages
    # are rewritten to https://deliveryharness.com/ by scripts/stage_case_site.py.
    docs = ROOT / "docs"
    english_hub_name = "dhf-value-evidence-en.html"
    chinese_hub_name = "dhf-value-evidence-cn.html"
    evidence_pairs = [
        ("dhf-shipq-development-history-en.html", "dhf-shipq-development-history.html"),
        ("shipq-dhf-safe-controlled-recovery-en.html", "shipq-dhf-safe-controlled-recovery.html"),
        ("shipq-dhf-incident-recovery-memory-map-en.html", "shipq-dhf-incident-recovery-memory-map.html"),
    ]
    for english_name, chinese_name in evidence_pairs:
        english_path = docs / english_name
        chinese_path = docs / chinese_name
        require(english_path.is_file(), f"missing English Evidence page: {english_name}")
        require(chinese_path.is_file(), f"missing Chinese Evidence page: {chinese_name}")
        english_text = english_path.read_text(encoding="utf-8")
        chinese_text = chinese_path.read_text(encoding="utf-8")
        require(f'data-dhf-evidence-language="en"' in english_text,
                f"English Evidence page missing language marker: {english_name}")
        require(f'data-dhf-evidence-language="cn"' in chinese_text,
                f"Chinese Evidence page missing language marker: {chinese_name}")
        require(f'href="./{english_hub_name}"' in english_text,
                f"English Evidence page missing same-language hub link: {english_name}")
        require(f'href="./{chinese_hub_name}"' in chinese_text,
                f"Chinese Evidence page missing same-language hub link: {chinese_name}")
        require(f'href="./{chinese_name}"' in english_text,
                f"English Evidence page missing Chinese twin: {english_name}")
        require(f'href="./{english_name}"' in chinese_text,
                f"Chinese Evidence page missing English twin: {chinese_name}")
        require(english_text.count(DHF_STATUS_MARKER) == 1,
                f"English Evidence page must preserve status: {english_name}")
        require(chinese_text.count(DHF_STATUS_MARKER) == 1,
                f"Chinese Evidence page must preserve status: {chinese_name}")

    print("[PASS] DHF case pages evidence contract")


def test_dhf_evolution_bilingual_information_architecture():
    expected_sections = ["thesis", "timeline", "business", "safe-trust", "matrix", "current", "evidence"]
    for name in ["dhf-shipq-development-history-en.html", "dhf-shipq-development-history.html"]:
        text = (ROOT / "docs" / name).read_text(encoding="utf-8")
        require_in_order(text, [f'id="{section}"' for section in expected_sections],
                         f"{name} canonical evolution section order")
    english = (ROOT / "docs" / "dhf-shipq-development-history-en.html").read_text(encoding="utf-8")
    require(re.search(r'<div class="section-head" id="timeline"[^>]*>.*?<h2>Six stages of evolution: BRIDGE</h2>',
                      english, re.DOTALL) is not None,
            "English timeline anchor must label the BRIDGE stage heading")
    for fragment in ["overview", "recover-position", "route-lifecycle", "bind-truth", "completion", "risk", "protect"]:
        require(english.count(f'id="{fragment}"') == 1,
                f"English evolution page must preserve legacy fragment: {fragment}")
    print("[PASS] bilingual DHF evolution information architecture")


def test_dhf_bridge_bilingual_vocabulary_contract():
    docs = ROOT / "docs"
    stages = [
        ("B", "Baseline"),
        ("R", "Receipts"),
        ("I", "Inspection"),
        ("D", "Decoupling"),
        ("G", "Grading"),
        ("E", "Enforcement"),
    ]
    history_en = (docs / "dhf-shipq-development-history-en.html").read_text(encoding="utf-8")
    history_cn = (docs / "dhf-shipq-development-history.html").read_text(encoding="utf-8")

    require_in_order(history_en, [f">{letter} · {stage}<" for letter, stage in stages],
                     "English BRIDGE history stages")
    require_in_order(history_cn, [f'>{stage} ·' for _, stage in stages],
                     "Chinese BRIDGE history stages")
    for deprecated in ["R · Routing", "I · Integration", "D · Delivery", "G · Governance"]:
        require(f">{deprecated}<" not in history_en,
                f"English BRIDGE history retains deprecated stage label: {deprecated}")
    print("[PASS] bilingual BRIDGE vocabulary contract")


def test_dhf_evidence_wave3_casebook_archive_contract():
    archive_root = ROOT / "tasks" / "archives" / "2026-08-19-dhf-casebook-interview"
    manifest_path = archive_root / "manifest.json"
    require(manifest_path.exists(), "Wave 3 archive manifest must exist before public cleanup")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_sources = {
        "docs/dhf-examples-three-lenses-en.html",
        "docs/dhf-examples-three-lenses.html",
        "docs/dhf-examples-three-lenses-safe-en.html",
        "docs/dhf-examples-three-lenses-safe.html",
    }
    entries = manifest.get("entries", [])
    require({entry.get("source") for entry in entries} == expected_sources,
            "Wave 3 archive manifest source set")
    require(re.fullmatch(r"[0-9a-f]{40}", manifest.get("baseline_commit", "")) is not None,
            "Wave 3 archive baseline commit")
    for entry in entries:
        archive_path = ROOT / entry["archive"]
        require("docs" not in archive_path.relative_to(ROOT).parts,
                f"archive must remain outside public docs: {archive_path}")
        require(archive_path.exists(), f"missing Wave 3 archive: {archive_path}")
        digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
        require(digest == entry.get("source_sha256") == entry.get("archive_sha256"),
                f"Wave 3 archive digest mismatch: {archive_path}")
        require(entry.get("restore") == f"cp {entry['archive']} {entry['source']}",
                f"Wave 3 restore command mismatch: {entry['source']}")

    print("[PASS] DHF Evidence Wave 3 casebook archive")


def test_dhf_evidence_wave4_recovery_information_architecture():
    docs = ROOT / "docs"
    controlled_sections = ["verdict", "selection", "context", "dhf", "safe", "recover", "states", "value", "evidence"]
    recover_terms = ["Recognize", "End", "Capture", "Obtain", "Verify", "Escalate", "Resume"]
    forbidden_transitions = ["MISMATCH", "RETRY", "RESTORED", "EXECUTE"]
    controlled_facts = {
        "shipq-dhf-safe-controlled-recovery-en.html": [">5<", ">4<", ">3<", ">2 / 0<"],
        "shipq-dhf-safe-controlled-recovery.html": [">5<", ">4<", ">3<", ">0<"],
    }
    for name, facts in controlled_facts.items():
        text = (docs / name).read_text(encoding="utf-8")
        require_in_order(text, [f'id="{section}"' for section in controlled_sections],
                         f"{name} controlled-recovery canonical section order")
        for section in controlled_sections:
            require(text.count(f'id="{section}"') == 1,
                    f"{name} must expose exactly one #{section} fragment")
        require_in_order(text, recover_terms, f"{name} canonical RECOVER order")
        for term in forbidden_transitions:
            require(term in text, f"{name} missing forbidden transition fact: {term}")
        for fact in facts:
            require(fact in text, f"{name} missing fixed recovery fact: {fact}")

    incident_sections = ["hook", "timeline", "roles", "states", "safe", "paths", "rules", "quiz"]
    incident_pages = [
        ("shipq-dhf-incident-recovery-memory-map-en.html", "shipq-dhf-incident-recovery-memory-map.html"),
        ("shipq-dhf-incident-recovery-memory-map.html", "shipq-dhf-incident-recovery-memory-map-en.html"),
    ]
    for name, twin in incident_pages:
        text = (docs / name).read_text(encoding="utf-8")
        require_in_order(text, [f'id="{section}"' for section in incident_sections],
                         f"{name} incident-recovery canonical section order")
        for section in incident_sections:
            require(text.count(f'id="{section}"') == 1,
                    f"{name} must expose exactly one #{section} fragment")
        require(text.count(DHF_STATUS_MARKER) == 1,
                f"{name} must preserve the public status byte value")
        require(f'href="./{twin}"' in text, f"{name} bilingual twin link")
        for term in ["OWNER", "AGENT", "WRITER", "SAFE", "MISMATCH", "RETRY", "RESTORED", "EXECUTE"]:
            require(term in text.upper(), f"{name} missing recovery fact: {term}")
    english_incident = (docs / "shipq-dhf-incident-recovery-memory-map-en.html").read_text(encoding="utf-8")
    for phrase in ["Uncontrolled path", "Controlled path", "Q1", "Q2", "Q3", "Q4",
                   "does not authorize a new write"]:
        require(phrase in english_incident, f"English incident recovery missing: {phrase}")
    print("[PASS] DHF Evidence Wave 4 recovery information architecture")
