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
    require(payload.get("public_nav_count", 0) >= 10, "public nav check should cover both landing pages")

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
    require(LIFECYCLE_SKILL_ROUTING_DOC.exists(), "missing lifecycle skill routing doc")
    require(PUBLIC_INDEX_HTML.exists(), "missing public index HTML guide")
    require(PUBLIC_INDEX_EN_HTML.exists(), "missing English public index HTML guide")
    require(PUBLIC_INDEX_ZH_HTML.exists(), "missing Chinese public index HTML guide")
    require(PAGES_CNAME.read_text(encoding="utf-8").strip() == "deliveryharness.com", "docs/CNAME must contain the canonical domain")
    require(BEGINNER_GUIDE_CN_HTML.exists(), "missing beginner guide HTML")
    require(BEGINNER_GUIDE_EN_HTML.exists(), "missing English beginner guide HTML")
    require(LIFECYCLE_FLOW_HTML.exists(), "missing lifecycle flow HTML guide")
    require(LIFECYCLE_FLOW_EN_HTML.exists(), "missing English lifecycle flow HTML guide")
    require(LIFECYCLE_SKILLS_HTML.exists(), "missing lifecycle skill routing HTML guide")
    require(LIFECYCLE_SKILLS_ZH_STATUS_HTML.exists(), "missing current Chinese skill routing HTML guide")
    require(LIFECYCLE_SKILLS_EN_STATUS_HTML.exists(), "missing current English skill routing HTML guide")
    require(LIFECYCLE_SKILLS_EN_ARCHIVE_HTML.exists(), "missing archived English skill routing HTML guide")
    doc_text = LIFECYCLE_SKILL_ROUTING_DOC.read_text(encoding="utf-8")
    public_index_html = PUBLIC_INDEX_HTML.read_text(encoding="utf-8")
    public_index_en_html = PUBLIC_INDEX_EN_HTML.read_text(encoding="utf-8")
    public_index_zh_html = PUBLIC_INDEX_ZH_HTML.read_text(encoding="utf-8")
    require(public_index_html == public_index_en_html, "English root and compatibility landing pages must match")
    beginner_cn_html = BEGINNER_GUIDE_CN_HTML.read_text(encoding="utf-8")
    beginner_en_html = BEGINNER_GUIDE_EN_HTML.read_text(encoding="utf-8")
    flow_html = LIFECYCLE_FLOW_HTML.read_text(encoding="utf-8")
    flow_en_html = LIFECYCLE_FLOW_EN_HTML.read_text(encoding="utf-8")
    skills_html = LIFECYCLE_SKILLS_HTML.read_text(encoding="utf-8")
    skills_zh_status_html = LIFECYCLE_SKILLS_ZH_STATUS_HTML.read_text(encoding="utf-8")
    skills_en_status_html = LIFECYCLE_SKILLS_EN_STATUS_HTML.read_text(encoding="utf-8")
    skills_en_archive_html = LIFECYCLE_SKILLS_EN_ARCHIVE_HTML.read_text(encoding="utf-8")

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

    html_expectations = {
        LIFECYCLE_FLOW_HTML.name: (
            flow_html,
            [
                'lang="zh-CN"',
                "通用项目生命周期路由流程",
                "flowchart TD",
                "delivery-harness-framework",
                "CONTEXT / ADR",
                "AFK / HITL",
                "feedback loop",
                "harness-agent-brief.md",
                "doc-updater",
                "harness_checkpoint.py",
            ],
        ),
        LIFECYCLE_SKILLS_HTML.name: (
            skills_html,
            [
                'lang="zh-CN"',
                "每个生命周期阶段该用哪个 skill",
                "Skill 与 Helper 映射",
                "flowchart TD",
                "CONTEXT.md",
                "AFK",
                "HITL",
                "feedback loop",
                "harness-agent-brief.md",
                "planner",
                "doc-updater",
                "scripts/verify_codex_env.sh",
            ],
        ),
    }
    for filename, (text, terms) in html_expectations.items():
        for term in terms:
            require(term in text, f"{filename} missing visual guide term: {term}")

    public_index_expectations = {
        PUBLIC_INDEX_HTML.name: (
            public_index_html,
            [
                'lang="en"',
                'href="./index-zh.html"',
                'href="./"',
                "From ambiguous requests",
                "right, fresh, authorized context",
                'data-dhf-chain="simplified"',
                "Core Context Supply Chain",
                "Learn the Framework",
                "Choose by Goal",
                "Status Boundary",
                'aria-label="Engineering Resources"',
                "Canonical English DHF public guide",
            ],
        ),
        PUBLIC_INDEX_EN_HTML.name: (
            public_index_en_html,
            [
                'lang="en"',
                "From ambiguous requests",
                'href="./index-zh.html"',
                'href="./"',
                'href="./delivery-harness-beginner-guide-en.html"',
                'href="./dhf-context-engineering-en.html"',
                'href="./project-lifecycle-harness-flow-en.html"',
                'href="./dhf-governance-decision-flow-en.html"',
                'href="./dhf-architecture-status-en.html"',
                'href="./lifecycle-skill-routing-en.html"',
                "right, fresh, authorized context",
                'data-dhf-chain="simplified"',
                "Core Context Supply Chain",
                "Learn the Framework",
                "Choose by Goal",
                "Status Boundary",
                'aria-label="Engineering Resources"',
                "Canonical English DHF public guide",
            ],
        ),
        PUBLIC_INDEX_ZH_HTML.name: (
            public_index_zh_html,
            [
                'lang="zh-CN"',
                'href="./index-zh.html"',
                'href="./"',
                "正确、最新且获准使用的上下文",
                'data-dhf-chain="simplified"',
                "Core Context Supply Chain",
                "Learn the Framework",
                "Choose by Goal",
                "Status Boundary",
                'aria-label="工程资源"',
                "DHF 中文公开指南",
            ],
        ),
    }
    for filename, (text, terms) in public_index_expectations.items():
        for term in terms:
            require(term in text, f"{filename} missing public entry term: {term}")

    public_learning_sequences = {
        PUBLIC_INDEX_HTML.name: (
            public_index_html,
            [
                "Learn the Framework",
                "Beginner",
                "Memory Map",
                "Context Engineering",
                "Lifecycle",
                "Governance",
                'href="./delivery-harness-beginner-guide-en.html"',
                'href="./dhf-memory-map-en.html"',
                'href="./dhf-context-engineering-en.html"',
                'href="./project-lifecycle-harness-flow-en.html"',
                'href="./dhf-governance-decision-flow-en.html"',
            ],
        ),
        PUBLIC_INDEX_EN_HTML.name: (
            public_index_en_html,
            [
                "Learn the Framework",
                "Beginner",
                "Memory Map",
                "Context Engineering",
                "Lifecycle",
                "Governance",
                'href="./delivery-harness-beginner-guide-en.html"',
                'href="./dhf-memory-map-en.html"',
                'href="./dhf-context-engineering-en.html"',
                'href="./project-lifecycle-harness-flow-en.html"',
                'href="./dhf-governance-decision-flow-en.html"',
            ],
        ),
        PUBLIC_INDEX_ZH_HTML.name: (
            public_index_zh_html,
            [
                "Learn the Framework",
                "Beginner",
                "Memory Map",
                "Context Engineering",
                "Lifecycle",
                "Governance",
                'href="./delivery-harness-beginner-guide-cn.html"',
                'href="./dhf-memory-map.html"',
                'href="./dhf-context-engineering-cn.html"',
                'href="./project-lifecycle-harness-flow-cn.html"',
                'href="./dhf-governance-decision-flow-cn.html"',
            ],
        ),
    }
    for filename, (text, terms) in public_learning_sequences.items():
        for term in terms:
            require(term in text, f"{filename} missing recommended learning sequence term: {term}")
        require_in_order(
            text,
            ["Beginner", "Memory Map", "Context Engineering", "Lifecycle", "Governance"],
            f"{filename} should show the recommended learning sequence",
        )
    require("Chinese-only" not in public_index_en_html, "English public path should be self-contained, not Chinese-only")
    english_sequence_section = public_index_en_html.split('data-dhf-learning-path', 1)[-1].split('</nav>', 1)[0]
    require("delivery-harness-beginner-guide-cn.html" not in english_sequence_section, "English sequence should not point beginner step at Chinese page")
    require("project-lifecycle-harness-flow-cn.html" not in english_sequence_section, "English sequence should not point lifecycle step at Chinese page")

    english_page_expectations = {
        BEGINNER_GUIDE_EN_HTML.name: (
            beginner_en_html,
            [
                'lang="en"',
                "DHF Beginner Guide",
                "What DHF Does",
                "Five-step flow",
                "input request",
                "DHF output",
                "command",
                "exit_code",
                "key_output",
                "timestamp",
                'href="./project-lifecycle-harness-flow-en.html"',
                'href="./project-lifecycle-harness-flow-skills-en-status-style.html"',
                'href="./lifecycle-skill-routing-en.html"',
                "Published by ShipAI.ca as a public DHF reference",
            ],
        ),
        LIFECYCLE_FLOW_EN_HTML.name: (
            flow_en_html,
            [
                'lang="en"',
                "DHF Lifecycle Flow",
                "flowchart TD",
                "Lifecycle Flow",
                "Skill Routing Map",
                "Written Spec",
                "delivery-harness-framework",
                "harness_recover.py",
                "verification evidence",
                'href="./delivery-harness-beginner-guide-en.html"',
                'href="./project-lifecycle-harness-flow-skills-en-status-style.html"',
                'href="./lifecycle-skill-routing-en.html"',
                "Published by ShipAI.ca as a public DHF reference",
            ],
        ),
    }
    for filename, (text, terms) in english_page_expectations.items():
        for term in terms:
            require(term in text, f"{filename} missing English self-contained page term: {term}")

    published_by = "Published by ShipAI.ca as a public DHF reference"
    brand_pages = {
        PUBLIC_INDEX_HTML.name: public_index_html,
        PUBLIC_INDEX_EN_HTML.name: public_index_en_html,
        PUBLIC_INDEX_ZH_HTML.name: public_index_zh_html,
        BEGINNER_GUIDE_CN_HTML.name: beginner_cn_html,
        BEGINNER_GUIDE_EN_HTML.name: beginner_en_html,
        LIFECYCLE_FLOW_HTML.name: flow_html,
        LIFECYCLE_FLOW_EN_HTML.name: flow_en_html,
        LIFECYCLE_SKILLS_EN_STATUS_HTML.name: skills_en_status_html,
        LIFECYCLE_SKILLS_ZH_STATUS_HTML.name: skills_zh_status_html,
        LIFECYCLE_SKILLS_EN_ARCHIVE_HTML.name: skills_en_archive_html,
        LIFECYCLE_SKILLS_HTML.name: skills_html,
    }
    for filename, text in brand_pages.items():
        expected_publisher = "由 ShipAI.ca 发布为公开 DHF 参考" if filename == PUBLIC_INDEX_ZH_HTML.name else published_by
        require(expected_publisher in text, f"{filename} missing ShipAI.ca publisher statement")
        require("brand reference" not in text, f"{filename} should not use ambiguous brand reference wording")

    current_archive_expectations = {
        LIFECYCLE_SKILLS_EN_STATUS_HTML.name: (
            skills_en_status_html,
            ["Current Skill Routing Map", "Primary English Docs", "docs/project-lifecycle-harness-flow-skills-en-status-style.html"],
            "docs/project-lifecycle-harness-flow-skills-en.html",
        ),
        LIFECYCLE_SKILLS_ZH_STATUS_HTML.name: (
            skills_zh_status_html,
            ["当前 Skill Routing Map", "中文文档", "docs/project-lifecycle-harness-flow-skills-zh-status-style.html"],
            "docs/project-lifecycle-harness-flow-skills.html",
        ),
        LIFECYCLE_SKILLS_EN_ARCHIVE_HTML.name: (
            skills_en_archive_html,
            ["Archive Only", "Current Skill Routing Map", "docs/project-lifecycle-harness-flow-skills-en-status-style.html"],
            "",
        ),
        LIFECYCLE_SKILLS_HTML.name: (
            skills_html,
            ["仅归档", "当前 Skill Routing Map", "docs/project-lifecycle-harness-flow-skills-zh-status-style.html"],
            "",
        ),
    }
    for filename, (text, required, forbidden_primary) in current_archive_expectations.items():
        for term in required:
            require(term in text, f"{filename} missing current/archive term: {term}")
        if forbidden_primary:
            primary_section = text.split("Primary English Docs", 1)[-1].split("Chinese Docs", 1)[0]
            require(forbidden_primary not in primary_section, f"{filename} should not list archive map as primary")

    beginner_evidence_terms = [
        "把一次模糊请求变成 DHF 输出",
        "input request",
        "DHF output",
        "command",
        "exit_code",
        "key_output",
        "timestamp",
    ]
    for term in beginner_evidence_terms:
        require(term in beginner_cn_html, f"{BEGINNER_GUIDE_CN_HTML.name} missing beginner evidence example term: {term}")

    handoff_group_expectations = {
        LIFECYCLE_SKILLS_EN_STATUS_HTML.name: (
            skills_en_status_html,
            ["link-groups", "Primary English Docs", "Chinese Docs", "Runtime References", "project-lifecycle-harness-flow-skills-en-status-style.html"],
        ),
        LIFECYCLE_SKILLS_EN_ARCHIVE_HTML.name: (
            skills_en_archive_html,
            ["link-groups", "Primary English Docs", "Chinese Docs", "Runtime References", "project-lifecycle-harness-flow-skills-en-status-style.html"],
        ),
        LIFECYCLE_SKILLS_ZH_STATUS_HTML.name: (
            skills_zh_status_html,
            ["link-groups", "中文文档", "英文文档", "Runtime 参考", "project-lifecycle-harness-flow-skills-zh-status-style.html"],
        ),
        LIFECYCLE_SKILLS_HTML.name: (
            skills_html,
            ["link-groups", "中文文档", "英文文档", "Runtime 参考", "project-lifecycle-harness-flow-skills-zh-status-style.html"],
        ),
        LIFECYCLE_FLOW_HTML.name: (
            flow_html,
            ["中文文档", "英文文档", "Runtime 参考", "Current English Flow Map"],
        ),
    }
    for filename, (text, terms) in handoff_group_expectations.items():
        for term in terms:
            require(term in text, f"{filename} missing grouped handoff term: {term}")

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
        "docs/project-lifecycle-harness-flow-cn.html": LIFECYCLE_FLOW_HTML,
        "docs/project-lifecycle-harness-flow-skills.html": LIFECYCLE_SKILLS_HTML,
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
        "docs/project-lifecycle-harness-flow-cn.html",
        "docs/project-lifecycle-harness-flow-skills.html",
    ]
    for entrypoint in primary_docs:
        entrypoint_text = entrypoint.read_text(encoding="utf-8")
        for target in related_targets:
            if target_paths[target] == entrypoint:
                continue
            require(target in entrypoint_text, f"{entrypoint} should link {target}")

    html_links = {
        LIFECYCLE_FLOW_HTML.name: (
            flow_html,
            [
                'href="./project-lifecycle-harness-flow-skills.html"',
                'href="./lifecycle-skill-routing-en.html"',
                'href="./HARNESS_RUNTIME.md"',
                'href="./AGENT_HARNESS_STATUS.md"',
                'href="./CODEX_ENV_REPRODUCTION.md"',
                'href="./repo-index.md"',
            ],
        ),
        LIFECYCLE_SKILLS_HTML.name: (
            skills_html,
            [
                'href="./project-lifecycle-harness-flow-cn.html"',
                'href="./lifecycle-skill-routing-en.html"',
                'href="./HARNESS_RUNTIME.md"',
                'href="./AGENT_HARNESS_STATUS.md"',
                'href="./CODEX_ENV_REPRODUCTION.md"',
                'href="./repo-index.md"',
            ],
        ),
    }
    for filename, (text, links) in html_links.items():
        for link in links:
            require(link in text, f"{filename} missing related doc link: {link}")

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


