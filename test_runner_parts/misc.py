# Part of test_runner.py (SHI-636). test_runner.py loads this file into its own
# module namespace, so names here are shared with every other part. Do not
# import this file directly; run `python3 test_runner.py`.


def test_repo_branch_cleanup_supports_system_bash():
    script_text = BRANCH_CLEANUP.read_text(encoding="utf-8")
    require("declare -A" not in script_text, "branch cleanup should not require Bash associative arrays")
    require("mapfile" not in script_text, "branch cleanup should not require Bash mapfile")

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        repo.mkdir()
        commands = [
            ["git", "init", "-b", "main"],
            ["git", "config", "user.name", "Test User"],
            ["git", "config", "user.email", "test@example.com"],
        ]
        for command in commands:
            code, out, err = run(command, cwd=repo)
            require(code == 0, f"branch cleanup fixture setup failed: {err or out}")
        (repo / "README.md").write_text("fixture\n", encoding="utf-8")
        code, out, err = run(["git", "add", "README.md"], cwd=repo)
        require(code == 0, f"branch cleanup fixture add failed: {err or out}")
        code, out, err = run(["git", "commit", "-m", "fixture"], cwd=repo)
        require(code == 0, f"branch cleanup fixture commit failed: {err or out}")

        code, out, err = run(["/bin/bash", str(BRANCH_CLEANUP), "--main", "main"], cwd=repo)
        require(code == 0, f"branch cleanup should run under system Bash: {err or out}")
        require("mode=dry-run" in out, "branch cleanup should remain dry-run by default")

    print("[PASS] repo branch cleanup supports system Bash")


def test_ci_workflow_runs_green_gate():
    require(CI_WORKFLOW.exists(), "missing .github/workflows/ci.yml CI gate workflow")
    text = CI_WORKFLOW.read_text(encoding="utf-8")
    require("pull_request" in text, "CI workflow must run on pull_request")
    require("python3 test_runner.py" in text, "CI workflow must run the canonical test suite")
    require("git diff --check" in text, "CI workflow must run the formatting gate")
    require("check_surfaces.py" in text, "CI workflow must run the runtime surfaces check")
    print("[PASS] ci workflow runs green gate")


def test_capture_text_auto_classifies_input_types():
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / "text_records"

        command_record = run_capture_script(
            [
                "--out-dir",
                str(out_dir),
                "git status --short",
            ]
        )
        today = datetime.now().strftime("%Y-%m-%d")
        require(
            command_record["category"] == "command",
            f"expected command category, got {command_record['category']}",
        )
        require(
            (out_dir / command_record["path"]).exists(),
            "command record markdown file should exist",
        )
        require(
            (out_dir / "entries" / today / "command").exists(),
            "command category directory should exist",
        )
        require((out_dir / "ledger.jsonl").exists(), "ledger file should exist")

        prompt_record = run_capture_script(
            [
                "--out-dir",
                str(out_dir),
                "请帮我写一段用于复盘的 prompt。",
            ]
        )
        require(
            prompt_record["category"] == "prompt",
            f"expected prompt category, got {prompt_record['category']}",
        )

        dialogue_record = run_capture_script(
            [
                "--out-dir",
                str(out_dir),
                "我们今天下午复查下任务进度吧。",
            ]
        )
        require(
            dialogue_record["category"] == "dialogue",
            f"expected dialogue category, got {dialogue_record['category']}",
        )

        forced_dialogue = run_capture_script(
            [
                "--out-dir",
                str(out_dir),
                "--category",
                "dialogue",
                "git add .",
            ]
        )
        require(
            forced_dialogue["category"] == "dialogue",
            f"expected forced dialogue category, got {forced_dialogue['category']}",
        )

        ledger = (out_dir / "ledger.jsonl").read_text(encoding="utf-8").strip().splitlines()
        require(len(ledger) == 4, f"expected 4 ledger entries, got {len(ledger)}")

    print("[PASS] capture_text auto classification and persistence")