def test_public_dhf_information_architecture():
    english_home_paths = [PUBLIC_INDEX_HTML, PUBLIC_INDEX_EN_HTML]
    chinese_home_paths = [PUBLIC_INDEX_ZH_HTML]
    home_paths = english_home_paths + chinese_home_paths
    context_paths = [
        ROOT / "docs" / "dhf-context-engineering-en.html",
        ROOT / "docs" / "dhf-context-engineering-cn.html",
    ]
    memory_paths = [
        ROOT / "docs" / "dhf-memory-map-en.html",
        ROOT / "docs" / "dhf-memory-map.html",
    ]
    current_public_paths = [
        *home_paths,
        *memory_paths,
        *context_paths,
        BEGINNER_GUIDE_EN_HTML,
        BEGINNER_GUIDE_CN_HTML,
        LIFECYCLE_FLOW_EN_HTML,
        LIFECYCLE_FLOW_HTML,
        ROOT / "docs" / "dhf-governance-decision-flow-en.html",
        ROOT / "docs" / "dhf-governance-decision-flow-cn.html",
        ROOT / "docs" / "dhf-protect-seven-components-en.html",
        ROOT / "docs" / "dhf-protect-seven-components-cn.html",
        ROOT / "docs" / "dhf-architecture-status-en.html",
        ROOT / "docs" / "dhf-architecture-status-cn.html",
        LIFECYCLE_SKILLS_EN_STATUS_HTML,
        LIFECYCLE_SKILLS_ZH_STATUS_HTML,
        ROOT / "docs" / "dhf-workflow-skills-en.html",
        ROOT / "docs" / "dhf-workflow-skills-cn.html",
        ROOT / "docs" / "dhf-for-product-and-field-en.html",
        ROOT / "docs" / "dhf-for-product-and-field-cn.html",
        ROOT / "docs" / "dhf-engineering-notes-en.html",
        ROOT / "docs" / "dhf-engineering-notes-cn.html",
        LIFECYCLE_SKILL_ROUTING_HTML,
    ]
    simplified_steps = [
        "Trusted Sources",
        "Session Bearing",
        "Just-in-time Shaping",
        "Permission Decision",
        "Execution Feedback",
        "Checkpoint / Recovery",
    ]
    canonical_steps = [
        "Trusted Sources",
        "Session Bearing",
        "Prompt Shaping",
        "Context Pressure",
        "PreTool Guard",
        "PostTool Evidence",
        "Checkpoint",
    ]

    def primary_nav(text: str, filename: str) -> str:
        match = re.search(r'<nav class="dhf-nav"[^>]*>(.*?)</nav>', text, re.DOTALL)
        require(match is not None, f"{filename} missing primary navigation")
        return match.group(1)

    def marked_chain(text: str, kind: str, filename: str) -> str:
        pattern = rf'<(?P<tag>[a-z][a-z0-9-]*)\b[^>]*data-dhf-chain="{kind}"[^>]*>(?P<body>.*?)</(?P=tag)>'
        matches = list(re.finditer(pattern, text, re.DOTALL | re.IGNORECASE))
        require(len(matches) == 1, f"{filename} should contain exactly one {kind} DHF chain")
        return matches[0].group("body")

    def normalized_home(text: str) -> str:
        text = re.sub(
            r'(<link\s+rel="canonical"\s+href=")[^"]+("\s*/?>)',
            r'\1__CANONICAL__\2',
            text,
        )
        return re.sub(
            r'(<meta\s+property="og:url"\s+content=")[^"]+("\s*/?>)',
            r'\1__OG_URL__\2',
            text,
        )

    for path in current_public_paths:
        text = path.read_text(encoding="utf-8")
        require(
            text.count(DHF_STATUS_MARKER) == 1,
            f"{path.name} must preserve the canonical DHF status attribute",
        )

    for path in english_home_paths:
        text = path.read_text(encoding="utf-8")
        nav = primary_nav(text, path.name)
        require_in_order(
            nav,
            ["Home", "Beginner", "Memory Map", "Context", "Lifecycle", "Governance", "Evidence", "Status"],
            f"{path.name} compact primary navigation order",
        )
        for term in ["Engineering Notes", "Workflow Skills", "Written Spec"]:
            require(term not in nav, f"{path.name} primary navigation should demote {term}")

    for path in chinese_home_paths:
        text = path.read_text(encoding="utf-8")
        nav = primary_nav(text, path.name)
        require_in_order(
            nav,
            ["首页", "新手指南", "记忆地图", "上下文工程", "生命周期", "治理判定", "证据", "架构状态"],
            f"{path.name} compact primary navigation order",
        )
        for term in ["工程笔记", "工作流 Skills", "文字规范"]:
            require(term not in nav, f"{path.name} primary navigation should demote {term}")

    for path in home_paths:
        text = path.read_text(encoding="utf-8")
        require(text.count("<h2") <= 6, f"{path.name} should contain no more than six H2 sections")
        require(
            text.count("data-dhf-primary-cta") == 4,
            f"{path.name} should contain exactly four primary CTAs",
        )
        learning_match = re.search(
            r'<(?P<tag>[a-z][a-z0-9-]*)\b[^>]*data-dhf-learning-path[^>]*>(?P<body>.*?)</(?P=tag)>',
            text,
            re.DOTALL | re.IGNORECASE,
        )
        require(learning_match is not None, f"{path.name} missing marked learning path")
        require_in_order(
            learning_match.group("body"),
            ["Beginner", "Memory Map", "Context Engineering", "Lifecycle", "Governance"],
            f"{path.name} learning path order",
        )
        require(learning_match.group("body").count('class="sequence-step"') == 5,
                f"{path.name} learning path must contain five steps")
        chain = marked_chain(text, "simplified", path.name)
        require_in_order(chain, simplified_steps, f"{path.name} simplified DHF chain order")
        require("dhf-context-engineering-" in chain, f"{path.name} simplified chain should link to Context Engineering")

    for path in context_paths:
        text = path.read_text(encoding="utf-8")
        for term in [
            "finite box",
            "Access",
            "Institutional Knowledge",
            "Tooling",
            "Hook",
            "Skill",
            "Sub-agent",
            "MCP",
            "Memory",
            "Context",
            "Checkpoint",
            "Evidence",
            'data-capability-state="current"',
            'data-capability-state="planned"',
        ]:
            require(term in text, f"{path.name} missing context engineering concept: {term}")
        chain = marked_chain(text, "canonical", path.name)
        require_in_order(chain, canonical_steps, f"{path.name} canonical DHF chain order")

    all_chain_markers: list[tuple[str, str]] = []
    for path in current_public_paths:
        text = path.read_text(encoding="utf-8")
        markers = re.findall(r'data-dhf-chain="([^"]+)"', text)
        all_chain_markers.extend((path.name, marker) for marker in markers)
        outside = re.sub(
            r'<(?P<tag>[a-z][a-z0-9-]*)\b[^>]*data-dhf-chain="(?:simplified|canonical)"[^>]*>.*?</(?P=tag)>',
            "",
            text,
            flags=re.DOTALL | re.IGNORECASE,
        )
        require(
            "data-dhf-chain-step" not in outside,
            f"{path.name} renders DHF chain steps outside a marked container",
        )
    require(
        all(marker in {"simplified", "canonical"} for _, marker in all_chain_markers),
        "public pages must not introduce a third DHF chain form",
    )
    require(
        len(all_chain_markers) == 5,
        "the DHF supply chain should appear only on three home pages and two Context pages",
    )

    require(
        normalized_home(PUBLIC_INDEX_HTML.read_text(encoding="utf-8"))
        == normalized_home(PUBLIC_INDEX_EN_HTML.read_text(encoding="utf-8")),
        "index.html and index-en.html should differ only in canonical and og:url values",
    )

    path_expectations = {
        "delivery-harness-beginner-guide-en.html": [
            "./dhf-memory-map-en.html",
            "./dhf-context-engineering-en.html",
        ],
        "delivery-harness-beginner-guide-cn.html": [
            "./dhf-memory-map.html",
            "./dhf-context-engineering-cn.html",
        ],
        "dhf-context-engineering-en.html": [
            "./dhf-memory-map-en.html",
            "./project-lifecycle-harness-flow-en.html",
        ],
        "dhf-context-engineering-cn.html": [
            "./dhf-memory-map.html",
            "./project-lifecycle-harness-flow-cn.html",
        ],
        "project-lifecycle-harness-flow-en.html": [
            "./dhf-context-engineering-en.html",
            "./dhf-governance-decision-flow-en.html",
        ],
        "project-lifecycle-harness-flow-cn.html": [
            "./dhf-context-engineering-cn.html",
            "./dhf-governance-decision-flow-cn.html",
        ],
        "dhf-governance-decision-flow-en.html": [
            "./project-lifecycle-harness-flow-en.html",
            "./lifecycle-skill-routing-en.html",
        ],
        "dhf-governance-decision-flow-cn.html": [
            "./project-lifecycle-harness-flow-cn.html",
            "./lifecycle-skill-routing-en.html",
        ],
    }
    for filename, hrefs in path_expectations.items():
        text = (ROOT / "docs" / filename).read_text(encoding="utf-8")
        match = re.search(
            r'<(?P<tag>[a-z][a-z0-9-]*)\b[^>]*data-dhf-path-links[^>]*>(?P<body>.*?)</(?P=tag)>',
            text,
            re.DOTALL | re.IGNORECASE,
        )
        require(match is not None, f"{filename} missing marked learning-path links")
        require_in_order(match.group("body"), hrefs, f"{filename} previous/next learning path")
    chinese_governance = (ROOT / "docs" / "dhf-governance-decision-flow-cn.html").read_text(encoding="utf-8")
    require(
        "技能路由（英文）" in chinese_governance,
        "Chinese Governance should disclose the English-only Skill Routing destination",
    )

    english_current_paths = [
        PUBLIC_INDEX_HTML,
        PUBLIC_INDEX_EN_HTML,
        BEGINNER_GUIDE_EN_HTML,
        memory_paths[0],
        context_paths[0],
        LIFECYCLE_FLOW_EN_HTML,
        ROOT / "docs" / "dhf-governance-decision-flow-en.html",
        ROOT / "docs" / "dhf-value-evidence-en.html",
        ROOT / "docs" / "dhf-protect-seven-components-en.html",
        ROOT / "docs" / "dhf-architecture-status-en.html",
        LIFECYCLE_SKILLS_EN_STATUS_HTML,
        ROOT / "docs" / "dhf-workflow-skills-en.html",
        ROOT / "docs" / "dhf-for-product-and-field-en.html",
        ROOT / "docs" / "dhf-engineering-notes-en.html",
        LIFECYCLE_SKILL_ROUTING_HTML,
    ]
    chinese_current_paths = [
        PUBLIC_INDEX_ZH_HTML,
        BEGINNER_GUIDE_CN_HTML,
        memory_paths[1],
        context_paths[1],
        LIFECYCLE_FLOW_HTML,
        ROOT / "docs" / "dhf-governance-decision-flow-cn.html",
        ROOT / "docs" / "dhf-value-evidence-cn.html",
        ROOT / "docs" / "dhf-protect-seven-components-cn.html",
        ROOT / "docs" / "dhf-architecture-status-cn.html",
        LIFECYCLE_SKILLS_ZH_STATUS_HTML,
        ROOT / "docs" / "dhf-workflow-skills-cn.html",
        ROOT / "docs" / "dhf-for-product-and-field-cn.html",
        ROOT / "docs" / "dhf-engineering-notes-cn.html",
    ]
    current_hrefs = {
        "index.html": "./",
        "index-en.html": "./",
        "index-zh.html": "./index-zh.html",
        "delivery-harness-beginner-guide-en.html": "./delivery-harness-beginner-guide-en.html",
        "delivery-harness-beginner-guide-cn.html": "./delivery-harness-beginner-guide-cn.html",
        "dhf-memory-map-en.html": "./dhf-memory-map-en.html",
        "dhf-memory-map.html": "./dhf-memory-map.html",
        "dhf-context-engineering-en.html": "./dhf-context-engineering-en.html",
        "dhf-context-engineering-cn.html": "./dhf-context-engineering-cn.html",
        "project-lifecycle-harness-flow-en.html": "./project-lifecycle-harness-flow-en.html",
        "project-lifecycle-harness-flow-cn.html": "./project-lifecycle-harness-flow-cn.html",
        "dhf-governance-decision-flow-en.html": "./dhf-governance-decision-flow-en.html",
        "dhf-governance-decision-flow-cn.html": "./dhf-governance-decision-flow-cn.html",
        "dhf-value-evidence-en.html": "./dhf-value-evidence-en.html",
        "dhf-value-evidence-cn.html": "./dhf-value-evidence-cn.html",
        "dhf-architecture-status-en.html": "./dhf-architecture-status-en.html",
        "dhf-architecture-status-cn.html": "./dhf-architecture-status-cn.html",
    }
    language_twins = {
        "index.html": "./index-zh.html",
        "index-en.html": "./index-zh.html",
        "index-zh.html": "./",
        "delivery-harness-beginner-guide-en.html": "./delivery-harness-beginner-guide-cn.html",
        "delivery-harness-beginner-guide-cn.html": "./delivery-harness-beginner-guide-en.html",
        "dhf-memory-map-en.html": "./dhf-memory-map.html",
        "dhf-memory-map.html": "./dhf-memory-map-en.html",
        "dhf-context-engineering-en.html": "./dhf-context-engineering-cn.html",
        "dhf-context-engineering-cn.html": "./dhf-context-engineering-en.html",
        "project-lifecycle-harness-flow-en.html": "./project-lifecycle-harness-flow-cn.html",
        "project-lifecycle-harness-flow-cn.html": "./project-lifecycle-harness-flow-en.html",
        "dhf-governance-decision-flow-en.html": "./dhf-governance-decision-flow-cn.html",
        "dhf-governance-decision-flow-cn.html": "./dhf-governance-decision-flow-en.html",
        "dhf-value-evidence-en.html": "./dhf-value-evidence-cn.html",
        "dhf-value-evidence-cn.html": "./dhf-value-evidence-en.html",
        "dhf-protect-seven-components-en.html": "./dhf-protect-seven-components-cn.html",
        "dhf-protect-seven-components-cn.html": "./dhf-protect-seven-components-en.html",
        "dhf-architecture-status-en.html": "./dhf-architecture-status-cn.html",
        "dhf-architecture-status-cn.html": "./dhf-architecture-status-en.html",
        "project-lifecycle-harness-flow-skills-en-status-style.html": "./project-lifecycle-harness-flow-skills-zh-status-style.html",
        "project-lifecycle-harness-flow-skills-zh-status-style.html": "./project-lifecycle-harness-flow-skills-en-status-style.html",
        "dhf-workflow-skills-en.html": "./dhf-workflow-skills-cn.html",
        "dhf-workflow-skills-cn.html": "./dhf-workflow-skills-en.html",
        "dhf-for-product-and-field-en.html": "./dhf-for-product-and-field-cn.html",
        "dhf-for-product-and-field-cn.html": "./dhf-for-product-and-field-en.html",
        "dhf-engineering-notes-en.html": "./dhf-engineering-notes-cn.html",
        "dhf-engineering-notes-cn.html": "./dhf-engineering-notes-en.html",
        "lifecycle-skill-routing-en.html": "./index-zh.html",
    }

    for path, labels, demoted in [
        (path, ["Home", "Beginner", "Memory Map", "Context", "Lifecycle", "Governance", "Evidence", "Status"], ["Skill Routing", "Workflow Skills", "PROTECT", "PM &amp; FDE", "Engineering Notes", "Written Spec"])
        for path in english_current_paths
    ] + [
        (path, ["首页", "新手指南", "记忆地图", "上下文工程", "生命周期", "治理判定", "证据", "架构状态"], ["Skill 路由", "工作流 Skills", "PROTECT", "产品与交付", "工程笔记", "文字规范"])
        for path in chinese_current_paths
    ]:
        text = path.read_text(encoding="utf-8")
        nav = primary_nav(text, path.name)
        links_match = re.search(r'<div class="dhf-nav-links"[^>]*>(.*?)</div>', nav, re.DOTALL)
        require(links_match is not None, f"{path.name} missing compact nav link container")
        links = links_match.group(1)
        require_in_order(links, labels, f"{path.name} compact navigation order")
        require(links.count("<a ") == 8, f"{path.name} compact navigation should contain eight content links")
        for term in demoted:
            require(term not in links, f"{path.name} primary navigation should demote {term}")
        expected_current = current_hrefs.get(path.name)
        expected_count = 1 if expected_current else 0
        require(nav.count('aria-current="page"') == expected_count, f"{path.name} aria-current count")
        if expected_current:
            require(
                re.search(rf'href="{re.escape(expected_current)}"[^>]*aria-current="page"', links) is not None,
                f"{path.name} aria-current should identify its primary route",
            )
        require(
            f'href="{language_twins[path.name]}"' in nav,
            f"{path.name} missing its language destination",
        )

    print("[PASS] public DHF information architecture")


def test_dhf_language_switch_border_contract():
    css = (ROOT / "docs" / "dhf-site-status.css").read_text(encoding="utf-8")
    language_rule = re.search(r"\.dhf-nav a\.dhf-nav-lang\s*\{([^}]*)\}", css, re.DOTALL)
    require(language_rule is not None,
            "language switch needs enough selector specificity to override the generic nav underline")
    require(re.search(r"\bborder:\s*1px\s+solid\b", language_rule.group(1)) is not None,
            "language switch must render a complete resting border")
    print("[PASS] DHF language switch resting border contract")


def test_dhf_source_repository_link_contract():
    # Every public page links the open-source DHF repository from the sticky
    # global navigation, and each homepage carries one prominent repository
    # callout. The repository link sits outside .dhf-nav-links so the
    # eight-route compact navigation contract is unchanged.
    docs = ROOT / "docs"
    repo = "https://github.com/bryanzk/delivery-harness-framework"
    pages = []
    for path in sorted(docs.glob("*.html")):
        text = path.read_text(encoding="utf-8")
        if 'class="dhf-nav-links"' in text:
            pages.append((path, text))
    require(len(pages) == 50, "source repository link contract requires the 50-page baseline")
    for path, text in pages:
        nav_match = re.search(r'<nav class="dhf-nav"[^>]*>(.*?)</nav>', text, re.DOTALL)
        require(nav_match is not None, f"{path.name} missing global navigation")
        nav = nav_match.group(1)
        repo_links = re.findall(r'<a class="dhf-nav-repo" href="([^"]+)"[^>]*aria-label="[^"]+"', nav)
        require(repo_links == [repo], f"{path.name} global navigation must link the DHF repository once")
        links_match = re.search(r'<div class="dhf-nav-links"[^>]*>(.*?)</div>', nav, re.DOTALL)
        require(links_match is not None and "dhf-nav-repo" not in links_match.group(1),
                f"{path.name} repository link must stay outside the compact route list")
    for name in ["index.html", "index-en.html", "index-zh.html"]:
        text = (docs / name).read_text(encoding="utf-8")
        require(text.count("data-dhf-repo-callout") == 1, f"{name} must carry one repository callout")
        require(re.search(rf'data-dhf-repo-callout href="{re.escape(repo)}"', text) is not None,
                f"{name} repository callout must point at the DHF repository")
    css = (docs / "dhf-site-status.css").read_text(encoding="utf-8")
    rule = re.search(r"\.dhf-nav a\.dhf-nav-repo\s*\{([^}]*)\}", css, re.DOTALL)
    require(rule is not None and re.search(r"min-height:\s*44px\s*!important", rule.group(1)),
            "repository link must preserve a 44px touch target")
    print("[PASS] DHF source repository link contract")


def test_dhf_public_truth_contract():
    docs = ROOT / "docs"
    status_pages = [docs / "dhf-architecture-status-en.html", docs / "dhf-architecture-status-cn.html"]
    combined = "\n".join(path.read_text(encoding="utf-8") for path in status_pages)
    for stale in ["remains a working-tree change", "Not performed in this task", "仍是 working-tree 变更", "尚未提交"]:
        require(stale not in combined, f"public Status retains stale claim: {stale}")
    require("Local runtime parity: verified 2026-08-10" in combined,
            "runtime parity date must remain independent from the public status date")
    public_pages = []
    for path in sorted(docs.glob("*.html")):
        text = path.read_text(encoding="utf-8")
        if 'class="dhf-nav-links"' in text:
            public_pages.append((path, text))
    require(len(public_pages) == 50, "public truth contract requires the 50-page baseline")
    for path, text in public_pages:
        require(text.count(DHF_STATUS_MARKER) == 1,
                f"{path.name} must carry the {DHF_STATUS_DATE} public status date exactly once")
    internal_pattern = re.compile(r"(?:docs|scripts)/[A-Za-z0-9_./@*-]+|~/\.codex|test_runner\.py|harness_[a-z_]+\.py")
    for name in ["index.html", "index-en.html", "index-zh.html",
                 "delivery-harness-beginner-guide-en.html", "delivery-harness-beginner-guide-cn.html"]:
        body = (docs / name).read_text(encoding="utf-8").split("<body", 1)[1]
        visible = re.sub(r"<details\b.*?</details>", "", body, flags=re.DOTALL | re.IGNORECASE)
        require(internal_pattern.search(visible) is None,
                f"{name} exposes implementation paths outside Implementation details")
    print("[PASS] DHF public truth contract")


def test_dhf_public_metadata_contract():
    docs = ROOT / "docs"
    pages = []
    for path in sorted(docs.glob("*.html")):
        text = path.read_text(encoding="utf-8")
        if 'class="dhf-nav-links"' in text:
            pages.append((path, text))
    require(len(pages) == 50, "public metadata contract requires 50 pages")
    require(sum(re.search(r'<html\b[^>]*lang="en"', text) is not None for _, text in pages) == 26,
            "English metadata baseline")
    require(sum(re.search(r'<html\b[^>]*lang="zh-CN"', text) is not None for _, text in pages) == 24,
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


def test_dhf_core_bilingual_parity_contract():
    docs = ROOT / "docs"
    def section_ids(name):
        text = (docs / name).read_text(encoding="utf-8")
        return re.findall(r'<(?:section|header)\b[^>]*\bid="([^"]+)"', text)
    require(section_ids("delivery-harness-beginner-guide-en.html") ==
            section_ids("delivery-harness-beginner-guide-cn.html"),
            "Beginner twins must expose the same semantic sections")
    require(section_ids("project-lifecycle-harness-flow-en.html") ==
            section_ids("project-lifecycle-harness-flow-cn.html"),
            "Lifecycle twins must expose the same semantic sections")
    for english, chinese in [
        ("dhf-memory-map-en.html", "dhf-memory-map.html"),
        ("dhf-context-engineering-en.html", "dhf-context-engineering-cn.html"),
    ]:
        require(section_ids(english) == section_ids(chinese), f"{english} semantic section parity")
    for english, chinese, marker in [
        ("dhf-value-evidence-en.html", "dhf-value-evidence-cn.html", "data-dhf-evidence-section"),
    ]:
        e = re.findall(rf'{marker}="([^"]+)"', (docs / english).read_text(encoding="utf-8"))
        c = re.findall(rf'{marker}="([^"]+)"', (docs / chinese).read_text(encoding="utf-8"))
        require(e == c, f"{english} marked section parity")
    print("[PASS] DHF core bilingual parity contract")


def test_dhf_touch_target_contract():
    css = (ROOT / "docs" / "dhf-site-status.css").read_text(encoding="utf-8")
    language = re.search(r"\.dhf-nav a\.dhf-nav-lang\s*\{([^}]*)\}", css, re.DOTALL)
    require(language is not None and re.search(r"min-height:\s*44px\s*!important", language.group(1)),
            "language switch must preserve a 44px touch target")
    for name in ["dhf-memory-map-en.html", "dhf-memory-map.html"]:
        text = (ROOT / "docs" / name).read_text(encoding="utf-8")
        require(re.search(r"\.island-nav a\{[^}]*min-height:44px", text),
                f"{name} section navigation must preserve a 44px touch target")
    print("[PASS] DHF touch target contract")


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
    require(len(with_bar) == 30 and len(without_bar) == 20,
            "status bar baseline is 30 status-bar pages and 20 body-marker pages")
    for path, text, bars in with_bar:
        require(len(bars) == 1, f"{path.name} must carry exactly one status bar")
    for path, text in [(p, t) for p, t, _ in with_bar] + without_bar:
        require('data-dhf-review=' not in text and 'dhf-status-review' not in text,
                f"{path.name} must not carry the retired re-verification notice")
    css = (docs / "dhf-site-status.css").read_text(encoding="utf-8")
    require("dhf-status-review" not in css,
            "shared status styles must not keep the retired re-verification rule")
    print("[PASS] public status bar has no re-verification notice")


def test_public_dhf_architecture_status_alignment():
    english_pages = [
        "index.html",
        "index-en.html",
        "delivery-harness-beginner-guide-en.html",
        "dhf-memory-map-en.html",
        "dhf-for-product-and-field-en.html",
        "dhf-engineering-notes-en.html",
        "lifecycle-skill-routing-en.html",
        "project-lifecycle-harness-flow-en.html",
        "project-lifecycle-harness-flow-skills-en-status-style.html",
        "dhf-workflow-skills-en.html",
        "project-lifecycle-harness-flow-skills-en.html",
        "dhf-architecture-status-en.html",
        "dhf-context-engineering-en.html",
    ]
    chinese_pages = [
        "index-zh.html",
        "delivery-harness-beginner-guide-cn.html",
        "dhf-memory-map.html",
        "dhf-for-product-and-field-cn.html",
        "dhf-engineering-notes-cn.html",
        "project-lifecycle-harness-flow-cn.html",
        "project-lifecycle-harness-flow-skills-zh-status-style.html",
        "dhf-workflow-skills-cn.html",
        "project-lifecycle-harness-flow-skills.html",
        "dhf-architecture-status-cn.html",
        "dhf-context-engineering-cn.html",
    ]
    for filename in english_pages + chinese_pages:
        path = ROOT / "docs" / filename
        require(path.is_file(), f"public DHF page missing: {filename}")
        text = path.read_text(encoding="utf-8")
        require('href="./dhf-site-status.css' in text,
                f"public DHF page missing shared status styles: {filename}")
        require(DHF_STATUS_MARKER in text,
                f"public DHF page missing current status marker: {filename}")
        expected_status = (
            "./dhf-architecture-status-en.html"
            if filename in english_pages
            else "./dhf-architecture-status-cn.html"
        )
        require(expected_status in text,
                f"public DHF page missing canonical architecture status link: {filename}")

    english_status = (ROOT / "docs" / "dhf-architecture-status-en.html").read_text(encoding="utf-8")
    chinese_status = (ROOT / "docs" / "dhf-architecture-status-cn.html").read_text(encoding="utf-8")
    english_context = (ROOT / "docs" / "dhf-context-engineering-en.html").read_text(encoding="utf-8")
    chinese_context = (ROOT / "docs" / "dhf-context-engineering-cn.html").read_text(encoding="utf-8")
    # The status page names the release this repository takes the DHF core from.
    # The tag is read from the pin, so a pin bump that leaves the page behind fails here.
    dhf_pin = json.loads((ROOT / "docs" / "dhf-core-pin.json").read_text(encoding="utf-8"))["pin"]
    release_url = f'https://github.com/{dhf_pin["repository"]}/releases/tag/{dhf_pin["release"]}'
    for status_text, language in ((english_status, "English"), (chinese_status, "Chinese")):
        require(release_url in status_text and f'https://github.com/{dhf_pin["repository"]}"' in status_text,
                f"{language} DHF status page must link the source repository and the pinned release {dhf_pin['release']}: {release_url}")
        for stale in ("not published", "尚未发布", "No independent release", "还没有独立发布"):
            require(stale not in status_text, f"{language} DHF status page still says the independent core is unreleased: {stale}")
    for term in [
        "Source available is not runtime active",
        "Local runtime parity: verified 2026-08-10",
        f"Independent DHF core: released as {dhf_pin['release']}",
        "compaction_probe.py",
        "session_bearing.py",
        "harness_ledger.py",
        "harness_transition.py",
        "harness_eval.py",
    ]:
        require(term in english_status, f"English DHF status page missing truth boundary: {term}")
    for term in [
        "源码存在不等于运行时已激活",
        "本机运行时一致性：已于 2026-08-10 验证",
        f"独立 DHF 核心：已发布 {dhf_pin['release']}",
        "compaction_probe.py",
        "session_bearing.py",
        "harness_ledger.py",
        "harness_transition.py",
        "harness_eval.py",
    ]:
        require(term in chinese_status, f"Chinese DHF status page missing truth boundary: {term}")

    for term in [
        "Session Bearing",
        "PreTool Guard",
        "PostTool Evidence",
        "Recovery restores facts, not permission",
        'data-capability-state="current"',
        'data-capability-state="planned"',
    ]:
        require(term in english_context, f"English context engineering page missing contract: {term}")
    for term in [
        "Session Bearing",
        "PreTool Guard",
        "PostTool Evidence",
        "恢复事实不等于恢复权限",
        'data-capability-state="current"',
        'data-capability-state="planned"',
    ]:
        require(term in chinese_context, f"Chinese context engineering page missing contract: {term}")
    require("dhf-context-engineering-cn.html" in english_context and
            "dhf-context-engineering-en.html" in chinese_context,
            "context engineering pages must link to their language twin")
    for filename in ["index.html", "index-en.html", "delivery-harness-beginner-guide-en.html", "project-lifecycle-harness-flow-en.html", "dhf-engineering-notes-en.html", "dhf-architecture-status-en.html"]:
        require("./dhf-context-engineering-en.html" in (ROOT / "docs" / filename).read_text(encoding="utf-8"),
                f"English public page missing context engineering link: {filename}")
    for filename in ["index-zh.html", "delivery-harness-beginner-guide-cn.html", "project-lifecycle-harness-flow-cn.html", "dhf-engineering-notes-cn.html", "dhf-architecture-status-cn.html"]:
        require("./dhf-context-engineering-cn.html" in (ROOT / "docs" / filename).read_text(encoding="utf-8"),
                f"Chinese public page missing context engineering link: {filename}")
    public_markdown = [
        "LIFECYCLE_SKILL_ROUTING.md",
        "HARNESS_RUNTIME.md",
        "AGENT_HARNESS_STATUS.md",
        "CODEX_ENV_REPRODUCTION.md",
        "repo-index.md",
    ]
    for filename in public_markdown:
        text = (ROOT / "docs" / filename).read_text(encoding="utf-8")
        require("DHF_PUBLIC_STATUS_V1" in text,
                f"public Markdown page missing status contract marker: {filename}")
        require("dhf-architecture-status-en.html" in text and "dhf-architecture-status-cn.html" in text,
                f"public Markdown page missing bilingual status links: {filename}")

    routing_markdown = LIFECYCLE_SKILL_ROUTING_DOC.read_text(encoding="utf-8")
    routing_html = LIFECYCLE_SKILL_ROUTING_HTML.read_text(encoding="utf-8")
    source_headings = [
        line.lstrip("#").strip()
        for line in routing_markdown.splitlines()
        if line.startswith("#")
    ]
    require(source_headings, "lifecycle routing Markdown should contain headings")
    for heading in source_headings:
        require(
            f">{heading}</h" in routing_html,
            f"rendered lifecycle routing HTML missing source heading: {heading}",
        )

    print("[PASS] public DHF architecture status alignment")


def test_dhf_models_and_patterns_information_architecture():
    docs = ROOT / "docs"
    memory_page = (docs / "dhf-best-care-recover.html").read_text(encoding="utf-8")
    require("data-dhf-models-hub" not in memory_page,
            "legacy Models & Patterns page must not remain a public hub")
    require('data-dhf-evidence-language="cn"' in memory_page,
            "legacy Models & Patterns page must become the Chinese memory aid")
    require('href="./dhf-value-evidence-cn.html"' in memory_page,
            "Chinese memory aid missing Evidence hub link")
    require('href="./dhf-best-care-recover-en.html"' in memory_page,
            "Chinese memory aid missing English twin")
    print("[PASS] legacy Models & Patterns page migrated to Evidence")


def test_dhf_memory_map_bilingual_information_architecture():
    docs = ROOT / "docs"
    pages = {"en": docs / "dhf-memory-map-en.html", "cn": docs / "dhf-memory-map.html"}
    expected = {
        "en": {
            "labels": ["Home", "Beginner", "Memory Map", "Context", "Lifecycle", "Governance", "Evidence", "Status"],
            "hrefs": ["./", "./delivery-harness-beginner-guide-en.html", "./dhf-memory-map-en.html",
                      "./dhf-context-engineering-en.html", "./project-lifecycle-harness-flow-en.html",
                      "./dhf-governance-decision-flow-en.html", "./dhf-value-evidence-en.html",
                      "./dhf-architecture-status-en.html"],
            "twin": "./dhf-memory-map.html",
        },
        "cn": {
            "labels": ["首页", "新手指南", "记忆地图", "上下文工程", "生命周期", "治理判定", "证据", "架构状态"],
            "hrefs": ["./index-zh.html", "./delivery-harness-beginner-guide-cn.html", "./dhf-memory-map.html",
                      "./dhf-context-engineering-cn.html", "./project-lifecycle-harness-flow-cn.html",
                      "./dhf-governance-decision-flow-cn.html", "./dhf-value-evidence-cn.html",
                      "./dhf-architecture-status-cn.html"],
            "twin": "./dhf-memory-map-en.html",
        },
    }
    anchors = ["overview", "cap", "bridge", "aircraft", "safe", "protect", "recover", "trust", "recall"]

    texts = {}
    for language, path in pages.items():
        require(path.is_file(), f"missing {language} DHF Memory Map")
        text = path.read_text(encoding="utf-8")
        texts[language] = text
        require(text.count('class="dhf-nav"') == 1, f"{path.name} must contain one global navigation")
        nav_match = re.search(r'<nav class="dhf-nav"[^>]*>(.*?)</nav>', text, re.DOTALL)
        require(nav_match is not None, f"{path.name} missing global navigation")
        links_match = re.search(r'<div class="dhf-nav-links"[^>]*>(.*?)</div>', nav_match.group(1), re.DOTALL)
        require(links_match is not None, f"{path.name} missing global navigation links")
        links = links_match.group(1)
        require_in_order(links, expected[language]["labels"], f"{path.name} global navigation order")
        require(re.findall(r'href="([^"]+)"', links) == expected[language]["hrefs"],
                f"{path.name} global navigation hrefs drifted")
        require(links.count("<a ") == 8, f"{path.name} global navigation must contain eight content links")
        require(links.count('aria-current="page"') == 1,
                f"{path.name} must mark exactly one current global route")
        memory_href = expected[language]["hrefs"][2]
        require(re.search(rf'href="{re.escape(memory_href)}"[^>]*aria-current="page"', links) is not None,
                f"{path.name} must mark Memory Map as current")
        require(f'href="{expected[language]["twin"]}"' in nav_match.group(1),
                f"{path.name} missing language twin")
        require(text.count(DHF_STATUS_MARKER) == 1,
                f"{path.name} must preserve the canonical DHF status attribute")
        require(text.count(f'data-dhf-memory-map-language="{language}"') == 1,
                f"{path.name} missing language marker")
        require(text.count('class="island-nav"') == 1,
                f"{path.name} must contain one section navigation")
        for anchor in anchors:
            require(text.count(f'id="{anchor}"') == 1, f"{path.name} missing section anchor: {anchor}")
            require(f'href="#{anchor}"' in text, f"{path.name} section navigation missing target: {anchor}")

    extract = lambda tag, text: re.search(rf'<{tag}>(.*?)</{tag}>', text, re.DOTALL).group(1)
    require(extract("style", texts["en"]) == extract("style", texts["cn"]),
            "Memory Map pages must share one CSS structure")
    require(extract("script", texts["en"]) == extract("script", texts["cn"]),
            "Memory Map pages must share one script structure")
    print("[PASS] bilingual DHF Memory Map information architecture")


def test_dhf_value_evidence_information_architecture():
    docs = ROOT / "docs"
    english_hub_name = "dhf-value-evidence-en.html"
    chinese_hub_name = "dhf-value-evidence-cn.html"
    english_hub_path = docs / english_hub_name
    chinese_hub_path = docs / chinese_hub_name

    require(english_hub_path.is_file(), "missing English DHF Value & Evidence hub")
    require(chinese_hub_path.is_file(), "missing Chinese DHF Value & Evidence hub")
    english_hub = english_hub_path.read_text(encoding="utf-8")
    chinese_hub = chinese_hub_path.read_text(encoding="utf-8")

    require(english_hub.count('data-dhf-evidence-hub="en"') == 1,
            "English Evidence hub marker must be unique")
    require(chinese_hub.count('data-dhf-evidence-hub="cn"') == 1,
            "Chinese Evidence hub marker must be unique")
    require('data-dhf-models-hub' not in english_hub + chinese_hub,
            "Evidence hubs must not retain the Models & Patterns hub marker")
    require(f'href="./{chinese_hub_name}"' in english_hub,
            "English Evidence hub missing Chinese language twin")
    require(f'href="./{english_hub_name}"' in chinese_hub,
            "Chinese Evidence hub missing English language twin")
    for filename, text, label, target in [
        (english_hub_name, english_hub, "Evidence", english_hub_name),
        (chinese_hub_name, chinese_hub, "证据", chinese_hub_name),
    ]:
        nav_match = re.search(r'<nav class="dhf-nav"[^>]*>(.*?)</nav>', text, re.DOTALL)
        require(nav_match is not None, f"{filename} missing global navigation")
        links_match = re.search(r'<div class="dhf-nav-links"[^>]*>(.*?)</div>', nav_match.group(1), re.DOTALL)
        require(links_match is not None, f"{filename} missing global navigation links")
        links = links_match.group(1)
        require(links.count("<a ") == 8, f"{filename} global navigation must contain eight content links")
        require(
            re.search(rf'href="\./{re.escape(target)}"[^>]*aria-current="page"[^>]*>{label}</a>', links) is not None,
            f"{filename} must mark Evidence as the current global route",
        )

    ladder = [
        "Design intent",
        "Source implemented",
        "Verification passed",
        "Runtime active",
        "Publicly published",
        "Production enforced",
        "Customer outcome validated",
    ]
    for filename, text in [(english_hub_name, english_hub), (chinese_hub_name, chinese_hub)]:
        ladder_match = re.search(
            r'<(?P<tag>[a-z][a-z0-9-]*)\b[^>]*data-dhf-evidence-ladder[^>]*>(?P<body>.*?)</(?P=tag)>',
            text,
            re.DOTALL | re.IGNORECASE,
        )
        require(ladder_match is not None, f"{filename} missing marked evidence ladder")
        require_in_order(ladder_match.group("body"), ladder, f"{filename} evidence ladder order")
        require(ladder_match.group("body").count("data-dhf-evidence-level") == 7,
                f"{filename} evidence ladder must contain seven levels")
        for section in ["value", "ladder", "evolution", "controls", "cases", "recovery", "boundaries"]:
            require(f'data-dhf-evidence-section="{section}"' in text,
                    f"{filename} missing Evidence section: {section}")
        require(text.count(DHF_STATUS_MARKER) == 1,
                f"{filename} must preserve the current DHF status attribute")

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

    english_children = [english for english, _ in evidence_pairs]
    chinese_children = [chinese for _, chinese in evidence_pairs]
    for child in english_children:
        require(f'href="./{child}' in english_hub, f"English Evidence hub missing child: {child}")
        require(f'href="./{child}' not in chinese_hub,
                f"Chinese Evidence hub must not ordinary-link English child: {child}")
    for child in chinese_children:
        require(f'href="./{child}' in chinese_hub, f"Chinese Evidence hub missing child: {child}")
        require(f'href="./{child}' not in english_hub,
                f"English Evidence hub must not ordinary-link Chinese child: {child}")

    english_nav_files = [
        "delivery-harness-beginner-guide-en.html",
        "dhf-architecture-status-en.html",
        "dhf-context-engineering-en.html",
        "dhf-engineering-notes-en.html",
        "dhf-for-product-and-field-en.html",
        "dhf-governance-decision-flow-en.html",
        "dhf-protect-seven-components-en.html",
        "dhf-workflow-skills-en.html",
        "index-en.html",
        "index.html",
        "lifecycle-skill-routing-en.html",
        "project-lifecycle-harness-flow-en.html",
        "project-lifecycle-harness-flow-skills-en-status-style.html",
        "project-lifecycle-harness-flow-skills-en.html",
    ]
    chinese_nav_files = [
        "delivery-harness-beginner-guide-cn.html",
        "dhf-architecture-status-cn.html",
        "dhf-context-engineering-cn.html",
        "dhf-engineering-notes-cn.html",
        "dhf-for-product-and-field-cn.html",
        "dhf-governance-decision-flow-cn.html",
        "dhf-protect-seven-components-cn.html",
        "dhf-workflow-skills-cn.html",
        "index-zh.html",
        "project-lifecycle-harness-flow-cn.html",
        "project-lifecycle-harness-flow-skills-zh-status-style.html",
        "project-lifecycle-harness-flow-skills.html",
    ]
    require(len(english_nav_files + chinese_nav_files) == 26,
            "Evidence navigation contract must preserve the 26-file baseline")
    for filename, labels, target in [
        *[(name, ["Governance", "Evidence", "Status"], english_hub_name) for name in english_nav_files],
        *[(name, ["治理判定", "证据", "架构状态"], chinese_hub_name) for name in chinese_nav_files],
    ]:
        text = (docs / filename).read_text(encoding="utf-8")
        nav_match = re.search(r'<nav class="dhf-nav"[^>]*>(.*?)</nav>', text, re.DOTALL)
        require(nav_match is not None, f"{filename} missing global navigation")
        nav = nav_match.group(1)
        links_match = re.search(r'<div class="dhf-nav-links"[^>]*>(.*?)</div>', nav, re.DOTALL)
        require(links_match is not None, f"{filename} missing global navigation links")
        links = links_match.group(1)
        require_in_order(links, labels, f"{filename} Evidence navigation order")
        require(f'href="./{target}"' in links, f"{filename} missing same-language Evidence target")
        require(links.count("<a ") == 8,
                f"{filename} global navigation must contain eight content links")

    for filename in ["index.html", "index-en.html", "index-zh.html"]:
        text = (docs / filename).read_text(encoding="utf-8")
        learning_match = re.search(
            r'<(?P<tag>[a-z][a-z0-9-]*)\b[^>]*data-dhf-learning-path[^>]*>(?P<body>.*?)</(?P=tag)>',
            text,
            re.DOTALL | re.IGNORECASE,
        )
        require(learning_match is not None, f"{filename} missing learning path")
        require(learning_match.group("body").count('class="sequence-step"') == 5,
                f"{filename} learning path must contain five steps")

    def normalized_home(text: str) -> str:
        text = re.sub(r'(<link\s+rel="canonical"\s+href=")[^"]+("\s*/?>)', r'\1__CANONICAL__\2', text)
        return re.sub(r'(<meta\s+property="og:url"\s+content=")[^"]+("\s*/?>)', r'\1__OG_URL__\2', text)

    require(
        normalized_home((docs / "index.html").read_text(encoding="utf-8"))
        == normalized_home((docs / "index-en.html").read_text(encoding="utf-8")),
        "index.html and index-en.html must retain normalized byte parity",
    )
    require("data-dhf-models-hub" not in "".join(
        (docs / name).read_text(encoding="utf-8")
        for name in [chinese_hub_name, english_hub_name, "dhf-best-care-recover.html"]
    ), "former Models & Patterns hub marker must be removed")

    print("[PASS] DHF Value & Evidence information architecture")


def test_dhf_value_page_has_single_local_navigation():
    text = (ROOT / "docs" / "dhf-data-business-value-explainer.html").read_text(encoding="utf-8")
    require(text.count('class="dhf-nav"') == 1, "Chinese SAFE → TRUST page global navigation count")
    require(text.count('class="dhf-toc"') == 1, "Chinese SAFE → TRUST page local navigation count")
    require('class="side-nav"' not in text, "Chinese SAFE → TRUST page retains legacy side navigation")
    require("querySelectorAll('.nav-link')" not in text,
            "Chinese SAFE → TRUST page retains legacy navigation observer")
    print("[PASS] Chinese SAFE → TRUST page has one local navigation")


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
    memory_en = (docs / "dhf-best-care-recover-en.html").read_text(encoding="utf-8")
    memory_cn = (docs / "dhf-best-care-recover.html").read_text(encoding="utf-8")

    require_in_order(history_en, [f">{letter} · {stage}<" for letter, stage in stages],
                     "English BRIDGE history stages")
    require_in_order(history_cn, [f'>{stage} ·' for _, stage in stages],
                     "Chinese BRIDGE history stages")
    require(
        "Baseline, Receipts, Inspection, Decoupling, Grading, and Enforcement describe evolution."
        in memory_en,
        "English BRIDGE memory vocabulary must match the canonical stages",
    )
    require_in_order(memory_cn, [f"<span>{stage}</span>" for _, stage in stages],
                     "Chinese BRIDGE memory vocabulary")
    for deprecated in ["R · Routing", "I · Integration", "D · Delivery", "G · Governance"]:
        require(f">{deprecated}<" not in history_en,
                f"English BRIDGE history retains deprecated stage label: {deprecated}")
    print("[PASS] bilingual BRIDGE vocabulary contract")


def test_dhf_evidence_wave1_bilingual_information_architecture():
    docs = ROOT / "docs"
    contracts = {
        ("dhf-best-care-recover-en.html", "dhf-best-care-recover.html"): {
            "sections": ["overview", "lenses", "vocabulary", "recover", "relationship", "related"],
            "legacy": [],
        },
        ("dhf-data-business-value-explainer-en.html", "dhf-data-business-value-explainer.html"): {
            "sections": ["overview", "quality", "risk", "speed", "continuity", "scale", "gap-audit", "conclusion"],
            "legacy": ["value", "limits"],
        },
        ("dhf-safe-data-ai-comparison-en.html", "dhf-safe-data-ai-comparison.html"): {
            "sections": ["safe", "quality", "risk", "speed", "continuity", "scale", "ownership"],
            "legacy": ["overview"],
        },
    }
    for (english_name, chinese_name), contract in contracts.items():
        for name, twin, hub in [
            (english_name, chinese_name, "dhf-value-evidence-en.html"),
            (chinese_name, english_name, "dhf-value-evidence-cn.html"),
        ]:
            text = (docs / name).read_text(encoding="utf-8")
            require(text.count(DHF_STATUS_MARKER) == 1,
                    f"{name} must preserve the public status byte value")
            require(text.count('class="dhf-nav"') == 1, f"{name} global navigation count")
            require_in_order(text, [f'id="{section}"' for section in contract["sections"]],
                             f"{name} Wave 1 canonical section order")
            required_fragments = contract["sections"] + (contract["legacy"] if name == english_name else [])
            for section in required_fragments:
                require(text.count(f'id="{section}"') == 1,
                        f"{name} must expose exactly one #{section} fragment")
            require(f'href="./{twin}"' in text, f"{name} bilingual twin link")
            require(f'href="./{hub}"' in text, f"{name} Evidence hub link")

    recover_cn = (docs / "dhf-best-care-recover.html").read_text(encoding="utf-8")
    require_in_order(recover_cn, [
        ">Recognize<", ">End<", ">Capture<", ">Obtain<", ">Verify<", ">Escalate<", ">Resume<",
    ], "Chinese RECOVER must use the canonical seven-stage vocabulary")
    value_en = (docs / "dhf-data-business-value-explainer-en.html").read_text(encoding="utf-8")
    for phrase in ["Quality and trust", "Risk and authorization", "Efficiency and speed",
                   "Resilience and continuity", "Governance and scale", "Gap audit"]:
        require(phrase in value_en, f"English SAFE → TRUST page missing domain: {phrase}")
    comparison_en = (docs / "dhf-safe-data-ai-comparison-en.html").read_text(encoding="utf-8")
    for phrase in ["SAFE contract", "Quality", "Risk", "Speed", "Continuity", "Scale", "Ownership"]:
        require(phrase in comparison_en, f"English Data/AI comparison missing domain: {phrase}")
    print("[PASS] DHF Evidence Wave 1 bilingual information architecture")


def test_dhf_evidence_wave2_bilingual_information_architecture():
    docs = ROOT / "docs"
    protect_sections = ["overview", "components", "flow", "wal", "boundary", "related"]
    for name, twin, hub in [
        ("dhf-protect-seven-components-en.html", "dhf-protect-seven-components-cn.html", "dhf-value-evidence-en.html"),
        ("dhf-protect-seven-components-cn.html", "dhf-protect-seven-components-en.html", "dhf-value-evidence-cn.html"),
    ]:
        text = (docs / name).read_text(encoding="utf-8")
        require_in_order(text, [f'id="{section}"' for section in protect_sections],
                         f"{name} PROTECT canonical section order")
        for section in protect_sections:
            require(text.count(f'id="{section}"') == 1,
                    f"{name} must expose exactly one #{section} fragment")
        require(text.count('<article class="component') == 7,
                f"{name} must retain seven PROTECT components")
        require(f'href="./{twin}"' in text, f"{name} bilingual twin link")
        require(f'href="./{hub}"' in text, f"{name} Evidence hub link")
        require(text.count(DHF_STATUS_MARKER) == 1,
                f"{name} must preserve the public status byte value")

    safe_sections = ["overview", "controls", "cases", "claims"]
    safe_pages = [
        ("dhf-case-safe-mapping-en.html", "dhf-case-safe-mapping.html", "dhf-value-evidence-en.html"),
        ("dhf-case-safe-mapping.html", "dhf-case-safe-mapping-en.html", "dhf-value-evidence-cn.html"),
    ]
    for name, twin, hub in safe_pages:
        text = (docs / name).read_text(encoding="utf-8")
        require_in_order(text, [f'id="{section}"' for section in safe_sections],
                         f"{name} SAFE Map canonical section order")
        for section in safe_sections:
            require(text.count(f'id="{section}"') == 1,
                    f"{name} must expose exactly one #{section} fragment")
        for term in ["Specification", "Authorization", "Facts", "Error-recovery"]:
            require(term in text, f"{name} missing SAFE control: {term}")
        require(f'href="./{twin}"' in text, f"{name} bilingual twin link")
        require(f'href="./{hub}"' in text, f"{name} Evidence hub link")
        require(text.count(DHF_STATUS_MARKER) == 1,
                f"{name} must preserve the public status byte value")
    english_map = (docs / "dhf-case-safe-mapping-en.html").read_text(encoding="utf-8")
    chinese_map = (docs / "dhf-case-safe-mapping.html").read_text(encoding="utf-8")
    require(english_map.count("data-dhf-case=") == 10, "English SAFE Map must cover ten cases")
    require(chinese_map.count('class="case"') == 10, "Chinese SAFE Map must retain ten cases")
    require("do not upgrade" in english_map, "English SAFE Map claim boundary")
    require("不会升级" in chinese_map, "Chinese SAFE Map claim boundary")
    print("[PASS] DHF Evidence Wave 2 bilingual information architecture")


def test_dhf_evidence_wave3_casebook_archive_and_information_architecture():
    docs = ROOT / "docs"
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

    main_sections = ["overview", "lenses", "coverage"] + [f"case{i}" for i in range(1, 11)] + ["caveat"]
    safe_sections = ["overview", "safe"] + [f"case{i}" for i in range(1, 11)] + ["caveat"]
    pages = [
        ("dhf-examples-three-lenses-en.html", "dhf-examples-three-lenses.html", main_sections),
        ("dhf-examples-three-lenses.html", "dhf-examples-three-lenses-en.html", main_sections),
        ("dhf-examples-three-lenses-safe-en.html", "dhf-examples-three-lenses-safe.html", safe_sections),
        ("dhf-examples-three-lenses-safe.html", "dhf-examples-three-lenses-safe-en.html", safe_sections),
    ]
    for name, twin, sections in pages:
        text = (docs / name).read_text(encoding="utf-8")
        lower = text.lower()
        require("interview" not in lower and "面试" not in text,
                f"{name} retains interview-only copy")
        require_in_order(text, [f'id="{section}"' for section in sections],
                         f"{name} Wave 3 canonical section order")
        for section in sections:
            require(text.count(f'id="{section}"') == 1,
                    f"{name} must expose exactly one #{section} fragment")
        require(text.count('class="dhf-nav"') == 1, f"{name} global navigation count")
        require(text.count(DHF_STATUS_MARKER) == 1,
                f"{name} must preserve the public status byte value")
        require(f'href="./{twin}"' in text, f"{name} bilingual twin link")
    for name in ["dhf-examples-three-lenses-en.html", "dhf-examples-three-lenses.html"]:
        text = (docs / name).read_text(encoding="utf-8")
        for label in ["Why–What–How", "Story", "5W2H"]:
            require(label in text, f"{name} must retain general lens: {label}")
    english_main = (docs / "dhf-examples-three-lenses-en.html").read_text(encoding="utf-8")
    for fragment in ["lens-why", "lens-story", "lens-5w2h"]:
        require(english_main.count(f'id="{fragment}"') == 1,
                f"English Three Lenses must preserve legacy fragment: {fragment}")
    for name in ["dhf-examples-three-lenses-safe-en.html", "dhf-examples-three-lenses-safe.html"]:
        text = (docs / name).read_text(encoding="utf-8")
        require("data-filter=" not in text and "data-lens=" not in text,
                f"{name} must remain a SAFE inspection page, not a duplicate lens guide")
    print("[PASS] DHF Evidence Wave 3 archive and casebook information architecture")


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
