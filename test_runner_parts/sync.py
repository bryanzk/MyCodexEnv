# Part of test_runner.py (SHI-636). test_runner.py loads this file into its own
# module namespace, so names here are shared with every other part. Do not
# import this file directly; run `python3 test_runner.py`.


def test_sync_approved_digest_authority():
    def seed_case(path: Path) -> tuple[Path, Path, Path]:
        repo, _ = seed_runtime_sync_repo(path / "repo")
        origin = make_bare_origin_from(repo, path / "origin.git")
        code, out, err = run(["git", "remote", "add", "origin", str(origin)], cwd=repo)
        require(code == 0, f"authority fixture origin setup should work: {err or out}")
        return repo, path / "home" / ".codex", repo / "runtime-approvals" / "approved-source-digests.txt"

    def commit_manifest(repo: Path, manifest: Path, content: str, message: str) -> None:
        write(manifest, content)
        code, out, err = run(["git", "add", str(manifest.relative_to(repo))], cwd=repo)
        require(code == 0, f"authority fixture manifest add should work: {err or out}")
        code, out, err = run(["git", "commit", "-m", message], cwd=repo)
        require(code == 0, f"authority fixture manifest commit should work: {err or out}")

    def sync(repo: Path, codex_home: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
        return run_process(
            [
                str(SYNC),
                "--repo-root",
                str(repo),
                "--codex-home",
                str(codex_home),
                "--sync-agents-only",
            ],
            env=env,
            approve_source=False,
        )

    def blocked_payload(proc: subprocess.CompletedProcess, reason: str) -> dict:
        require(proc.returncode == 78, f"{reason}: expected exit 78, got {proc.returncode}; {proc.stderr or proc.stdout}")
        payload = json.loads(proc.stderr.strip().splitlines()[-1])
        require(payload.get("reason_code") == reason, f"expected {reason}, got {payload.get('reason_code')}")
        require(payload.get("approved_source") in {"repo_manifest", "absent"}, "invalid approved_source")
        require("approved_manifest_path" in payload, "missing approved_manifest_path")
        require("approved_manifest_digest" in payload, "missing approved_manifest_digest")
        return payload

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        repo, codex_home, manifest = seed_case(tmp_path / "caller-file")
        caller_file = tmp_path / "caller-approved.txt"
        write(caller_file, phase0_source_digest(repo) + "\n")
        env = os.environ.copy()
        env.update({"HOME": str(tmp_path / "caller-home"), "PHASE0_APPROVED_DIGESTS_FILE": str(caller_file)})
        payload = blocked_payload(sync(repo, codex_home, env), "source_digest_unapproved")
        require(payload["approved_source"] == "absent", "caller-provided approval must be ignored")
        require(payload["approved_manifest_path"] == str(manifest.resolve()), "fixed manifest path mismatch")
        require(payload["approved_manifest_digest"] is None, "missing manifest digest must be null")

        repo, codex_home, manifest = seed_case(tmp_path / "missing")
        payload = blocked_payload(sync(repo, codex_home), "source_digest_unapproved")
        require(payload["approved_source"] == "absent", "missing manifest must report absent")

        repo, codex_home, manifest = seed_case(tmp_path / "empty")
        commit_manifest(repo, manifest, "", "add empty approval manifest")
        payload = blocked_payload(sync(repo, codex_home), "source_digest_unapproved")
        require(payload["approved_source"] == "repo_manifest", "empty tracked manifest must report repo_manifest")

        repo, codex_home, manifest = seed_case(tmp_path / "approved")
        commit_manifest(
            repo,
            manifest,
            f"sha256:{phase0_source_digest(repo)}  approved test fixture\n",
            "approve fixture digest",
        )
        proc = sync(repo, codex_home)
        require(proc.returncode == 0, f"tracked approved digest should pass preflight: {proc.stderr or proc.stdout}")

        repo, codex_home, manifest = seed_case(tmp_path / "dirty-manifest")
        commit_manifest(repo, manifest, "# approval manifest\n", "add approval manifest")
        write(manifest, f"sha256:{phase0_source_digest(repo)}  unreviewed local approval\n")
        payload = blocked_payload(sync(repo, codex_home), "approved_manifest_dirty")
        require(payload["approved_source"] == "repo_manifest", "dirty manifest source mismatch")

        repo, codex_home, manifest = seed_case(tmp_path / "digest-scope")
        commit_manifest(repo, manifest, "# first comment\n", "add first manifest comment")
        first = blocked_payload(sync(repo, codex_home), "source_digest_unapproved")["source_digest"]
        commit_manifest(repo, manifest, "# second comment\n", "change only manifest comment")
        second = blocked_payload(sync(repo, codex_home), "source_digest_unapproved")["source_digest"]
        require(first == second, "approval manifest comments must not affect source_digest")

        repo, codex_home, manifest = seed_case(tmp_path / "tracked-digest")
        exclude = repo / ".git" / "info" / "exclude"
        write(exclude, exclude.read_text(encoding="utf-8") + "\ncodex/hooks/__pycache__/\n")
        first = blocked_payload(sync(repo, codex_home), "source_digest_unapproved")["source_digest"]
        write(repo / "codex" / "hooks" / "__pycache__" / "task_state.cpython-314.pyc", "ignored bytecode\n")
        second = blocked_payload(sync(repo, codex_home), "source_digest_unapproved")["source_digest"]
        require(first == second, "ignored __pycache__ files must not affect source_digest")
        write(repo / "codex" / "hooks" / "tracked_digest_fixture.py", "# tracked fixture\n")
        code, out, err = run(["git", "add", "codex/hooks/tracked_digest_fixture.py"], cwd=repo)
        require(code == 0, f"tracked digest fixture add should work: {err or out}")
        code, out, err = run(["git", "commit", "-m", "add tracked digest fixture"], cwd=repo)
        require(code == 0, f"tracked digest fixture commit should work: {err or out}")
        third = blocked_payload(sync(repo, codex_home), "source_digest_unapproved")["source_digest"]
        require(third != second, "new tracked codex file must change source_digest")

        repo, codex_home, manifest = seed_case(tmp_path / "enumeration-failure")
        commit_manifest(
            repo,
            manifest,
            f"sha256:{phase0_source_digest(repo)}  approved test fixture\n",
            "approve fixture digest",
        )
        git_path = shutil.which("git")
        require(git_path is not None, "git is required")
        stub_dir = tmp_path / "git-stub"
        stub = stub_dir / "git"
        write(
            stub,
            "#!/bin/sh\n"
            "case \" $* \" in\n"
            "  *\" ls-files -z -- codex/ \"*) exit 1 ;;\n"
            "esac\n"
            f"exec {shlex.quote(git_path)} \"$@\"\n",
        )
        stub.chmod(0o755)
        env = os.environ.copy()
        env["PATH"] = f"{stub_dir}{os.pathsep}{env['PATH']}"
        blocked_payload(sync(repo, codex_home, env), "source_enumeration_failed")

    print("[PASS] approved digest authority")


def test_sync_phase0_pre_preflight_matrix():
    fixtures = [
        ("source-missing", "source_required_file_missing"),
        ("retired automation source role", "source_role_path_mismatch"),
        ("dirty", "source_dirty"),
        ("unapproved digest", "source_digest_unapproved"),
        ("runtime-newer", "runtime_newer_than_source"),
        (
            "attestation_producer_dirty_or_unapproved",
            "attestation_producer_dirty_or_unapproved",
        ),
    ]

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for index, (fixture_name, expected_reason) in enumerate(fixtures):
            case_root = tmp_path / f"case-{index}"
            repo, _ = seed_phase0_source_repo(case_root / "repo")
            phase0_commit_approval(repo)
            source_commit = phase0_git(repo, "rev-parse", "HEAD")
            origin = make_bare_origin_from(repo, case_root / "origin.git")
            code, out, err = run(["git", "remote", "add", "origin", str(origin)], cwd=repo)
            require(code == 0, f"{fixture_name}: origin setup should work: {err or out}")
            codex_home = case_root / "home" / ".codex"
            write(codex_home / "sentinel.txt", "unchanged\n")
            env_updates: dict[str, str] = {}

            if fixture_name == "source-missing":
                (repo / "codex" / "hooks" / "task_state.py").unlink()
            elif fixture_name == "retired automation source role":
                env_updates["PHASE0_SOURCE_ROLE"] = "automation_execution_clone"
            elif fixture_name == "dirty":
                write(repo / "codex" / "AGENTS.md", "dirty fixture\n")
            elif fixture_name == "runtime-newer":
                write(repo / "codex" / "AGENTS.md", "runtime newer fixture\n")
                code, out, err = run(["git", "add", "codex/AGENTS.md"], cwd=repo)
                require(code == 0, f"runtime-newer add should work: {err or out}")
                code, out, err = run(["git", "commit", "-m", "runtime newer"], cwd=repo)
                require(code == 0, f"runtime-newer commit should work: {err or out}")
                code, runtime_commit, err = run(["git", "rev-parse", "HEAD"], cwd=repo)
                require(code == 0, f"runtime-newer rev-parse should work: {err or runtime_commit}")
                code, out, err = run(["git", "push", "origin", "main"], cwd=repo)
                require(code == 0, f"runtime-newer push should work: {err or out}")
                code, out, err = run(["git", "checkout", "--detach", source_commit], cwd=repo)
                require(code == 0, f"runtime-newer checkout should work: {err or out}")
                write(
                    codex_home / "harness" / "sync-manifest.json",
                    json.dumps(
                        {
                            "schema_version": 2,
                            "repo_identity_version": 1,
                            "repo_identity": str(origin),
                            "source_commit": runtime_commit,
                            "managed_surface_digest_version": 1,
                            "managed_surface_digest": f"sha256:{'0' * 64}",
                            "synced_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                        },
                        sort_keys=True,
                    )
                    + "\n",
                )
            elif fixture_name == "attestation_producer_dirty_or_unapproved":
                env_updates["PHASE0_PRODUCER_MANIFEST"] = str(case_root / "missing-producer.json")

            if fixture_name == "unapproved digest":
                approval_manifest = repo / "runtime-approvals" / "approved-source-digests.txt"
                write(approval_manifest, f"sha256:{'f' * 64}  deliberately unapproved fixture\n")
                phase0_git(repo, "add", "--", "runtime-approvals/approved-source-digests.txt")
                phase0_git(repo, "commit", "-m", "set unapproved fixture digest")
            before = snapshot_tree(codex_home)
            proc = run_process(
                [
                    str(SYNC),
                    "--repo-root",
                    str(repo),
                    "--codex-home",
                    str(codex_home),
                    "--sync-agents-only",
                ],
                env=phase0_sync_env(case_root, **env_updates),
                approve_source=fixture_name != "unapproved digest",
            )
            require(
                proc.returncode == 78,
                f"{fixture_name}: expected exit 78, got {proc.returncode}; {proc.stderr or proc.stdout}",
            )
            try:
                payload = json.loads(proc.stderr.strip().splitlines()[-1])
            except (IndexError, json.JSONDecodeError) as exc:
                require(False, f"{fixture_name}: stderr must end with blocked JSON: {exc}; {proc.stderr}")
            require(payload.get("status") == "blocked", f"{fixture_name}: status must be blocked")
            require(
                payload.get("reason_code") == expected_reason,
                f"{fixture_name}: expected reason {expected_reason}, got {payload.get('reason_code')}",
            )
            require(
                payload.get("authorized_clone_root") is None,
                f"{fixture_name}: authorized_clone_root must be null",
            )
            require(snapshot_tree(codex_home) == before, f"{fixture_name}: temp CODEX_HOME snapshot changed")
            require(not (codex_home / "runtime-backups").exists(), f"{fixture_name}: backup directory created")
            require(
                not list(codex_home.rglob("*promotion*receipt*")),
                f"{fixture_name}: promotion receipt created",
            )

        agents_root = tmp_path / "agents-only"
        agents_repo = seed_phase0_transaction_repo(agents_root / "repo")
        agents_home = agents_root / "home" / ".codex"
        write(agents_home / "AGENTS.md", "old agents\n")
        write(agents_home / "hooks" / "sentinel.py", "old hook\n")
        write(agents_home / "runtime" / "sentinel.json", "{}\n")
        write(agents_home / "zsh" / "sentinel.zsh", "# old zsh\n")
        write(agents_home / "config.toml", "model = 'unchanged'\n")
        protected_before = {
            name: snapshot_tree(agents_home / name)
            for name in ["hooks", "runtime", "zsh"]
        }
        config_before = (agents_home / "config.toml").read_bytes()
        proc = run_process(
            [
                str(SYNC),
                "--repo-root",
                str(agents_repo),
                "--codex-home",
                str(agents_home),
                "--sync-agents-only",
            ],
            env=phase0_sync_env(agents_root),
        )
        require(proc.returncode == 0, f"sync-agents-only fixture should pass: {proc.stderr or proc.stdout}")
        require((agents_home / "AGENTS.md").read_bytes() == (agents_repo / "codex" / "AGENTS.md").read_bytes(),
                "sync-agents-only should update AGENTS.md")
        require((agents_home / "remote-access.md").is_file(), "sync-agents-only should update remote-access.md")
        require((agents_home / "remote-hosts.md").is_file(), "sync-agents-only should update remote-hosts.md")
        for name, before in protected_before.items():
            require(snapshot_tree(agents_home / name) == before,
                    f"sync-agents-only unexpectedly wrote {name}/")
        require((agents_home / "config.toml").read_bytes() == config_before,
                "sync-agents-only unexpectedly wrote config.toml")

    print("[PASS] phase0-pre source attestation preflight matrix")


def test_sync_runtime_transaction_rollback_and_locking():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        success_root = tmp_path / "success"
        success_repo = seed_phase0_transaction_repo(success_root / "repo")
        success_home = success_root / "home" / ".codex"
        write(success_home / "hooks" / "a.py", "old a\n")
        write(success_home / "hooks" / "unmanaged.txt", "keep me\n")
        (success_home / "hooks" / "a.py").chmod(0o640)
        unmanaged_before = hashlib.sha256((success_home / "hooks" / "unmanaged.txt").read_bytes()).hexdigest()
        proc = run_phase0_full_sync(success_repo, success_home, success_root)
        require(proc.returncode == 0, f"transaction success fixture should pass: {proc.stderr or proc.stdout}")
        require((success_home / "hooks" / "a.py").read_text(encoding="utf-8") == "new a\n",
                "transaction should replace an allowlisted file")
        require((success_home / "hooks" / "a.py").stat().st_mode & 0o777 == 0o640,
                "transaction should preserve existing target mode")
        require((success_home / "hooks" / "unmanaged.txt").is_file(),
                "exact allowlist transaction must preserve non-target files")
        require(
            hashlib.sha256((success_home / "hooks" / "unmanaged.txt").read_bytes()).hexdigest()
            == unmanaged_before,
            "non-target hash must remain unchanged",
        )
        journals = list((success_home / "runtime-backups").rglob("transaction-journal.jsonl"))
        manifests = list((success_home / "runtime-backups").rglob("backup-manifest.json"))
        require(journals and journals[0].read_text(encoding="utf-8").strip(), "transaction journal missing")
        require(manifests, "backup manifest missing")

        for fault in ["partial_copy", "disk_digest_mismatch", "self_test_failure"]:
            case_root = tmp_path / fault
            repo = seed_phase0_transaction_repo(case_root / "repo")
            codex_home = case_root / "home" / ".codex"
            write(codex_home / "hooks" / "a.py", "old a\n")
            write(codex_home / "hooks" / "b.py", "old b\n")
            write(codex_home / "hooks" / "unmanaged.txt", "keep me\n")
            before = snapshot_tree(codex_home / "hooks")
            proc = run_phase0_full_sync(
                repo,
                codex_home,
                case_root,
                PHASE0_TRANSACTION_TEST_FAULT=fault,
            )
            require(proc.returncode != 0, f"{fault}: injected transaction failure must be nonzero")
            require(fault in f"{proc.stdout}\n{proc.stderr}", f"{fault}: failure must name its reason")
            require(snapshot_tree(codex_home / "hooks") == before, f"{fault}: journal rollback must restore pre-state")

        lock_root = tmp_path / "lock"
        lock_repo = seed_phase0_transaction_repo(lock_root / "repo")
        lock_home = lock_root / "home" / ".codex"
        write(lock_home / "hooks" / "a.py", "old a\n")
        lock_path = lock_home / ".phase0-sync.lock"
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with lock_path.open("w") as lock_handle:
            fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            before = snapshot_tree(lock_home / "hooks")
            proc = run_phase0_full_sync(lock_repo, lock_home, lock_root)
        require(proc.returncode == 75, f"lock contention expected exit 75, got {proc.returncode}")
        payload = json.loads(proc.stderr.strip().splitlines()[-1])
        require(payload.get("reason_code") == "lock_contended", "lock contention reason code mismatch")
        require(snapshot_tree(lock_home / "hooks") == before, "lock loser must not write managed targets")

        real_target_probe = ROOT / ".phase0-loaded-readback-probe"
        require(not real_target_probe.exists(), "loaded-readback probe target must start absent")
        proc = run_process(
            [
                str(SYNC),
                "--repo-root",
                str(lock_repo),
                "--codex-home",
                str(real_target_probe),
                "--sync-agents-only",
            ],
            env=phase0_sync_env(lock_root),
            prepare_loaded_readback=False,
        )
        require(proc.returncode == 78, "non-temp target without loaded readback must exit 78")
        payload = json.loads(proc.stderr.strip().splitlines()[-1])
        require(payload.get("reason_code") == "loaded_readback_unavailable",
                "non-temp target must fail with loaded_readback_unavailable")
        require(not real_target_probe.exists(), "loaded-readback blocker must fail before target creation")

    print("[PASS] phase0-pre runtime transaction rollback and locking")


def test_loaded_state_readback_sync_matrix():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = seed_phase0_transaction_repo(tmp_path / "repo")
        phase0_commit_approval(repo)
        phase0_git(repo, "push", "origin", "main")
        source_commit = phase0_git(repo, "rev-parse", "HEAD")
        previous_commit = phase0_git(repo, "rev-parse", "HEAD~1")
        repo_identity = phase0_git(repo, "config", "--get", "remote.origin.url")
        observer_bytes = (repo / "codex" / "hooks" / "harness_observer.py").read_bytes()
        observer_digest = hashlib.sha256(observer_bytes).hexdigest()
        classifier_tmp = tmp_path / "classifier-tmp"
        classifier_tmp.mkdir()

        def manifest_payload(schema_version=2):
            payload = {
                "schema_version": schema_version,
                "repo_identity_version": 1,
                "repo_identity": repo_identity,
                "source_commit": previous_commit,
                "managed_surface_digest_version": 1,
                "managed_surface_digest": f"sha256:{'0' * 64}",
                "synced_at": "2026-08-06T12:00:00Z",
            }
            if schema_version == 3:
                payload.update(
                    loaded_readback="bootstrap_operator_attested",
                    loaded_receipt_digest=None,
                )
            return payload

        def receipt_payload(**updates):
            payload = {
                "schema_version": 1,
                "hook_path": "",
                "self_digest": observer_digest,
                "session_id": None,
                "event_kind": "PostToolUse",
                "written_at": "2026-08-06T13:00:00+00:00",
            }
            payload.update(updates)
            return payload

        def seed_home(name, *, manifest=True, receipt=None):
            codex_home = tmp_path / name / ".codex"
            runtime_observer = codex_home / "hooks" / "harness_observer.py"
            runtime_observer.parent.mkdir(parents=True, exist_ok=True)
            runtime_observer.write_bytes(observer_bytes)
            if manifest:
                write(
                    codex_home / "harness" / "sync-manifest.json",
                    json.dumps(manifest_payload(), sort_keys=True) + "\n",
                )
            if receipt is not None:
                receipt["hook_path"] = str(runtime_observer.resolve())
                write(
                    codex_home / "harness" / "loaded-receipt.json",
                    json.dumps(receipt, sort_keys=True) + "\n",
                )
            return codex_home

        def sync(codex_home, *extra):
            env = phase0_sync_env(tmp_path, TMPDIR=str(classifier_tmp))
            return run_process(
                [
                    str(SYNC),
                    "--repo-root",
                    str(repo),
                    "--codex-home",
                    str(codex_home),
                    "--skip-superpowers-sync",
                    *extra,
                ],
                env=env,
                prepare_loaded_readback=False,
            )

        def reason(proc):
            require(proc.returncode == 78, f"expected exit 78: {proc.stderr or proc.stdout}")
            return json.loads(proc.stderr.strip().splitlines()[-1])["reason_code"]

        invalid_cases = [
            ("missing", None, "loaded_readback_unavailable"),
            ("schema", receipt_payload(schema_version=0), "loaded_readback_unavailable"),
            ("field", {"schema_version": 1}, "loaded_readback_unavailable"),
            ("stale", receipt_payload(written_at="2026-08-06T11:59:59+00:00"), "loaded_readback_stale"),
            ("mismatch", receipt_payload(self_digest="f" * 64), "loaded_readback_mismatch"),
            ("naive", receipt_payload(written_at="2026-08-06T13:00:00"), "loaded_readback_unavailable"),
        ]
        for name, receipt, expected in invalid_cases:
            require(reason(sync(seed_home(name, receipt=receipt))) == expected, f"{name}: reason mismatch")

        require(
            reason(sync(seed_home("orphan-receipt", manifest=False, receipt=receipt_payload())))
            == "loaded_readback_unavailable",
            "manifest missing with receipt must fail unavailable",
        )

        for name, written_at in [
            ("verified", "2026-08-06T13:00:00+00:00"),
            ("offset", "2026-08-06T21:00:00+08:00"),
        ]:
            codex_home = seed_home(name, receipt=receipt_payload(written_at=written_at))
            receipt_path = codex_home / "harness" / "loaded-receipt.json"
            receipt_digest = hashlib.sha256(receipt_path.read_bytes()).hexdigest()
            proc = sync(codex_home)
            require(proc.returncode == 0, f"{name}: verified readback should pass: {proc.stderr or proc.stdout}")
            manifest = json.loads((codex_home / "harness" / "sync-manifest.json").read_text(encoding="utf-8"))
            require(manifest["source_commit"] == source_commit, f"{name}: source commit not advanced")
            require(manifest["schema_version"] == 3, f"{name}: manifest must be schema 3")
            require(manifest["loaded_readback"] == "verified", f"{name}: verification status missing")
            require(
                manifest["loaded_receipt_digest"] == f"sha256:{receipt_digest}",
                f"{name}: receipt digest mismatch",
            )
            refreshed_receipt = receipt_payload(
                hook_path=str((codex_home / "hooks" / "harness_observer.py").resolve()),
                written_at=dt.datetime.now(dt.timezone.utc).isoformat(),
            )
            write(receipt_path, json.dumps(refreshed_receipt, sort_keys=True) + "\n")
            reread = sync(codex_home)
            require(
                reread.returncode == 0,
                f"{name}: schema 3 manifest should remain readable: {reread.stderr or reread.stdout}",
            )

        checkpoint = tmp_path / "operator-checkpoint.json"
        write(
            checkpoint,
            json.dumps(
                {
                    "command": "sync_codex_home.sh --bootstrap-loaded-readback",
                    "exit_code": 0,
                    "key_output": "owner attested bootstrap",
                    "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
                }
            ),
        )
        bootstrap_home = seed_home("bootstrap", manifest=False)
        proc = sync(
            bootstrap_home,
            "--bootstrap-loaded-readback",
            "--operator-checkpoint",
            str(checkpoint),
        )
        require(proc.returncode == 0, f"valid bootstrap should pass: {proc.stderr or proc.stdout}")
        bootstrap_manifest = json.loads(
            (bootstrap_home / "harness" / "sync-manifest.json").read_text(encoding="utf-8")
        )
        require(bootstrap_manifest["schema_version"] == 3, "bootstrap manifest must be schema 3")
        require(
            bootstrap_manifest["loaded_readback"] == "bootstrap_operator_attested",
            "bootstrap status missing",
        )
        require(bootstrap_manifest["loaded_receipt_digest"] is None, "bootstrap receipt digest must be null")
        post_bootstrap_receipt = receipt_payload(
            hook_path=str((bootstrap_home / "hooks" / "harness_observer.py").resolve())
        )
        write(
            bootstrap_home / "harness" / "loaded-receipt.json",
            json.dumps(post_bootstrap_receipt, sort_keys=True) + "\n",
        )
        (bootstrap_home / "harness" / "loaded-receipt.json").unlink()
        require(
            reason(
                sync(
                    bootstrap_home,
                    "--bootstrap-loaded-readback",
                    "--operator-checkpoint",
                    str(checkpoint),
                )
            )
            == "bootstrap_not_applicable",
            "bootstrap must not be reentrant after schema 3 manifest",
        )

        receipt_home = seed_home("bootstrap-receipt", manifest=False, receipt=receipt_payload())
        require(
            reason(
                sync(
                    receipt_home,
                    "--bootstrap-loaded-readback",
                    "--operator-checkpoint",
                    str(checkpoint),
                )
            )
            == "bootstrap_not_applicable",
            "bootstrap must reject an existing receipt",
        )
        require(
            reason(sync(seed_home("bootstrap-no-checkpoint", manifest=False), "--bootstrap-loaded-readback"))
            == "bootstrap_checkpoint_invalid",
            "bootstrap without checkpoint must fail",
        )
        invalid_checkpoint = tmp_path / "invalid-checkpoint.json"
        write(invalid_checkpoint, json.dumps({"command": "missing fields"}))
        require(
            reason(
                sync(
                    seed_home("bootstrap-invalid-checkpoint", manifest=False),
                    "--bootstrap-loaded-readback",
                    "--operator-checkpoint",
                    str(invalid_checkpoint),
                )
            )
            == "bootstrap_checkpoint_invalid",
            "bootstrap invalid checkpoint must fail",
        )

    print("[PASS] loaded-state readback sync matrix")


def test_sync_retired_skills_move_only_matching_copies():
    """A retired skill directory moves to the backup only when its files and digests match; others stay and are reported."""
    script = SYNC.read_text(encoding="utf-8")
    start = script.index("RETIRED_SKILLS=(")
    block = script[start:script.index("\nretire_skills check\n", start)]
    entries = block.split("RETIRED_SKILLS=(", 1)[1].split(")", 1)[0].split()
    names = sorted({entry.strip('"').split("|", 1)[0] for entry in entries})
    require(names == ["verification-loop"], f"unexpected retired skill list: {names}")
    require(script.count("\nretire_skills check\n") == 1 and script.count("\nretire_skills move\n") == 1,
            "sync must check the retired skills once before its writes and move them once")
    require(script.index("\nretire_skills check\n") < script.index("rsync -a --exclude '/.system/'")
            < script.index("\nretire_skills move\n"),
            "sync must check retired skills before writing and move them after the skill sync")
    for name in names:
        require(not (ROOT / "codex" / "skills" / name).exists(), f"retired skill is back in the source: {name}")

    require(all(len(entry.strip('"').split("|")[2]) == 64 for entry in entries),
            "each retired skill entry must record a full sha256")
    # The behavior is checked on a synthetic entry, so the test needs no Git history.
    original = b"retired skill text\n"
    entry = ["retired-sample", "SKILL.md", hashlib.sha256(original).hexdigest()]
    test_block = "RETIRED_SKILLS=(\n  \"" + "|".join(entry) + "\"\n)" + block.split(")", 1)[1]

    def retire(home, action, stamp="20261201T000000Z"):
        return run(
            ["bash", "-c", 'set -euo pipefail\nCODEX_HOME="$1"\nRUNTIME_BACKUP_DIR="$1/runtime-backups/$3/"\n'
             + test_block + '\nretire_skills "$2"\n', "retire", str(home), action, stamp]
        )

    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / "codex"
        target = home / "skills" / entry[0]
        backup = home / "runtime-backups" / "20261201T000000Z" / "retired" / "skills" / entry[0]
        (home / "skills").mkdir(parents=True)
        code, out, err = retire(home, "move")
        require(code == 0 and out == "" and err == "" and not (home / "runtime-backups").exists(),
                f"an absent retired skill must be a no-op: {err or out}")

        write(target / entry[1], original.decode("utf-8"))
        code, out, err = retire(home, "check")
        require(code == 0 and target.is_dir() and not (home / "runtime-backups").exists(),
                f"check must not move anything: {err or out}")

        # A changed copy, or one with an extra file, is kept and reported.
        for change in ("content", "extra"):
            if change == "content":
                write(target / entry[1], original.decode("utf-8") + "local edit\n")
            else:
                write(target / entry[1], original.decode("utf-8"))
                write(target / "notes.md", "local\n")
            code, out, err = retire(home, "move")
            require(code == 0 and target.is_dir() and not backup.exists()
                    and f"Retired skill kept: its files differ from the retired copy: {target}" in err,
                    f"a {change} change must keep the directory and report it: {err or out}")
            if change == "extra":
                (target / "notes.md").unlink()
        write(target / entry[1], original.decode("utf-8"))

        # Links are refused before any write.
        outside = Path(tmp) / "outside"
        outside.mkdir()
        moved = Path(tmp) / "moved"
        target.rename(moved)
        target.symlink_to(moved)
        for action in ("check", "move"):
            code, out, err = retire(home, action)
            require(code == 1 and f"Retired skill target is not a directory: {target}" in err and moved.is_dir(),
                    f"{action} must refuse a retired skill that is a link: {err or out}")
        target.unlink()
        moved.rename(target)
        stamp_dir = home / "runtime-backups" / "20261201T000000Z"
        stamp_dir.mkdir(parents=True)
        for ancestor in (stamp_dir / "retired", stamp_dir / "retired" / "skills"):
            ancestor.parent.mkdir(exist_ok=True)
            ancestor.symlink_to(outside)
            code, out, err = retire(home, "move")
            require(code == 1 and f"Retired skill backup path is not a directory: {ancestor}" in err
                    and target.is_dir() and not any(outside.iterdir()),
                    f"move must refuse a backup path through a link: {err or out}")
            ancestor.unlink()
        write(backup / "SKILL.md", "earlier backup\n")
        code, out, err = retire(home, "move")
        require(code == 1 and f"Retired skill backup already exists: {backup}" in err and target.is_dir(),
                f"move must not overwrite a backup: {err or out}")

        code, out, err = retire(home, "move", "20261201T000001Z")
        retry = home / "runtime-backups" / "20261201T000001Z" / "retired" / "skills" / entry[0]
        require(code == 0 and not target.exists() and (retry / entry[1]).read_bytes() == original
                and "Retired skill backed up to" in out,
                f"a matching copy must move to the backup directory: {err or out}")
    print("[PASS] sync retired skills move only matching copies")


def test_sync_retired_hooks_check_before_move():
    """Each retired hook is checked before any write, moved to the backup directory, and moved again after a failed run."""
    script = SYNC.read_text(encoding="utf-8")
    start = script.index("RETIRED_HOOKS=(")
    block = script[start:script.index("\nretire_hooks check\n", start)]
    names = block.split("RETIRED_HOOKS=(", 1)[1].split(")", 1)[0].split()
    require(names == ["model_router.py", "shipq_dhf_preprompt.py"], f"unexpected retired hook list: {names}")
    require(script.count("\nretire_hooks check\n") == 1 and script.count("\nretire_hooks move\n") == 1,
            "sync must check the retired hooks once before its writes and move them once")
    require(script.index("\nretire_hooks check\n") < script.index("\nretire_hooks move\n"),
            "sync must check the retired hooks before it moves them")
    for name in names:
        require(not (ROOT / "codex" / "hooks" / name).exists(), f"retired hook is back in the source: {name}")

    def retire(home, action, stamp="20261201T000000Z"):
        return run(
            ["bash", "-c", 'set -euo pipefail\nCODEX_HOME="$1"\nRUNTIME_BACKUP_DIR="$1/runtime-backups/$3/"\n'
             + block + '\nretire_hooks "$2"\n', "retire", str(home), action, stamp]
        )

    for name in names:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "codex"
            target = home / "hooks" / name
            backup = home / "runtime-backups" / "20261201T000000Z" / "retired" / "hooks" / name
            (home / "hooks").mkdir(parents=True)

            code, out, err = retire(home, "move")
            require(code == 0 and out == "" and not (home / "runtime-backups").exists(),
                    f"an absent retired hook must be a no-op: {name}: {err or out}")

            target.symlink_to(home / "elsewhere.py")
            for action in ("check", "move"):
                code, out, err = retire(home, action)
                require(code == 1 and f"Retired hook target is not a regular file: {target}" in err,
                        f"{action} must refuse a retired hook that is a link: {name}: {err or out}")
            require(target.is_symlink() and not (home / "runtime-backups").exists(),
                    f"a refused retired hook must be left in place: {name}")
            target.unlink()
            target.mkdir()
            code, out, err = retire(home, "check")
            require(code == 1 and "is not a regular file" in err, f"check must refuse a directory: {name}")
            target.rmdir()

            write(target, "installed copy\n")
            code, out, err = retire(home, "check")
            require(code == 0 and target.is_file() and not (home / "runtime-backups").exists(),
                    f"check must not move anything: {name}: {err or out}")

            # A file or a link on the way to the backup is refused before any write.
            stamp_dir = home / "runtime-backups" / "20261201T000000Z"
            outside = Path(tmp) / "outside"
            outside.mkdir()
            stamp_dir.mkdir(parents=True)
            for make in (lambda p: p.write_text("a file\n", encoding="utf-8"), lambda p: p.symlink_to(outside)):
                for ancestor in (stamp_dir / "retired", stamp_dir / "retired" / "hooks"):
                    ancestor.parent.mkdir(exist_ok=True)
                    make(ancestor)
                    for action in ("check", "move"):
                        code, out, err = retire(home, action)
                        require(code == 1 and f"Retired hook backup path is not a directory: {ancestor}" in err
                                and target.read_text(encoding="utf-8") == "installed copy\n"
                                and not any(outside.iterdir()),
                                f"{action} must refuse a backup path through a file or a link: {name}: {err or out}")
                    ancestor.unlink()
                    if ancestor.name == "hooks":
                        ancestor.parent.rmdir()
            stamp_dir.rmdir()
            (home / "runtime-backups").rmdir()
            write(backup, "earlier backup\n")
            code, out, err = retire(home, "move")
            require(code == 1 and f"Retired hook backup already exists: {backup}" in err and target.is_file()
                    and backup.read_text(encoding="utf-8") == "earlier backup\n",
                    f"move must not overwrite a backup: {name}: {err or out}")

            code, out, err = retire(home, "move", "20261201T000001Z")
            retry = home / "runtime-backups" / "20261201T000001Z" / "retired" / "hooks" / name
            require(code == 0 and not target.exists() and retry.read_text(encoding="utf-8") == "installed copy\n"
                    and f"Retired hook backed up to" in out,
                    f"a later run must move the hook to its own backup directory: {name}: {err or out}")

    # Two installed retired hooks: a conflict for the second one is found before the first one is moved.
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / "codex"
        stamp_dir = home / "runtime-backups" / "20261201T000000Z" / "retired" / "hooks"
        for name in names:
            write(home / "hooks" / name, f"installed {name}\n")
        write(stamp_dir / names[-1], "earlier backup\n")
        code, out, err = retire(home, "move")
        require(code == 1 and "Retired hook backup already exists" in err
                and all((home / "hooks" / name).is_file() for name in names) and not (stamp_dir / names[0]).exists(),
                f"move must check every retired hook before it moves one: {err or out}")
        code, out, err = retire(home, "move", "20261201T000001Z")
        later = home / "runtime-backups" / "20261201T000001Z" / "retired" / "hooks"
        require(code == 0 and all((later / name).read_text(encoding="utf-8") == f"installed {name}\n" for name in names)
                and not any((home / "hooks" / name).exists() for name in names),
                f"a later run must move every retired hook: {err or out}")

        # A hooks directory that is a link is refused: the move would take a file out of another directory.
        real = Path(tmp) / "real-hooks"
        real.mkdir()
        write(real / names[0], "another directory\n")
        linked = Path(tmp) / "linked" / "codex"
        linked.mkdir(parents=True)
        (linked / "hooks").symlink_to(real)
        for action in ("check", "move"):
            code, out, err = retire(linked, action)
            require(code == 1 and f"Retired hook directory is a link: {linked / 'hooks'}" in err
                    and (real / names[0]).is_file() and not (linked / "runtime-backups").exists(),
                    f"{action} must refuse a hooks directory that is a link: {err or out}")
    print("[PASS] sync checks each retired hook before any write and moves it to the backup directory")


def test_selected_skill_sync_contract():
    code, out, err = run([sys.executable, str(ROOT / "tests" / "test_selected_skill_sync.py")])
    require(code == 0, f"selected skill sync contract failed: {err or out}")
    print("[PASS] selected skill sync preserves source attestation and runtime boundaries")


def test_sync_renders_template_and_copies_skills():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        codex_home = tmp_path / ".codex"
        agent_specs = {
            "ai_researcher": ("gpt-5.6-sol", "high", "read-only"),
            "apple_platform": ("gpt-5.6-terra", "high", "workspace-write"),
            "architect": ("gpt-5.6-sol", "high", "read-only"),
            "browser_qa": ("gpt-5.6-luna", "medium", "read-only"),
            "elixir_orchestrator": ("gpt-5.6-sol", "high", "workspace-write"),
            "explorer": ("gpt-5.6-sol", "low", "read-only"),
            "operations_release": ("gpt-5.6-sol", "high", "read-only"),
            "product_content": ("gpt-5.6-terra", "medium", "workspace-write"),
            "python_data": ("gpt-5.6-terra", "high", "workspace-write"),
            "reviewer": ("gpt-5.6-sol", "high", "read-only"),
            "security_privacy": ("gpt-5.6-sol", "high", "read-only"),
            "web_cloudflare": ("gpt-5.6-terra", "high", "workspace-write"),
            "worker": ("gpt-5.6-sol", "medium", "workspace-write"),
        }
        actual_agent_names = {path.stem for path in (ROOT / "codex" / "agents").glob("*.toml")}
        require(actual_agent_names == set(agent_specs),
                f"custom-agent roster drifted: {sorted(actual_agent_names)}")
        for name, (model, effort, sandbox) in agent_specs.items():
            source = ROOT / "codex" / "agents" / f"{name}.toml"
            require(source.is_file(), f"missing custom-agent source: {source}")
            text = source.read_text(encoding="utf-8")
            for setting in [
                f'name = "{name}"',
                f'model = "{model}"',
                f'model_reasoning_effort = "{effort}"',
                f'sandbox_mode = "{sandbox}"',
                "description = ",
                "developer_instructions = ",
            ]:
                require(setting in text, f"{name} custom-agent missing setting: {setting}")
        existing_agent = codex_home / "agents" / "explorer.toml"
        write(existing_agent, "pre-sync explorer\n")
        retired_hooks = [codex_home / "hooks" / ("model" + "_router.py"), codex_home / "hooks" / "shipq_dhf_preprompt.py"]
        for retired_hook in retired_hooks:
            write(retired_hook, f"retired hook {retired_hook.name}\n")
        local_hosts = codex_home / "remote-hosts.local.md"
        write(local_hosts, "# local hosts\n- alias: `fixture-host`\n")
        runtime_only_skill = codex_home / "skills" / "runtime-only-fixture" / "SKILL.md"
        write(
            runtime_only_skill,
            "---\nname: runtime-only-fixture\ndescription: Runtime-only preservation fixture.\n---\n",
        )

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
        require(code == 0, f"sync failed: {err or out}")

        rendered = (codex_home / "config.toml").read_text(encoding="utf-8")
        for setting in [
            'model = "gpt-6.2-sol"',
            "model_context_window = 1000000",
            "model_auto_compact_token_limit = 900000",
            'model_reasoning_effort = "low"',
            'personality = "pragmatic"',
        ]:
            require(setting in active_toml_lines(rendered), f"rendered config missing owner D1 setting: {setting}")
        require('model = "gpt-5.5"' not in active_toml_lines(rendered), "rendered config must not use gpt-5.5")
        require("${NPM_GLOBAL_BIN}" not in rendered, "npm global bin placeholder should be replaced")
        require('[mcp_servers."chrome-devtools"]' in rendered, "chrome-devtools MCP should be rendered")
        require("--no-usage-statistics" in rendered, "chrome-devtools MCP should disable usage statistics")
        require("--no-performance-crux" in rendered, "chrome-devtools MCP should disable CrUX lookups")
        require("hooks = true" in active_toml_lines(rendered), "current hooks feature flag should be enabled")
        require("codex_hooks" not in active_toml_lines(rendered), "deprecated codex_hooks feature flag should be removed")
        require((codex_home / "AGENTS.md").exists(), "AGENTS.md should be copied")
        require((codex_home / "remote-access.md").exists(), "remote access policy should be copied")
        require((codex_home / "remote-hosts.md").exists(), "remote hosts registry should be copied")
        require(
            local_hosts.read_text(encoding="utf-8") == "# local hosts\n- alias: `fixture-host`\n",
            "sync must leave the machine-local remote-hosts.local.md unchanged",
        )
        require(
            not list(codex_home.glob("remote-hosts.local.md.backup.*")),
            "sync must not back up or touch remote-hosts.local.md",
        )
        require((codex_home / "runtime" / "tool-policy.json").exists(), "harness tool policy should be copied")
        require((codex_home / "runtime" / "resolve_codex_cli.sh").exists(), "Codex CLI resolver should be copied")
        require((codex_home / "runtime" / "evidence.schema.json").exists(), "harness evidence schema should be copied")
        require(
            (codex_home / "runtime" / "evidence" / "decision-evidence.schema.json").exists(),
            "decision schema should be copied",
        )
        require(
            (codex_home / "runtime" / "evidence" / "routine-gate-receipt.schema.json").exists(),
            "routine schema should be copied",
        )
        require((codex_home / "hooks" / "harness_guard.py").exists(), "harness guard hook should be copied")
        require((codex_home / "hooks" / "harness_observer.py").exists(), "harness observer hook should be copied")
        require((codex_home / "hooks" / "dhf_preprompt.py").exists(), "generic DHF dispatcher hook should be copied")
        for name in agent_specs:
            source = ROOT / "codex" / "agents" / f"{name}.toml"
            target = codex_home / "agents" / f"{name}.toml"
            require(target.read_bytes() == source.read_bytes(), f"runtime custom-agent should match source: {name}")
        explorer_backups = list((codex_home / "agents").glob("explorer.toml.backup.*"))
        require(len(explorer_backups) == 1, "existing custom-agent should receive one timestamped backup")
        require(explorer_backups[0].read_text(encoding="utf-8") == "pre-sync explorer\n",
                "custom-agent backup should preserve the prior file")
        for retired_hook in retired_hooks:
            require(not retired_hook.exists(), f"retired hook should be removed from the runtime hook path: {retired_hook.name}")
            retired_backups = list((codex_home / "runtime-backups").rglob(retired_hook.name))
            require(len(retired_backups) == 1, f"retired hook should receive one runtime backup: {retired_hook.name}")
            require(retired_backups[0].parent.name == "hooks" and retired_backups[0].parent.parent.name == "retired",
                    f"retired hook backup should be under retired/hooks: {retired_backups[0]}")
            require(retired_backups[0].read_text(encoding="utf-8") == f"retired hook {retired_hook.name}\n",
                    f"retired hook backup should preserve the prior file: {retired_hook.name}")
        verifier = VERIFY.read_text(encoding="utf-8")
        for check_name in (
            "codex_retired_router_source_absent",
            "codex_retired_router_runtime_absent",
            "codex_retired_shipq_adapter_source_absent",
            "codex_retired_shipq_adapter_runtime_absent",
        ):
            require(check_name in verifier, f"environment verifier should keep the retired-hook check: {check_name}")
        deployed_manifest = codex_home / "harness" / "deployed-manifest.json"
        require(deployed_manifest.is_file(), "ordinary full sync must atomically refresh the deployed manifest")
        deployed = json.loads(deployed_manifest.read_text(encoding="utf-8"))
        require(
            "hooks/dhf_preprompt.py" in {item["path"] for item in deployed["files"]},
            "ordinary sync manifest must cover non-seven canonical hooks",
        )
        require(
            (codex_home / "remote-access.md").read_text(encoding="utf-8")
            == (ROOT / "codex" / "remote-access.md").read_text(encoding="utf-8"),
            "runtime remote-access.md should match source",
        )
        require(
            (codex_home / "runtime" / "tool-policy.json").read_text(encoding="utf-8")
            == (ROOT / "codex" / "runtime" / "tool-policy.json").read_text(encoding="utf-8"),
            "runtime harness tool policy should match source",
        )
        require(
            (codex_home / "runtime" / "evidence.schema.json").read_text(encoding="utf-8")
            == (ROOT / "codex" / "runtime" / "evidence.schema.json").read_text(encoding="utf-8"),
            "runtime harness evidence schema should match source",
        )
        require(not (codex_home / "workflow").exists(), "retired codex workflow must not be deployed")

        # skills/.system is host-owned: the repository keeps a snapshot, the sync does not deploy it.
        expected_skills = count_top_dirs(ROOT / "codex" / "skills") - 1
        actual_skills = count_top_dirs(codex_home / "skills")
        require(not (codex_home / "skills" / ".system").exists(),
                "sync must leave skills/.system for the host to create")
        require(
            actual_skills == expected_skills + 1,
            f"managed skills plus runtime-only fixture count mismatch: {actual_skills} != {expected_skills + 1}",
        )
        require(runtime_only_skill.exists(), "sync should preserve runtime-only local skills")
        require(
            (codex_home / "skills" / "delivery-harness-framework" / "evals" / "evals.json").exists(),
            "skill support files should be copied with the skill",
        )
        for retired in ("gstack", "gstack-qa", "gstack-ship", "browse", "qa", "review", "office-hours", "sepia", "ccwf-systematic-debugging"):
            require(not (codex_home / "skills" / retired).exists(), f"retired skill must not be deployed: {retired}")
        delivery_harness_skill = codex_home / "skills" / "delivery-harness-framework" / "SKILL.md"
        delivery_harness_agent = codex_home / "skills" / "delivery-harness-framework" / "agents" / "openai.yaml"
        require(delivery_harness_skill.exists(), "delivery harness framework skill should be copied")
        require(delivery_harness_agent.exists(), "delivery harness framework OpenAI agent metadata should be copied")
        require(
            delivery_harness_skill.read_text(encoding="utf-8")
            == (ROOT / "codex" / "skills" / "delivery-harness-framework" / "SKILL.md").read_text(encoding="utf-8"),
            "runtime delivery harness framework skill should match source",
        )
        require(
            delivery_harness_agent.read_text(encoding="utf-8")
            == (ROOT / "codex" / "skills" / "delivery-harness-framework" / "agents" / "openai.yaml").read_text(encoding="utf-8"),
            "runtime delivery harness framework agent metadata should match source",
        )

    print("[PASS] sync render + skills copy")


def test_sync_rejects_retired_hook_nonregular_before_runtime_writes():
    with tempfile.TemporaryDirectory() as tmp:
        codex_home = Path(tmp) / ".codex"
        config = codex_home / "config.toml"
        hooks_config = codex_home / "hooks.json"
        write(config, "sentinel config\n")
        write(hooks_config, "sentinel hooks\n")
        retired_hook = codex_home / "hooks" / ("model" + "_router.py")
        retired_hook.parent.mkdir(parents=True, exist_ok=True)
        retired_hook.symlink_to(retired_hook.parent / "missing-target.py")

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
        require(code != 0 and "not a regular file" in (err or out),
                "sync should reject a non-regular retired hook target")
        require(config.read_text(encoding="utf-8") == "sentinel config\n",
                "retired-hook preflight failure must not change config")
        require(hooks_config.read_text(encoding="utf-8") == "sentinel hooks\n",
                "retired-hook preflight failure must not change hooks config")
        require(retired_hook.is_symlink(), "retired-hook preflight failure must preserve the rejected target")

    print("[PASS] retired hook preflight is fail-closed")


def test_sync_preserves_runtime_plugin_state():
    import tomllib

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        codex_home = tmp_path / "codex home"
        plugin_cache = codex_home / "plugins/cache/superpowers-dev/superpowers/6.2.0"
        disabled_paths = [str(plugin_cache / "skills" / name / "SKILL.md")
                          for name in ("using-superpowers", "brainstorming")]
        other_skill = str(plugin_cache / "skills/test-driven-development/SKILL.md")
        local_skill = str(codex_home / "skills/runtime-only/SKILL.md")
        write(plugin_cache / "sentinel.txt", "preserve cached plugin\n")
        cache_before = snapshot_tree(plugin_cache)
        write(
            codex_home / "config.toml",
            'model = "gpt-5.5"\n'
            'notify = ["/tmp/Codex Computer Use.app/client", "turn-ended"]\n\n'
            '  approval_policy = "on-request"\n'
            "owner_list = [\n  \"one\",\n  \"two\",\n]\n\n"
            'owner_text = """\nfirst line\n[example]\nmodel = "inside a string"\nlast line\n"""\n'
            "'literal-quoted key' = 7\n"
            'mcp_servers.owner-dotted.command = "/opt/owner/dotted"\n'
            "\n"
            "[features]\n"
            "codex_hooks = true\n"
            "memories = true\n"
            "chronicle = true\n\n"
            "[mcp_servers.chrome-devtools]\n"
            'command = "/opt/owner/old-chrome-devtools"\n\n'
            "[tui]\n"
            'theme = "owner-choice"\n\n'
            "[tui.model_availability_nux]\n"
            "seen = 3\n\n"
            "[sandbox_workspace_write] # owner settings\n"
            "network_access = true\n\n"
            "[mcp_servers.owner-added]\n"
            'command = "/opt/owner/server"\n\n'
            "[[owner_array]]\n"
            'name = "first"\n\n'
            "[owner_array.options]\n"
            "level = 1\n\n"
            "[[owner_array]]\n"
            'name = "second"\n\n'
            "[owner_array.options]\n"
            "level = 2\n\n"
            "[[hooks.PreToolUse]]\n"
            'matcher = "stale"\n\n'
            "[[hooks.PreToolUse.hooks]]\n"
            'type = "command"\n'
            'command = "/tmp/stale-hook.sh"\n\n'
            '[["hooks".PreCompact]]\n'
            'matcher = "*"\n\n'
            '[["hooks".PreCompact.hooks]]\n'
            'type = "command"\n'
            'command = "/tmp/stale-quoted-hook.sh"\n\n'
            "[mcp_servers.node_repl]\n"
            'command = "/Applications/Codex.app/Contents/Resources/node_repl"\n'
            "args = []\n\n"
            "[mcp_servers.node_repl.env]\n"
            'BROWSER_USE_AVAILABLE_BACKENDS = "chrome,iab"\n'
            'BROWSER_USE_MARKETPLACE_NAME = "openai-bundled"\n\n'
            '[plugins."browser-use@openai-bundled"]\n'
            "enabled = true\n"
            'install_source = "runtime"\n\n'
            '[plugins."browser@openai-bundled"]\n'
            "enabled = true\n\n"
            '[plugins."computer-use@openai-bundled"]\n'
            "enabled = true\n\n"
            '[plugins."github@openai-curated"]\n'
            "enabled = true\n\n"
            "[marketplaces.openai-bundled]\n"
            'source_type = "local"\n'
            'source = "/tmp/openai-bundled"\n\n'
            '[projects."/tmp/project"]\n'
            'trust_level = "trusted"\n\n'
            "[hooks.state]\n\n"
            '[hooks.state."/tmp/hooks.json:pre_tool_use:0:0"]\n'
            'trusted_hash = "sha256:test"\n\n'
            "[desktop]\n"
            "preventSleepWhileRunning = true\n\n"
            "[memories]\n"
            "generate_memories = true\n\n"
            f'[[skills.config]]\npath = {json.dumps(disabled_paths[0])}\nenabled = true\n\n'
            f'[[skills.config]]\npath = {json.dumps(local_skill)}\nenabled = false\n\n'
            f'[[skills.config]]\npath = {json.dumps(other_skill)}\nenabled = true\n',
        )
        host_system_skill = codex_home / "skills/.system/imagegen/SKILL.md"
        write(host_system_skill, "---\nname: imagegen\ndescription: Shipped by the host.\n---\n")
        write(codex_home / "skills/.system/.codex-system-skills.marker", "host-marker\n")
        system_before = snapshot_tree(codex_home / "skills/.system")
        foreign_hooks = json.dumps({"hooks": {"PreToolUse": [{"_foreign": True, "hooks": [
            {"type": "command", "command": "/Applications/Foreign.app/hook.sh processing"}]}]}})
        write(codex_home / "hooks.json", foreign_hooks)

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
        require(code == 0, f"sync failed: {err or out}")
        require((codex_home / "hooks.json").read_text(encoding="utf-8") == foreign_hooks,
                "sync must leave another tool's hooks.json byte-identical")
        require(not list(codex_home.glob("hooks.json.backup.*")),
                "sync must not back up or rewrite hooks.json")
        synced_hooks = tomllib.loads((codex_home / "config.toml").read_text(encoding="utf-8"))["hooks"]
        require(synced_hooks["PreToolUse"][0]["hooks"][0]["command"] == "/usr/bin/python3 ~/.codex/hooks/harness_guard.py"
                and synced_hooks == load_source_hooks()["hooks"] | {"state": synced_hooks.get("state", {})},
                "sync must render the template's hook registration into config.toml")

        rendered = (codex_home / "config.toml").read_text(encoding="utf-8")
        for expected in [
            'notify = ["/tmp/Codex Computer Use.app/client", "turn-ended"]',
            "memories = true",
            "chronicle = true",
            "[mcp_servers.node_repl]",
            "[mcp_servers.node_repl.env]",
            '[plugins."browser@openai-bundled"]',
            'install_source = "runtime"',
            '[plugins."computer-use@openai-bundled"]',
            '[plugins."github@openai-curated"]',
            "[marketplaces.openai-bundled]",
            '[projects."/tmp/project"]',
            '[hooks.state."/tmp/hooks.json:pre_tool_use:0:0"]',
            "[desktop]",
            "[memories]",
        ]:
            require(expected in rendered, f"sync should preserve runtime config: {expected}")
        merged = tomllib.loads(rendered)
        require(merged["model"] == tomllib.loads(CONFIG_TEMPLATE.read_text(encoding="utf-8"))["model"], "the template keeps authority over the keys it sets")
        require(merged["approval_policy"] == "on-request" and merged["owner_list"] == ["one", "two"],
                "sync must keep top-level keys the template does not set")
        require(merged["owner_text"] == 'first line\n[example]\nmodel = "inside a string"\nlast line\n'
                and merged["literal-quoted key"] == 7 and "example" not in merged,
                "a key-looking or header-looking line inside a multi-line string is part of that string")
        require(merged["tui"] == {"theme": "owner-choice", "model_availability_nux": {"seen": 3}}
                and merged["sandbox_workspace_write"] == {"network_access": True}
                and merged["mcp_servers"]["owner-added"] == {"command": "/opt/owner/server"}
                and merged["owner_array"] == [{"name": "first", "options": {"level": 1}},
                                           {"name": "second", "options": {"level": 2}}],
                "sync must keep tables the template does not define")
        require(merged["mcp_servers"]["chrome-devtools"]["command"].endswith("/chrome-devtools-mcp"),
                "a table the template defines under another spelling is not declared twice")
        require(merged["mcp_servers"]["owner-dotted"] == {"command": "/opt/owner/dotted"}
                and merged["features"]["hooks"] is True,
                "a top-level dotted key that writes into a table follows that table's rule")
        require("/tmp/stale-hook.sh" not in rendered and "/tmp/stale-quoted-hook.sh" not in rendered, "hook registration still comes only from the template")
        require("Kept runtime-only config entries" in out and "[tui]" in out and "approval_policy" in out,
                f"sync must say which runtime-only entries it kept: {out}")
        require("rewritten from its parsed settings" not in out,
                f"an ordinary config.toml keeps its text and comments: {out}")
        require(snapshot_tree(codex_home / "skills/.system") == system_before,
                "sync must not write into the host-owned skills/.system")
        require(
            rendered.count('[plugins."browser-use@openai-bundled"]') == 1,
            "template plugin blocks should not be duplicated",
        )
        require("hooks = true" in active_toml_lines(rendered), "sync should migrate to the current hooks feature flag")
        require("codex_hooks" not in active_toml_lines(rendered), "sync should drop the deprecated codex_hooks alias")
        config = tomllib.loads(rendered)
        entries = config["skills"]["config"]
        overrides = {entry["path"]: entry["enabled"] for entry in entries}
        require(all(overrides.get(path) is False for path in disabled_paths),
                "sync must disable both old Superpowers entries under the target home")
        require(overrides.get(local_skill) is False and overrides.get(other_skill) is True,
                "sync must preserve non-target skill overrides")
        require(len(entries) == len(overrides) == 4, "skill overrides must not be duplicated")
        require(config["memories"] == {"generate_memories": True},
                "skill arrays must not leak into the preceding config table")
        require(snapshot_tree(plugin_cache) == cache_before, "sync must preserve plugin cache")

        # A spelling the text merge does not read: entries written inline in a parent table.
        inline_home = tmp_path / "inline home"
        write(inline_home / "config.toml",
              "[mcp_servers]\n"
              'chrome-devtools = { command = "/opt/owner/old" }\n'
              'owner-inline = { command = "/opt/owner/inline" }\n\n'
              "[features]\nfeatures_owner_flag = true\n")
        code, out, err = run([str(SYNC), "--repo-root", str(ROOT), "--codex-home", str(inline_home),
                              "--skip-superpowers-sync"])
        require(code == 0, f"sync must complete on a valid config.toml in any spelling: {err or out}")
        inline = tomllib.loads((inline_home / "config.toml").read_text(encoding="utf-8"))
        require("rewritten from its parsed settings" in out
                and inline["mcp_servers"]["owner-inline"] == {"command": "/opt/owner/inline"}
                and inline["mcp_servers"]["chrome-devtools"]["command"].endswith("/chrome-devtools-mcp")
                and inline["features"]["features_owner_flag"] is True
                and inline["hooks"] == load_source_hooks()["hooks"],
                f"the parsed merge keeps owner entries and template authority: {out}")
        source = phase0_root_snapshot()
        origin = make_bare_origin_from(source, tmp_path / "origin.git")
        env = os.environ.copy()
        env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0=f"url.{origin}.insteadOf",
                   GIT_CONFIG_VALUE_0=phase0_git(source, "config", "--get", "remote.origin.url"))
        code, out, err = run([str(SYNC), "--repo-root", str(ROOT), "--codex-home", str(codex_home),
                              "--skip-superpowers-sync"], env=env)
        require(code == 0, f"repeat sync failed: {err or out}")
        require(tomllib.loads((codex_home / "config.toml").read_text()) == config,
                "repeat sync must preserve the same configuration")

    print("[PASS] sync preserves runtime plugin state")


def test_sync_moves_hook_state_with_its_hook():
    """Owner hook on/off choices follow the hook's command when template positions move (SHI-631)."""
    import tomllib

    spec = importlib.util.spec_from_file_location("hook_registration_state_test", HOOK_REGISTRATION)
    hook_registration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook_registration)
    with tempfile.TemporaryDirectory() as tmp:
        # A non-ASCII path checks that moved headers are not re-escaped.
        codex_home = Path(tmp) / "测试" / ".codex"
        state = str(codex_home / "config.toml")
        dispatcher = "/usr/bin/python3 ~/.codex/hooks/dhf_preprompt.py"
        retired = "/usr/bin/python3 ~/.codex/hooks/model_router.py"
        naming = "/usr/bin/python3 ~/.codex/hooks/session_start_require_naming.py"
        bearing = "/usr/bin/python3 ~/.codex/hooks/session_bearing.py"
        recorder = "/usr/bin/python3 ~/.codex/hooks/compaction_recorder.py"
        # An older registration: the dispatcher was the first prompt hook and a
        # since-retired hook came second. The owner disabled the dispatcher.
        write(
            codex_home / "config.toml",
            'model = "gpt-6.2-sol"\n'
            'owner_note = """\n'
            f'[hooks.state."{state}:user_prompt_submit:0:5"]\n'
            'enabled = false\n'
            '"""\n\n'
            "[[hooks.UserPromptSubmit]]\n"
            'matcher = "*"\n'
            "[[hooks.UserPromptSubmit.hooks]]\n"
            'type = "command"\n'
            f'command = "{dispatcher}"\n'
            "[[hooks.UserPromptSubmit.hooks]]\n"
            'type = "command"\n'
            f'command = "{retired}"\n\n'
            "[[hooks.PreToolUse]]\n"
            'matcher = "*"\n'
            "[[hooks.PreToolUse.hooks]]\n"
            'type = "command"\n'
            "command = '/usr/bin/python3 ~/.codex/hooks/harness_guard.py'\n\n"
            # The SessionStart registration before SHI-701: the bearing shared the
            # startup group with the naming rule, and the recorder led the "*" group.
            "[[hooks.SessionStart]]\n"
            'matcher = "startup"\n'
            "[[hooks.SessionStart.hooks]]\n"
            'type = "command"\n'
            f'command = "{naming}"\n'
            "[[hooks.SessionStart.hooks]]\n"
            'type = "command"\n'
            f'command = "{bearing}"\n\n'
            "[[hooks.SessionStart]]\n"
            'matcher = "*"\n'
            "[[hooks.SessionStart.hooks]]\n"
            'type = "command"\n'
            f'command = "{recorder}"\n\n'
            f'[hooks.state."{state}:session_start:0:0"]\n'
            'trusted_hash = "sha256:naming"\n\n'
            f'[hooks.state."{state}:session_start:0:1"]\n'
            'trusted_hash = "sha256:bearing"\n\n'
            f'[hooks.state."{state}:session_start:1:0"]\n'
            'trusted_hash = "sha256:recorder"\n\n'
            f'[hooks.state."{state}:user_prompt_submit:0:0"]\n'
            "enabled = false\n"
            'trusted_hash = "sha256:dispatcher"\n\n'
            f'[hooks.state."{state}:user_prompt_submit:0:1"] # the retired hook\n'
            "enabled = false\n\n"
            f'[hooks.state."{state}:user_prompt_submit:0:5"]\n'
            "enabled = false\n\n"
            f'[hooks.state."{state}:pre_tool_use:0:0"]\n'
            "enabled = false\n"
            'trusted_hash = "sha256:guard"\n',
        )
        code, out, err = run([str(SYNC), "--repo-root", str(ROOT), "--codex-home", str(codex_home),
                              "--skip-superpowers-sync"])
        require(code == 0, f"sync failed: {err or out}")
        text = (codex_home / "config.toml").read_text(encoding="utf-8")
        data = tomllib.loads(text)
        keys = set(data["hooks"]["state"])
        template = load_source_hooks()["hooks"]
        prompt = [h["command"] for g in template["UserPromptSubmit"] for h in g["hooks"]]
        moved_key = f"{state}:user_prompt_submit:0:{prompt.index(dispatcher)}"
        require(moved_key in keys and data["hooks"]["state"][moved_key] == {"enabled": False, "trusted_hash": "sha256:dispatcher"},
                f"the dispatcher's state must follow it to its new position: {sorted(keys)}")
        # SHI-701: the bearing moved to the group that runs at every session start, before the recorder.
        starts = {h["command"]: (g_index, h_index, group["matcher"]) for g_index, group in enumerate(template["SessionStart"])
                  for h_index, h in enumerate(group["hooks"])}
        require(starts[naming] == (0, 0, "startup") and starts[bearing] == (1, 0, "*") and starts[recorder] == (1, 1, "*"),
                f"the bearing must run at every session start, the naming rule at startup only: {starts}")
        for command, mark in ((naming, "naming"), (bearing, "bearing"), (recorder, "recorder")):
            key = f"{state}:session_start:{starts[command][0]}:{starts[command][1]}"
            require(data["hooks"]["state"].get(key) == {"trusted_hash": f"sha256:{mark}"},
                    f"the state of {mark} must follow its command to {key}: {sorted(keys)}")
        guard = "/usr/bin/python3 ~/.codex/hooks/harness_guard.py"
        require(sorted(hook_registration.disabled_managed_commands(text)) == sorted([dispatcher, guard]),
                f"the dispatcher and the Guard (registered with a literal string) stay disabled: "
                f"{hook_registration.disabled_managed_commands(text)}")
        require(f"{state}:user_prompt_submit:0:5" not in keys,
                "a state entry that points at no hook must be dropped")
        require(f"{state}:pre_tool_use:0:0" in keys, "an entry whose hook did not move stays as it was")
        require(data["owner_note"] == f'[hooks.state."{state}:user_prompt_submit:0:5"]\nenabled = false\n',
                "a header-like line inside a string must not be moved or dropped")
        require(f"{state}:user_prompt_submit:0:1" not in keys or moved_key.endswith(":0:1"),
                "the retired hook's commented header must be dropped, not left beside a moved entry")
        require("Moved hooks.state entries" in out and "Dropped hooks.state entries" in out,
                f"sync should report moved and dropped entries: {out}")
    print("[PASS] sync moves hook state with its hook")


def test_sync_registers_and_installs_superpowers_plugin():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        codex_home = tmp_path / ".codex"
        bin_dir = tmp_path / "bin"
        log_path = tmp_path / "codex-commands.log"
        bin_dir.mkdir()
        seed_superpowers_plugin_checkout(codex_home)
        write_git_stub(bin_dir)
        write_executable(
            bin_dir / "codex",
            f"""#!/usr/bin/env bash
echo "CODEX_HOME=${{CODEX_HOME:-}}|$*" >> "{log_path}"
if [[ "$1" == "--version" ]]; then
  echo 'codex-cli 0.144.1'
  exit 0
fi
if [[ "$1 $2 $3" == "plugin marketplace list" ]]; then
  echo '{{"marketplaces":[]}}'
  exit 0
fi
if [[ "$1 $2 $3" == "plugin marketplace add" ]]; then
  echo '{{"ok":true}}'
  exit 0
fi
if [[ "$1 $2" == "plugin list" ]]; then
  echo '{{"installed":[{{"pluginId":"superpowers@superpowers-dev","installed":true,"enabled":true,"version":"6.1.1"}}],"available":[]}}'
  exit 0
fi
if [[ "$1 $2 $3" == "plugin add superpowers@superpowers-dev" ]]; then
  echo '{{"ok":true}}'
  exit 0
fi
echo "unexpected codex args: $*" >&2
exit 2
""",
        )

        env = os.environ.copy()
        env["PATH"] = f"{bin_dir}:{env['PATH']}"
        env["PHASE0_SOURCE_ROLE"] = "caller_worktree"
        proc = run_process(
            [
                str(SYNC),
                "--repo-root",
                str(ROOT),
                "--codex-home",
                str(codex_home),
            ],
            env=env,
        )
        require(proc.returncode == 0, f"sync should install plugin after marketplace registration: {proc.stderr or proc.stdout}")
        commands = log_path.read_text(encoding="utf-8")
        require(f"CODEX_HOME={codex_home}|plugin marketplace add {codex_home / 'superpowers'} --json" in commands,
                "sync should register the local superpowers-dev marketplace with the target CODEX_HOME")
        require(f"CODEX_HOME={codex_home}|plugin add superpowers@superpowers-dev --json" in commands,
                "sync should install the plugin after marketplace registration")

    print("[PASS] sync registers and installs superpowers plugin")


def test_sync_dry_run_matches_real_sync():
    """--dry-run writes nothing to the Codex home and lists exactly what the real sync then changes (SHI-637)."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo, _ = seed_runtime_sync_repo(tmp_path / "repo")
        phase0_commit_approval(repo)
        origin = make_bare_origin_from(repo, tmp_path / "origin.git")
        code, out, err = run(["git", "remote", "add", "origin", str(origin)], cwd=repo)
        require(code == 0, f"origin setup should work: {err or out}")
        codex_home = tmp_path / "home" / ".codex"
        sync_cmd = [str(SYNC), "--repo-root", str(repo), "--codex-home", str(codex_home), "--skip-superpowers-sync"]
        code, out, err = run(sync_cmd)
        require(code == 0, f"bootstrap sync failed: {err or out}")
        write(codex_home / "auth.json", "never copied\n")
        foreign_hooks = '{"hooks": {"_foreign": true}}'
        write(codex_home / "hooks.json", foreign_hooks)

        write(repo / "codex" / "AGENTS.md", "runtime contract v2\n")
        write(repo / "codex" / "hooks" / "new_hook.py", "# new hook\n")
        write(repo / "codex" / "agents" / "custom.toml", "name = \"v2\"\n")
        code, out, err = run(["git", "add", "codex"], cwd=repo)
        require(code == 0, f"v2 add failed: {err or out}")
        code, out, err = run(["git", "commit", "-m", "fixture v2"], cwd=repo)
        require(code == 0, f"v2 commit failed: {err or out}")
        phase0_commit_approval(repo)
        code, out, err = run(["git", "push", "origin", "main"], cwd=repo)
        require(code == 0, f"v2 push failed: {err or out}")
        prepare_test_loaded_readback(sync_cmd)

        def files() -> dict[str, bytes]:
            return {path.relative_to(codex_home).as_posix(): path.read_bytes()
                    for path in codex_home.rglob("*") if path.is_file()}

        before = files()
        proc = run_process([*sync_cmd, "--dry-run"])
        out = proc.stdout
        require(proc.returncode == 0, f"dry run failed: {proc.stderr or out}")
        require(files() == before, "dry run must not write to the Codex home")
        require("auth.json" not in out and "never copied" not in out, "dry run must not read credentials")
        previewed = {line.split(": ", 1)[1] for line in out.splitlines() if line.startswith("would ")}
        require("would change: AGENTS.md" in out and "would add: hooks/new_hook.py" in out,
                f"dry run should name the changed and added files: {out}")
        require("+runtime contract v2" in out, "dry run should show a text diff")
        require("hooks.json" not in previewed, "another tool's hooks.json must not be in the preview")

        code, out, err = run(sync_cmd)
        require(code == 0, f"real sync failed: {err or out}")
        after = files()
        actual = {rel for rel in set(before) | set(after)
                  if before.get(rel) != after.get(rel) and ".backup." not in rel
                  and not rel.startswith("runtime-backups/") and not rel.endswith(".lock")}
        require(previewed == actual, f"preview {sorted(previewed)} should match the real sync {sorted(actual)}")
        require(after["hooks.json"] == foreign_hooks.encode(), "hooks.json must stay byte-identical")

        # An absolute symlink in a managed folder must not let the sandbox sync write into the real home.
        victim = codex_home / "victim.toml"
        write(victim, "owner file\n")
        (codex_home / "agents" / "custom.toml").unlink()
        (codex_home / "agents" / "custom.toml").symlink_to(victim)
        write(repo / "codex" / "agents" / "custom.toml", "name = \"v3\"\n")
        for command in (["git", "add", "codex"], ["git", "commit", "-m", "fixture v3"]):
            code, out, err = run(command, cwd=repo)
            require(code == 0, f"v3 step failed: {err or out}")
        phase0_commit_approval(repo)
        code, out, err = run(["git", "push", "origin", "main"], cwd=repo)
        require(code == 0, f"v3 push failed: {err or out}")
        (codex_home / "harness" / "loaded-receipt.json").unlink(missing_ok=True)
        prepare_test_loaded_readback(sync_cmd)
        proc = run_process([*sync_cmd, "--dry-run"])
        require(proc.returncode == 0, f"dry run with a symlink failed: {proc.stderr or proc.stdout}")
        require(victim.read_text(encoding="utf-8") == "owner file\n", "dry run must not write through a symlink")
        require((codex_home / "agents" / "custom.toml").is_symlink(), "dry run must leave the real symlink in place")
        require("would change: agents/custom.toml" in proc.stdout, f"the linked file should be previewed: {proc.stdout}")

        # A link to another managed file stays an alias: a write through it shows on both paths.
        owner = codex_home / "agents" / "owner.toml"
        write(owner, "owner\n")
        (codex_home / "agents" / "custom.toml").unlink()
        (codex_home / "agents" / "custom.toml").symlink_to(owner)
        (codex_home / "harness" / "loaded-receipt.json").unlink(missing_ok=True)
        prepare_test_loaded_readback(sync_cmd)
        proc = run_process([*sync_cmd, "--dry-run"])
        require(proc.returncode == 0, f"dry run with an alias failed: {proc.stderr or proc.stdout}")
        require("would change: agents/owner.toml" in proc.stdout,
                f"a write through an alias should show on its target: {proc.stdout}")
        require(owner.read_text(encoding="utf-8") == "owner\n", "dry run must not write the alias target")
        (codex_home / "agents" / "custom.toml").unlink()
        owner.unlink()
        write(codex_home / "agents" / "custom.toml", "name = \"v2\"\n")

        # Files under a linked managed directory are previewed, and the real target is left alone.
        external = tmp_path / "external-agents"
        shutil.copytree(codex_home / "agents", external, symlinks=False)
        agents_link = codex_home / "agents"
        shutil.rmtree(agents_link)
        agents_link.symlink_to(external, target_is_directory=True)
        (codex_home / "harness" / "loaded-receipt.json").unlink(missing_ok=True)
        prepare_test_loaded_readback(sync_cmd)
        external_before = {path.name: path.read_bytes() for path in external.iterdir() if path.is_file()}
        proc = run_process([*sync_cmd, "--dry-run"])
        require(proc.returncode == 0, f"dry run with a linked folder failed: {proc.stderr or proc.stdout}")
        require("would change: agents/custom.toml" in proc.stdout,
                f"a file under a linked folder should be previewed: {proc.stdout}")
        require({path.name: path.read_bytes() for path in external.iterdir() if path.is_file()} == external_before,
                "dry run must not write into a linked folder's real target")

        # A permission-only change counts as a change in the comparison.
        sys.path.insert(0, str(ROOT / "scripts"))
        import sync_dry_run
        # A linked config.toml gets the same home-path rewrite in both directions as a regular one.
        fake_real = tmp_path / "fake-real"
        fake_sandbox = tmp_path / "fake-sandbox"
        owner_config = tmp_path / "owner-config.toml"
        write(owner_config, f'[hooks.state."{fake_real}/config.toml:pre_tool_use:0:0"]\nenabled = false\n')
        fake_real.mkdir()
        (fake_real / "config.toml").symlink_to(owner_config)
        sync_dry_run.copy_managed(fake_real, fake_sandbox)
        sandbox_text = (fake_sandbox / "config.toml").resolve().read_text(encoding="utf-8")
        require(str(fake_sandbox) in sandbox_text and str(fake_real) not in sandbox_text,
                f"a linked config should carry the sandbox path in the sandbox: {sandbox_text}")
        _, compared = sync_dry_run.content(fake_sandbox / "config.toml", "config.toml", fake_sandbox, fake_real)
        require(compared == owner_config.read_bytes(), "a linked config should compare with the real path restored")
        require(owner_config.read_text(encoding="utf-8").count(str(fake_real)) == 1, "the real linked config is unchanged")
        probe = tmp_path / "probe.sh"
        write(probe, "echo hi\n")
        probe.chmod(0o644)
        mode_before = sync_dry_run.content(probe, "probe.sh", tmp_path, tmp_path)
        probe.chmod(0o755)
        require(sync_dry_run.content(probe, "probe.sh", tmp_path, tmp_path) != mode_before,
                "a mode-only change must count as a change")
    print("[PASS] sync dry run matches the real sync")


def test_sync_transition_matrix_v0():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo, _ = seed_runtime_sync_repo(tmp_path / "repo")
        phase0_commit_approval(repo)
        first_commit = phase0_git(repo, "rev-parse", "HEAD")
        origin = make_bare_origin_from(repo, tmp_path / "origin.git")
        code, out, err = run(["git", "remote", "add", "origin", str(origin)], cwd=repo)
        require(code == 0, f"runtime sync fixture origin should be configured: {err or out}")
        codex_home = tmp_path / "home" / ".codex"
        sync_cmd = [
            str(SYNC),
            "--repo-root",
            str(repo),
            "--codex-home",
            str(codex_home),
            "--skip-superpowers-sync",
        ]

        code, out, err = run(sync_cmd)
        require(code == 0, f"first sync without a manifest should bootstrap: {err or out}")
        manifest_path = codex_home / "harness" / "sync-manifest.json"
        require(manifest_path.is_file(), "bootstrap sync should write the v0 manifest")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        require(manifest["source_commit"] == first_commit, "bootstrap manifest should record the source commit")
        require(manifest["schema_version"] == 3, "bootstrap manifest should use schema v3")
        require(
            manifest["loaded_readback"] == "bootstrap_operator_attested",
            "bootstrap manifest should record operator attestation",
        )

        prepare_test_loaded_readback(sync_cmd)
        equal_before = snapshot_tree(codex_home)
        code, out, err = run(sync_cmd)
        require(code == 0, f"equal source transition should be a no-op: {err or out}")
        require("source transition: equal" in f"{out}\n{err}", "equal transition should be reported explicitly")
        require(snapshot_tree(codex_home) == equal_before, "equal transition must not write the target tree")

        write(repo / "codex" / "AGENTS.md", "runtime contract v2\n")
        code, out, err = run(["git", "add", "codex/AGENTS.md"], cwd=repo)
        require(code == 0, f"forward fixture add should work: {err or out}")
        code, out, err = run(["git", "commit", "-m", "fixture v2"], cwd=repo)
        require(code == 0, f"forward fixture commit should work: {err or out}")
        phase0_commit_approval(repo)
        code, second_commit, err = run(["git", "rev-parse", "HEAD"], cwd=repo)
        require(code == 0, f"forward fixture rev-parse should work: {err or second_commit}")
        code, out, err = run(["git", "push", "origin", "main"], cwd=repo)
        require(code == 0, f"forward fixture push should work: {err or out}")

        stale_before = snapshot_tree(codex_home)
        code, out, err = run(["git", "checkout", "--detach", first_commit], cwd=repo)
        require(code == 0, f"stale fixture checkout should work: {err or out}")
        code, out, err = run(sync_cmd)
        require(code != 0, "stale_equal source transition should be rejected")
        require("stale_equal" in f"{out}\n{err}", "stale_equal rejection should name its verdict")
        require(snapshot_tree(codex_home) == stale_before, "stale_equal rejection must not partially write")

        code, out, err = run(["git", "checkout", "--detach", second_commit], cwd=repo)
        require(code == 0, f"forward fixture checkout should work: {err or out}")
        code, out, err = run(sync_cmd)
        require(code == 0, f"forward source transition should be allowed: {err or out}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        require(manifest["source_commit"] == second_commit, "forward sync should advance the manifest")

        downgrade_before = snapshot_tree(codex_home)
        code, out, err = run(["git", "checkout", "--detach", first_commit], cwd=repo)
        require(code == 0, f"downgrade fixture checkout should work: {err or out}")
        code, out, err = run(sync_cmd)
        require(code == 78, "runtime-newer source should be rejected with exit 78")
        require("runtime_newer_than_source" in f"{out}\n{err}",
                "runtime-newer rejection should name its stable reason")
        require(snapshot_tree(codex_home) == downgrade_before, "downgrade rejection must not partially write")

    print("[PASS] sync transition matrix v0")


def test_sync_goes_back_with_a_revert_commit():
    """Going back to the version before: a revert commit at the remote tip, then a full sync. Other ways are refused."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo, _ = seed_runtime_sync_repo(tmp_path / "repo")
        phase0_commit_approval(repo)
        first_commit = phase0_git(repo, "rev-parse", "HEAD")
        origin = make_bare_origin_from(repo, tmp_path / "origin.git")
        code, out, err = run(["git", "remote", "add", "origin", str(origin)], cwd=repo)
        require(code == 0, f"fixture origin should be configured: {err or out}")
        codex_home = tmp_path / "home" / ".codex"
        sync_cmd = [str(SYNC), "--repo-root", str(repo), "--codex-home", str(codex_home), "--skip-superpowers-sync"]
        hook = codex_home / "hooks" / "task_state.py"
        manifest_path = codex_home / "harness" / "sync-manifest.json"

        def commit_all(message):
            code, out, err = run(["git", "add", "-A"], cwd=repo)
            require(code == 0, f"{message}: add should work: {err or out}")
            code, out, err = run(["git", "commit", "-m", message], cwd=repo)
            require(code == 0, f"{message}: commit should work: {err or out}")
            phase0_commit_approval(repo)
            code, out, err = run(["git", "push", "origin", "HEAD:main"], cwd=repo)
            require(code == 0, f"{message}: push should work: {err or out}")
            return phase0_git(repo, "rev-parse", "HEAD")

        code, out, err = run(sync_cmd)
        require(code == 0, f"the first sync should work: {err or out}")
        old_hook = hook.read_text(encoding="utf-8")

        # The upgrade: a new hook file, as when a new release of the core is taken.
        write(repo / "codex" / "hooks" / "task_state.py", "# fixture task state, the new version\n")
        change = commit_all("take the new version")
        prepare_test_loaded_readback(sync_cmd)
        code, out, err = run(sync_cmd)
        require(code == 0 and hook.read_text(encoding="utf-8") == "# fixture task state, the new version\n",
                f"the upgrade should reach the Codex home: {err or out}")
        upgraded = snapshot_tree(codex_home)

        # Not a way back: the source of the version before, checked out.
        code, out, err = run(["git", "checkout", "--detach", first_commit], cwd=repo)
        require(code == 0, f"checkout of the version before should work: {err or out}")
        code, out, err = run(sync_cmd)
        require(code == 78 and "runtime_newer_than_source" in f"{out}\n{err}" and snapshot_tree(codex_home) == upgraded,
                f"a sync of the version before must be refused and write nothing: {code} {err or out}")
        code, out, err = run(["git", "checkout", "main"], cwd=repo)
        require(code == 0, f"checkout of main should work: {err or out}")

        # The way back: revert the change in a new commit at the remote tip, then sync.
        content_commit = phase0_git(repo, "rev-list", "-1", change, "--", "codex/hooks/task_state.py")
        code, out, err = run(["git", "-c", "user.email=phase0-test@localhost", "-c", "user.name=Phase0 Test",
                              "revert", "--no-commit", content_commit], cwd=repo)
        require(code == 0, f"revert should work: {err or out}")
        back = commit_all("go back to the version before")
        require(back != first_commit and back != change, "going back is a new commit")
        # No tool call in a Codex session since the upgrade: the observer has not written a new receipt, and the sync waits.
        proc = run_process(sync_cmd, prepare_loaded_readback=False)
        code, out, err = proc.returncode, proc.stdout, proc.stderr
        require(code == 78 and "loaded_readback_stale" in f"{out}\n{err}" and snapshot_tree(codex_home) == upgraded,
                f"a second sync without a session between the two must be refused and write nothing: {code} {err or out}")
        (codex_home / "harness" / "loaded-receipt.json").unlink()
        prepare_test_loaded_readback(sync_cmd)  # stands for one tool call in a Codex session (the observer runs after it)
        code, out, err = run(sync_cmd)
        require(code == 0 and "source transition: forward" in f"{out}\n{err}",
                f"the sync of the revert commit should be a forward transition: {err or out}")
        require(hook.read_text(encoding="utf-8") == old_hook, "the Codex home must hold the file of the version before")
        require(json.loads(manifest_path.read_text(encoding="utf-8"))["source_commit"] == back,
                "the manifest must name the revert commit")

    print("[PASS] sync goes back with a revert commit")


def test_sync_backup_dir_v0():
    require_tool_or_skip("rsync")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo, _ = seed_runtime_sync_repo(tmp_path / "repo")
        write(repo / "codex" / "hooks" / "keep.py", "# managed hook\n")
        code, out, err = run(["git", "add", "codex/hooks/keep.py"], cwd=repo)
        require(code == 0, f"backup fixture add should work: {err or out}")
        code, out, err = run(["git", "commit", "-m", "fixture hook"], cwd=repo)
        require(code == 0, f"backup fixture commit should work: {err or out}")
        origin = make_bare_origin_from(repo, tmp_path / "origin.git")
        code, out, err = run(["git", "remote", "add", "origin", str(origin)], cwd=repo)
        require(code == 0, f"backup fixture origin should be configured: {err or out}")

        test_home = tmp_path / "home"
        codex_home = test_home / ".codex"
        deleted_target = codex_home / "hooks" / "deleted-by-sync.txt"
        write(deleted_target, "restore me\n")
        env = os.environ.copy()
        env["HOME"] = str(test_home)
        env["PHASE0_SOURCE_ROLE"] = "caller_worktree"
        proc = run_process(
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
        require(proc.returncode == 0, f"backup fixture sync should work: {proc.stderr or proc.stdout}")
        require(deleted_target.read_text(encoding="utf-8") == "restore me\n",
                "exact allowlist sync should preserve the unmanaged target")
        backup_root = codex_home / "runtime-backups"
        require(list(backup_root.rglob("backup-manifest.json")),
                "exact allowlist transaction should write a backup manifest")
        require(list(backup_root.rglob("transaction-journal.jsonl")),
                "exact allowlist transaction should write a journal")

    print("[PASS] sync backup dir v0")


def test_sync_agents_only_copies_and_backs_up_agents():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        codex_home = tmp_path / ".codex"
        codex_home.mkdir(parents=True, exist_ok=True)
        original_agents = codex_home / "AGENTS.md"
        original_agents.write_text("# old agents\n", encoding="utf-8")
        write(codex_home / "hooks" / "sentinel.py", "unchanged\n")
        write(codex_home / "runtime" / "sentinel.json", "{}\n")
        write(codex_home / "zsh" / "sentinel.zsh", "# unchanged\n")
        write(codex_home / "config.toml", "model = 'unchanged'\n")
        protected_before = {
            name: snapshot_tree(codex_home / name)
            for name in ["hooks", "runtime", "zsh"]
        }
        config_before = (codex_home / "config.toml").read_bytes()
        proc = run_process(
            [
                str(SYNC),
                "--repo-root",
                str(ROOT),
                "--codex-home",
                str(codex_home),
                "--sync-agents-only",
            ],
            env=phase0_sync_env(tmp_path),
        )
        require(proc.returncode == 0, f"sync agents only failed: {proc.stderr or proc.stdout}")
        require((codex_home / "AGENTS.md").exists(), "AGENTS.md should be copied in sync-agents-only mode")
        require((codex_home / "remote-access.md").exists(), "remote-access.md should be copied in sync-agents-only mode")
        require((codex_home / "remote-hosts.md").exists(), "remote-hosts.md should be copied in sync-agents-only mode")
        for name, before in protected_before.items():
            require(snapshot_tree(codex_home / name) == before,
                    f"sync-agents-only must not write {name}/")
        require((codex_home / "config.toml").read_bytes() == config_before,
                "sync-agents-only must not write config.toml")
        require(
            (codex_home / "AGENTS.md").read_text(encoding="utf-8")
            == (ROOT / "codex" / "AGENTS.md").read_text(encoding="utf-8"),
            "sync-agents-only should copy repo codex/AGENTS.md",
        )
        require(
            (codex_home / "remote-access.md").read_text(encoding="utf-8")
            == (ROOT / "codex" / "remote-access.md").read_text(encoding="utf-8"),
            "sync-agents-only should copy repo codex/remote-access.md",
        )
        backups = list(codex_home.glob("AGENTS.md.backup.*"))
        require(backups, "sync-agents-only should back up existing AGENTS.md")

    print("[PASS] sync agents only")


def test_sync_agents_file_only_preserves_local_files():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        codex_home = tmp_path / ".codex"
        existing = {
            "AGENTS.md": "# old agents\n",
            "remote-access.md": "# local access\n",
            "remote-hosts.md": "# local hosts\n",
            "config.toml": 'model = "unchanged"\n',
            "hooks/sentinel.py": "# unchanged\n",
            "skills/sentinel/SKILL.md": "# unchanged\n",
        }
        for path, content in existing.items():
            write(codex_home / path, content)
        argv = [str(SYNC), "--repo-root", str(ROOT), "--codex-home", str(codex_home),
                "--sync-agents-file-only"]
        env = phase0_sync_env(tmp_path)
        conflict = run_process([*argv, "--sync-agents-only"], env=env, approve_source=False)
        require(conflict.returncode == 2, "file-only mode must reject other promotion modes")
        proc = run_process(argv, env=env)
        require(proc.returncode == 0, f"file-only sync failed: {proc.stderr or proc.stdout}")
        require((codex_home / "AGENTS.md").read_bytes() == (ROOT / "codex/AGENTS.md").read_bytes(),
                "file-only sync should publish the exact source AGENTS.md")
        backups = list(codex_home.glob("AGENTS.md.backup.*"))
        require(len(backups) == 1 and backups[0].read_text() == existing["AGENTS.md"],
                "file-only sync must back up the previous AGENTS.md")
        for path, content in existing.items():
            if path != "AGENTS.md":
                require((codex_home / path).read_text() == content,
                        f"file-only sync must not overwrite {path}")
        actual = {p.relative_to(codex_home).as_posix() for p in codex_home.rglob("*") if p.is_file()}
        require(actual == set(existing) | {backups[0].name, ".phase0-sync.lock"},
                f"file-only sync wrote unexpected files: {sorted(actual)}")
    print("[PASS] sync only the global AGENTS.md file")


def test_runtime_rollback_prevention_v0_negative_coverage():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo, _ = seed_runtime_sync_repo(tmp_path / "repo")
        phase0_commit_approval(repo)
        first_commit = phase0_git(repo, "rev-parse", "HEAD")
        origin = make_bare_origin_from(repo, tmp_path / "origin.git")
        code, out, err = run(["git", "remote", "add", "origin", str(origin)], cwd=repo)
        require(code == 0, f"negative fixture origin should be configured: {err or out}")
        codex_home = tmp_path / "home" / ".codex"
        sync_cmd = [
            str(SYNC),
            "--repo-root",
            str(repo),
            "--codex-home",
            str(codex_home),
            "--skip-superpowers-sync",
        ]
        code, out, err = run(sync_cmd)
        require(code == 0, f"negative fixture bootstrap should work: {err or out}")

        write(repo / "codex" / "AGENTS.md", "runtime contract v2\n")
        code, out, err = run(["git", "add", "codex/AGENTS.md"], cwd=repo)
        require(code == 0, f"negative forward fixture add should work: {err or out}")
        code, out, err = run(["git", "commit", "-m", "fixture v2"], cwd=repo)
        require(code == 0, f"negative forward fixture commit should work: {err or out}")
        phase0_commit_approval(repo)
        code, second_commit, err = run(["git", "rev-parse", "HEAD"], cwd=repo)
        require(code == 0, f"negative forward fixture rev-parse should work: {err or second_commit}")
        code, out, err = run(["git", "push", "origin", "main"], cwd=repo)
        require(code == 0, f"negative forward fixture push should work: {err or out}")
        code, out, err = run(sync_cmd)
        require(code == 0, f"negative fixture forward sync should work: {err or out}")

        manifest_path = codex_home / "harness" / "sync-manifest.json"
        forward_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        code, out, err = run(["git", "checkout", "--detach", first_commit], cwd=repo)
        require(code == 0, f"negative downgrade checkout should work: {err or out}")
        force_missing_before = snapshot_tree(codex_home)
        code, out, err = run([*sync_cmd, "--force-downgrade"])
        require(code != 0, "force downgrade without an operator checkpoint should be rejected")
        require(snapshot_tree(codex_home) == force_missing_before,
                "force downgrade without a checkpoint must not partially write")

        write(repo / "diverged.txt", "diverged\n")
        code, out, err = run(["git", "add", "diverged.txt"], cwd=repo)
        require(code == 0, f"diverged fixture add should work: {err or out}")
        code, out, err = run(["git", "commit", "-m", "diverged fixture"], cwd=repo)
        require(code == 0, f"diverged fixture commit should work: {err or out}")
        diverged_before = snapshot_tree(codex_home)
        code, out, err = run(sync_cmd)
        require(code != 0 and "diverged" in f"{out}\n{err}", "diverged source should be rejected explicitly")
        require(snapshot_tree(codex_home) == diverged_before, "diverged rejection must not partially write")

        unknown_manifest = dict(forward_manifest)
        unknown_manifest["source_commit"] = "f" * 40
        write(manifest_path, json.dumps(unknown_manifest, sort_keys=True) + "\n")
        unknown_before = snapshot_tree(codex_home)
        code, out, err = run(sync_cmd)
        require(code != 0 and "unknown" in f"{out}\n{err}", "unknown manifest commit should be rejected explicitly")
        require(snapshot_tree(codex_home) == unknown_before, "unknown rejection must not partially write")

        write(manifest_path, json.dumps(forward_manifest, sort_keys=True) + "\n")
        code, out, err = run(["git", "checkout", "--detach", first_commit], cwd=repo)
        require(code == 0, f"approved downgrade checkout should work: {err or out}")
        checkpoint = tmp_path / "operator-checkpoint.json"
        write(
            checkpoint,
            json.dumps(
                {
                    "command": f"sync_codex_home.sh --force-downgrade {first_commit}",
                    "exit_code": 0,
                    "key_output": "operator approved immutable downgrade",
                    "timestamp": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
                },
                sort_keys=True,
            )
            + "\n",
        )
        approved_before = snapshot_tree(codex_home)
        code, out, err = run(
            [*sync_cmd, "--force-downgrade", "--operator-checkpoint", str(checkpoint)]
        )
        require(code == 78 and "runtime_newer_than_source" in f"{out}\n{err}",
                "operator checkpoint must not bypass runtime-newer fail-closed policy")
        require(snapshot_tree(codex_home) == approved_before,
                "blocked force downgrade must not update targets or manifest")

        write(manifest_path, "{broken manifest\n")
        corrupt_before = snapshot_tree(codex_home)
        code, out, err = run(sync_cmd)
        require(code != 0 and "manifest_corrupt" in f"{out}\n{err}", "corrupt manifest should fail closed")
        require(snapshot_tree(codex_home) == corrupt_before, "corrupt manifest rejection must not partially write")

    print("[PASS] runtime rollback prevention v0 negative coverage")


def test_sync_local_main_fast_forwards_when_clean_and_behind_only():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        seed = make_real_git_repo(tmp_path / "seed")
        write(seed / "README.md", "seed\n")
        code, out, err = run(["git", "add", "."], cwd=seed)
        require(code == 0, f"git add should work: {err or out}")
        code, out, err = run(["git", "commit", "-m", "seed main"], cwd=seed)
        require(code == 0, f"git commit should work: {err or out}")
        origin = make_bare_origin_from(seed, tmp_path / "origin.git")

        local_repo = tmp_path / "local"
        code, out, err = run(["git", "clone", str(origin), str(local_repo)])
        require(code == 0, f"git clone local should work: {err or out}")
        updater = tmp_path / "updater"
        code, out, err = run(["git", "clone", str(origin), str(updater)])
        require(code == 0, f"git clone updater should work: {err or out}")
        run(["git", "config", "user.email", "test@example.com"], cwd=updater)
        run(["git", "config", "user.name", "Test User"], cwd=updater)
        write(updater / "remote.txt", "remote\n")
        code, out, err = run(["git", "add", "."], cwd=updater)
        require(code == 0, f"git add should work: {err or out}")
        code, out, err = run(["git", "commit", "-m", "advance main"], cwd=updater)
        require(code == 0, f"git commit should work: {err or out}")
        code, out, err = run(["git", "push", "origin", "main"], cwd=updater)
        require(code == 0, f"git push main should work: {err or out}")

        code, out, err = run(
            [
                sys.executable,
                str(SYNC_LOCAL_MAIN_IF_SAFE),
                "--repo-root",
                str(local_repo),
                "--apply",
                "--json",
            ]
        )
        require(code == 0, f"local main sync should succeed: {err or out}")
        payload = json.loads(out)
        require(payload["status"] == "updated", "behind-only local main should be updated")
        require(payload["counts"] == {"local_only": 0, "remote_only": 1}, "payload should report behind-only counts")
        code, local_head, err = run(["git", "rev-parse", "main"], cwd=local_repo)
        require(code == 0, f"local rev-parse should work: {err or local_head}")
        code, origin_head, err = run(["git", "rev-parse", "refs/heads/main"], cwd=origin)
        require(code == 0, f"origin rev-parse should work: {err or origin_head}")
        require(local_head == origin_head, "local main should fast-forward to origin main")

    print("[PASS] sync local main fast-forwards clean behind-only repo")


def test_sync_local_main_skips_dirty_worktree():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        seed = make_real_git_repo(tmp_path / "seed")
        write(seed / "README.md", "seed\n")
        code, out, err = run(["git", "add", "."], cwd=seed)
        require(code == 0, f"git add should work: {err or out}")
        code, out, err = run(["git", "commit", "-m", "seed main"], cwd=seed)
        require(code == 0, f"git commit should work: {err or out}")
        origin = make_bare_origin_from(seed, tmp_path / "origin.git")

        local_repo = tmp_path / "local"
        code, out, err = run(["git", "clone", str(origin), str(local_repo)])
        require(code == 0, f"git clone local should work: {err or out}")
        code, before_head, err = run(["git", "rev-parse", "main"], cwd=local_repo)
        require(code == 0, f"local rev-parse should work: {err or before_head}")
        write(local_repo / "dirty.txt", "dirty\n")

        code, out, err = run(
            [
                sys.executable,
                str(SYNC_LOCAL_MAIN_IF_SAFE),
                "--repo-root",
                str(local_repo),
                "--apply",
                "--json",
            ]
        )
        require(code == 0, f"dirty local main sync should skip without failing: {err or out}")
        payload = json.loads(out)
        require(payload["status"] == "skipped", "dirty worktree should skip sync")
        require(payload["reason"] == "dirty_worktree", "skip reason should explain dirty worktree")
        code, after_head, err = run(["git", "rev-parse", "main"], cwd=local_repo)
        require(code == 0, f"local rev-parse should work: {err or after_head}")
        require(after_head == before_head, "dirty local main should not move")

    print("[PASS] sync local main skips dirty worktree")


def test_harness_seven_target_promotion_wal_and_deployed_manifest():
    repo = phase0_root_snapshot()
    targets = json.loads((repo / "codex" / "runtime" / "harness-guard-targets.json").read_text(encoding="utf-8"))["targets"]

    def seed_home(path):
        for source in (repo / "codex" / "hooks").glob("*.py"):
            destination = path / "hooks" / source.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        for item in targets:
            target = path / item["target"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(f"old:{item['target']}\n", encoding="utf-8")
            target.chmod(item["mode"])
        tool_policy = path / "runtime" / "tool-policy.json"
        tool_policy.write_text('{"sentinel":"unchanged"}\n', encoding="utf-8")
        return snapshot_tree(path), hashlib.sha256(tool_policy.read_bytes()).hexdigest()

    def promote(home, **updates):
        env = phase0_sync_env(home.parent, **updates)
        return run_process(
            [str(SYNC), "--repo-root", str(repo), "--codex-home", str(home), "--promote-harness-guard"],
            env=env,
            approve_source=False,
            prepare_loaded_readback=False,
        )

    def require_after(home):
        for item in targets:
            require(
                (home / item["target"]).read_bytes() == (repo / item["source"]).read_bytes(),
                f"promoted target must match source: {item['target']}",
            )
        deployed = json.loads((home / "harness" / "deployed-manifest.json").read_text(encoding="utf-8"))
        deployed_paths = {item["path"] for item in deployed["files"]}
        require("hooks/dhf_preprompt.py" in deployed_paths, "deployed manifest must include non-seven canonical hooks")
        require({item["target"] for item in targets}.issubset(deployed_paths), "deployed manifest must include seven targets")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        success_home = tmp_path / "success" / ".codex"
        _, tool_policy_before = seed_home(success_home)
        proc = promote(success_home)
        require(proc.returncode == 0, f"seven-target promotion must succeed: {proc.stderr or proc.stdout}")
        require_after(success_home)
        require(
            hashlib.sha256((success_home / "runtime" / "tool-policy.json").read_bytes()).hexdigest() == tool_policy_before,
            "promotion must preserve tool-policy bytes",
        )
        code, out, err = run(
            [str(VERIFY), "--repo-root", str(repo), "--codex-home", str(success_home), "--harness-only"],
            approve_source=False,
        )
        require(code == 0 and "PASS:harness_guard_targets" in out, f"verify must consume the target manifest: {err or out}")
        journal_files = list((success_home / "harness" / "harness-guard-transactions").rglob("*.json"))
        require(any("PREPARED" in path.name for path in journal_files), "WAL must contain PREPARED")
        require(any("COMMITTED" in path.name for path in journal_files), "WAL must contain COMMITTED")

        isolated_env = os.environ.copy()
        isolated_env.update(
            CODEX_HOME=str(success_home),
            CODEX_HARNESS_EVIDENCE_DIR=str(success_home / "harness" / "evidence"),
        )
        runtime_guard = success_home / "hooks" / "harness_guard.py"

        def runtime_decision(payload):
            code, out, err = run_with_input(
                [sys.executable, str(runtime_guard)], json.dumps(payload), env=isolated_env
            )
            require(code == 0, f"isolated Guard probe failed: {err or out}")
            return json.loads(out)

        host_probe = [
            runtime_decision(
                {
                    "tool_name": "write",
                    "tool_input": {"path": str(success_home / "HOOKS.JSON"), "content": "fixture"},
                }
            ),
            runtime_decision(
                {
                    "tool_name": "write",
                    "tool_input": {"path": str(success_home / "skills" / "demo" / "SKILL.md"), "content": "fixture"},
                }
            ),
        ]
        require(
            host_probe[0].get("decision") == "block" and host_probe[1] == {},
            f"isolated structured hook-process probe must be [block, no_match]: {host_probe}",
        )

        runtime_observer = success_home / "hooks" / "harness_observer.py"
        observer_payload = json.dumps(
            {
                "session_id": "isolated-loaded-receipt",
                "hook_event_name": "PostToolUse",
                "tool_name": "write",
                "tool_input": {"path": str(success_home / "config.toml")},
            }
        )
        code, out, err = run_with_input(
            [sys.executable, str(runtime_observer)], observer_payload, env=isolated_env
        )
        require(code == 0 and json.loads(out) == {}, f"isolated observer probe failed: {err or out}")
        loaded_receipt = success_home / "harness" / "loaded-receipt.json"
        receipt = json.loads(loaded_receipt.read_text(encoding="utf-8"))
        require(receipt["hook_path"] == str(runtime_observer.resolve()), "isolated loaded hook path mismatch")
        require(
            receipt["self_digest"] == hashlib.sha256(runtime_observer.read_bytes()).hexdigest(),
            "isolated loaded observer digest mismatch",
        )
        require(loaded_receipt.stat().st_mode & 0o777 == 0o600, "isolated loaded receipt mode must be 0600")

        for count in (1, 4, 7):
            home = tmp_path / f"fail-{count}" / ".codex"
            before, tool_policy_before = seed_home(home)
            proc = promote(home, HARNESS_TARGET_FAIL_AFTER=str(count))
            require(proc.returncode != 0, f"failure injection N={count} must fail")
            after = snapshot_tree(home)
            for item in targets:
                require(after[item["target"]] == before[item["target"]], f"N={count} must roll back {item['target']}")
            require(after["runtime/tool-policy.json"] == before["runtime/tool-policy.json"], "failure must preserve tool-policy")

        boundaries = ["after_backup_manifest", "after_prepared", "after_manifest", "after_committed"]
        for count in range(1, 8):
            boundaries.extend([f"after_intent_{count}", f"after_replace_{count}", f"after_applied_{count}"])
        for boundary in boundaries:
            home = tmp_path / boundary / ".codex"
            _, tool_policy_before = seed_home(home)
            crashed = promote(home, HARNESS_TARGET_CRASH_AT=boundary)
            require(crashed.returncode == 91, f"crash boundary {boundary} must exit 91")
            recovered = promote(home)
            require(recovered.returncode == 0, f"crash boundary {boundary} must recover: {recovered.stderr or recovered.stdout}")
            require_after(home)
            require(
                hashlib.sha256((home / "runtime" / "tool-policy.json").read_bytes()).hexdigest() == tool_policy_before,
                f"crash boundary {boundary} must preserve tool-policy",
            )

    print("[PASS] isolated promotion, verifier, loaded receipt, hook-process probe [block, no_match], rollback, and manifest")


def test_harness_refresh_identity_source_digest_is_shared_with_sync():
    spec = importlib.util.spec_from_file_location("harness_refresh_identity_test", HARNESS_REFRESH_IDENTITY)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    require(module.source_digest(ROOT) == phase0_source_digest(ROOT),
            "refresh and sync source digests should be identical")
    sync_text = SYNC.read_text(encoding="utf-8")
    require("harness_refresh_identity.py" in sync_text and "source_digest(repo_root)" in sync_text,
            "sync preflight should call the shared source digest helper")

    print("[PASS] harness refresh identity source digest is shared with sync")


def test_sync_unapproved_digest_points_to_identity_status():
    with tempfile.TemporaryDirectory() as tmp:
        repo, _ = seed_runtime_sync_repo(Path(tmp) / "repo")
        proc = run_process(
            [str(SYNC), "--repo-root", str(repo), "--codex-home", str(Path(tmp) / ".codex"),
             "--sync-agents-only"],
            approve_source=False,
        )
        require(proc.returncode == 78, f"unapproved source should block: {proc.stderr or proc.stdout}")
        payload = json.loads(proc.stderr.strip().splitlines()[-1])
        require(payload.get("hint") == "run: python3 scripts/harness_refresh_identity.py status",
                "unapproved source should point to identity status")

    print("[PASS] sync unapproved digest points to identity status")


def test_harness_transition_record_and_query():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        store = tmp_path / "harness" / "transitions.jsonl"
        query_base = [sys.executable, str(HARNESS_TRANSITION), "query", "--store", str(store), "--key"]
        record_base = [sys.executable, str(HARNESS_TRANSITION), "record", "--store", str(store), "--key"]

        code, out, err = run(query_base + ["missing-key"])
        require(code == 0, f"missing transition query should not error: {err or out}")
        missing = json.loads(out)
        require(missing == {"status": "not_found", "key": "missing-key", "malformed_count": 0},
                "missing transition file should return explicit not_found")

        store.parent.mkdir(parents=True)
        write(store, "not-json\n")
        code, out, err = run(record_base + ["K", "--task-id", "T1"])
        require(code == 0, f"transition record should succeed: {err or out}")
        recorded = json.loads(out)
        require(recorded["status"] == "recorded" and recorded["record"]["task_id"] == "T1",
                "record should report the winning task")
        require(recorded["malformed_count"] == 1, "record reread should count malformed lines")

        code, out, err = run(query_base + ["K"])
        require(code == 0, f"transition query should succeed: {err or out}")
        queried = json.loads(out)
        require(queried["status"] == "found" and queried["record"] == recorded["record"],
                "record then query should round-trip the first record")
        require(queried["malformed_count"] == 1, "query should skip and count malformed lines")

        before_same = store.read_bytes()
        code, out, err = run(record_base + ["K", "--task-id", "T1"])
        require(code == 0 and json.loads(out)["status"] == "existing", "same task record should be idempotent")
        require(store.read_bytes() == before_same, "same task id should not append a duplicate")

        code, out, err = run(record_base + ["K", "--task-id", "T2"])
        require(code != 0, "different task id for an existing key must fail")
        conflict = json.loads(out)
        require(conflict["status"] == "conflict" and conflict["record"] == recorded["record"],
                "conflict should print the prior winning record")

        race_store = tmp_path / "race" / "transitions.jsonl"
        race_commands = [
            [
                sys.executable,
                str(HARNESS_TRANSITION),
                "record",
                "--store",
                str(race_store),
                "--key",
                "race-key",
                "--task-id",
                task_id,
            ]
            for task_id in ("race-A", "race-B")
        ]
        racers = [subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for command in race_commands]
        race_results = [(proc.wait(), proc.stdout.read().strip(), proc.stderr.read().strip()) for proc in racers]
        require(sorted(code for code, _, _ in race_results) == [0, 1],
                f"concurrent different task ids should have one winner: {race_results}")
        race_payloads = [json.loads(out) for _, out, _ in race_results]
        winner_records = [payload["record"] for payload in race_payloads]
        require(winner_records[0] == winner_records[1], "both racers should observe the same first record")
        code, out, err = run(
            [sys.executable, str(HARNESS_TRANSITION), "query", "--store", str(race_store), "--key", "race-key"]
        )
        require(code == 0 and json.loads(out)["record"] == winner_records[0],
                "race query should retain the first append winner")

        source = HARNESS_TRANSITION.read_text(encoding="utf-8")
        require("os.O_APPEND" in source and "os.write" in source,
                "transition record must use one O_APPEND write")

    print("[PASS] harness transition record and query")


def test_sync_claude_injects_integration_block():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        claude_home = tmp_path / ".claude"
        claude_home.mkdir(parents=True, exist_ok=True)
        # 模拟用户已有自定义内容，验证不会被覆盖丢失。
        (claude_home / "CLAUDE.md").write_text("# Existing Profile\n\ncustom=true\n", encoding="utf-8")

        code, out, err = run(
            [
                str(SYNC_CLAUDE),
                "--repo-root",
                str(ROOT),
                "--claude-home",
                str(claude_home),
            ]
        )
        require(code == 0, f"sync_claude failed: {err or out}")

        main_file = claude_home / "CLAUDE.md"
        content = main_file.read_text(encoding="utf-8")
        require("custom=true" in content, "existing CLAUDE.md content should be preserved")
        require("ccwf:integration:start" in content, "integration block start marker missing")
        require((claude_home / "workflow" / "docs" / "verification-checklist.md").exists(), "verification checklist should be synced")
        for retired in ("rules", "agents", "commands", "skills"):
            require(not (claude_home / "workflow" / retired).exists(), f"retired workflow {retired} must not be synced")
        # 托管段写到的每个 ~/.claude/workflow 路径都必须真的同步过去；反过来，同步过去的文件也必须有入口。
        block = (ROOT / "claude" / "CLAUDE_INTEGRATION_BLOCK.md").read_text(encoding="utf-8")
        referenced = set(re.findall(r"~/\.claude/workflow/([\w./-]+)", block))
        synced = {p.relative_to(claude_home / "workflow").as_posix() for p in (claude_home / "workflow").rglob("*") if p.is_file()}
        require(
            referenced == synced,
            "claude/workflow files and claude/CLAUDE_INTEGRATION_BLOCK.md must list the same paths; "
            f"missing files: {sorted(referenced - synced)}; files without an entry in the block: {sorted(synced - referenced)}",
        )
        require((claude_home / "workflow" / "scripts" / "scan_skill_security.sh").exists(), "security scan script should be synced")

    print("[PASS] sync claude workflow + integration block")


def test_sync_claude_installs_shared_skills():
    manifest = ROOT / "claude" / "shared-skills.txt"
    shared = [s for s in (line.split("#", 1)[0].strip() for line in manifest.read_text(encoding="utf-8").splitlines()) if s]
    require({"to-spec", "to-tickets"} <= set(shared), f"shared skills manifest should list to-spec and to-tickets: {shared}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        claude_home = tmp_path / ".claude"
        skills_home = claude_home / "skills"
        skills_home.mkdir(parents=True)
        # 模拟外部安装器留下的软链接：同步应替换链接本身，不写穿到链接目标。
        external = tmp_path / "external" / "to-spec"
        external.mkdir(parents=True)
        (external / "SKILL.md").write_text("external copy\n", encoding="utf-8")
        (skills_home / "to-spec").symlink_to(external, target_is_directory=True)
        (skills_home / "to-tickets").mkdir()
        (skills_home / "to-tickets" / "stale.md").write_text("stale\n", encoding="utf-8")
        (skills_home / "unrelated").mkdir()
        (skills_home / "unrelated" / "SKILL.md").write_text("keep\n", encoding="utf-8")

        code, out, err = run([str(SYNC_CLAUDE), "--repo-root", str(ROOT), "--claude-home", str(claude_home)])
        require(code == 0, f"sync_claude failed: {err or out}")

        for skill in shared:
            target = skills_home / skill
            require(target.is_dir() and not target.is_symlink(), f"{skill} should be a managed directory")
            require(
                _tree_bytes(target) == _tree_bytes(ROOT / "codex" / "skills" / skill),
                f"{skill} should match codex/skills/{skill} exactly",
            )
        require((external / "SKILL.md").read_text(encoding="utf-8") == "external copy\n", "symlink target should be untouched")
        require(not (skills_home / "to-tickets" / "stale.md").exists(), "stale files inside a shared skill should be removed")
        require((skills_home / "unrelated" / "SKILL.md").exists(), "skills outside the manifest should be preserved")

        # 清单中的缺失或非法 skill 应在写入 Claude home 之前失败。
        fake_root = tmp_path / "repo"
        (fake_root / "claude" / "workflow").mkdir(parents=True)
        (fake_root / "claude" / "CLAUDE_INTEGRATION_BLOCK.md").write_text("block\n", encoding="utf-8")
        (fake_root / "codex" / "skills").mkdir(parents=True)
        shutil.copy2(ROOT / "claude" / "settings.managed.json", fake_root / "claude" / "settings.managed.json")
        for entry, message in [("missing-skill", "Missing shared skill source"), ("../escape", "Invalid shared skill name")]:
            (fake_root / "claude" / "shared-skills.txt").write_text(f"{entry}\n", encoding="utf-8")
            fresh_home = tmp_path / f"home-{len(message)}"
            code, out, err = run([str(SYNC_CLAUDE), "--repo-root", str(fake_root), "--claude-home", str(fresh_home)])
            require(code != 0 and message in err, f"sync_claude should reject {entry!r}: code={code} {err or out}")
            require(not fresh_home.exists(), f"sync_claude should not write Claude home when {entry!r} is rejected")

    print("[PASS] sync claude shared skills")


def test_sync_claude_merges_managed_settings():
    managed = json.loads((ROOT / "claude" / "settings.managed.json").read_text(encoding="utf-8"))["permissions"]
    require("mcp__claude_ai_Linear" in managed.get("allow", []), "managed settings should allow the local Linear connector")
    require("Read(~/.claude/skills/**)" in managed.get("allow", []),
            "managed settings should allow reading skill reference files, which skills read outside the project")
    require(not any(rule.startswith(("Write(", "Edit(")) and "skills" in rule for rule in managed.get("allow", [])),
            "the skills directory may be read without a prompt, not written")
    read_rules = [rule for rule in managed.get("allow", []) if rule.startswith("Read(")]
    require(all(rule.endswith("/**)") and "skills/" in rule for rule in read_rules),
            f"each managed Read rule must cover one skills directory, nothing wider: {read_rules}")
    require("mcp__claude_ai_Linear__delete_*" in managed.get("ask", []), "Linear deletes should still ask")

    def sync(claude_home: Path):
        return run([str(SYNC_CLAUDE), "--repo-root", str(ROOT), "--claude-home", str(claude_home)])

    def backups(claude_home: Path):
        return sorted(p.name for p in claude_home.glob("settings.json.backup.*"))

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # 已有设置：保留其他键与用户条目，只追加缺失的托管条目，且不重复。
        claude_home = tmp_path / "existing" / ".claude"
        claude_home.mkdir(parents=True)
        existing = {
            "model": "opus",
            "hooks": {"Stop": []},
            "permissions": {"allow": ["Bash(ls:*)", "mcp__Linear"], "deny": ["Read(./.env)"]},
        }
        settings_path = claude_home / "settings.json"
        settings_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")
        code, out, err = sync(claude_home)
        require(code == 0, f"sync_claude failed: {err or out}")
        merged = json.loads(settings_path.read_text(encoding="utf-8"))
        require(merged["model"] == "opus" and merged["hooks"] == {"Stop": []}, "non-permission settings should be preserved")
        require(merged["permissions"]["deny"] == ["Read(./.env)"], "user deny rules should be preserved")
        require(merged["permissions"]["allow"][:2] == ["Bash(ls:*)", "mcp__Linear"], "user allow rules should stay first")
        for key, entries in managed.items():
            current = merged["permissions"][key]
            require(all(entry in current for entry in entries), f"managed {key} entries should be present")
            require(len(current) == len(set(current)), f"{key} should not contain duplicates")
        first_backups = backups(claude_home)
        require(len(first_backups) == 1, f"a changed settings file should be backed up once: {first_backups}")
        require(json.loads((claude_home / first_backups[0]).read_text(encoding="utf-8")) == existing, "backup should hold the original")

        before = settings_path.read_bytes()
        code, out, err = sync(claude_home)
        require(code == 0, f"second sync_claude failed: {err or out}")
        require(settings_path.read_bytes() == before, "a second sync should not change settings")
        require(backups(claude_home) == first_backups, "an unchanged sync should not create another backup")

        # 无设置文件：创建只含托管 permissions 的设置。
        fresh_home = tmp_path / "fresh" / ".claude"
        code, out, err = sync(fresh_home)
        require(code == 0, f"sync_claude into a fresh home failed: {err or out}")
        created = json.loads((fresh_home / "settings.json").read_text(encoding="utf-8"))
        require(created == {"permissions": managed}, f"fresh settings should contain only managed permissions: {created}")
        require(not backups(fresh_home), "a new settings file needs no backup")

        # 无效 JSON：在写入 Claude home 任何内容之前失败，且原文件不变。
        broken_home = tmp_path / "broken" / ".claude"
        broken_home.mkdir(parents=True)
        (broken_home / "settings.json").write_text("{not json", encoding="utf-8")
        code, out, err = sync(broken_home)
        require(code != 0 and "not valid JSON" in err, f"invalid settings should be rejected: code={code} {err or out}")
        require((broken_home / "settings.json").read_text(encoding="utf-8") == "{not json", "invalid settings should be untouched")
        require(not (broken_home / "CLAUDE.md").exists(), "rejected sync should not write CLAUDE.md")

    print("[PASS] sync claude managed settings")


def test_verify_after_full_sync():
    if run(["bash", "-lc", "command -v codex"])[0] != 0:
        raise SkipTest("codex CLI not installed")
    try:
        socket.getaddrinfo("github.com", 443)
    except socket.gaierror as exc:
        raise SkipTest(f"GitHub DNS unavailable for full-sync host gate: {exc}") from exc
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
            ]
        )
        require(code == 0, f"full sync failed: {err or out}")

        code, out, err = run(
            [
                str(SYNC_CLAUDE),
                "--repo-root",
                str(ROOT),
                "--claude-home",
                str(claude_home),
            ]
        )
        require(code == 0, f"claude sync failed: {err or out}")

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
                "chrome_devtools_mcp_bin_exists",
                "--skip-check",
                "codex_version",
                "--skip-check",
                "codex_host_probe_receipt",
            ]
        )
        require(code == 0, f"verify failed:\n{out}\n{err}")
        require("Verification passed." in out, "verify success message missing")

        retired_link = codex_home / "hooks" / ("model" + "_router.py")
        retired_link.symlink_to(codex_home / "hooks" / "missing-retired-target.py")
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
                "chrome_devtools_mcp_bin_exists",
                "--skip-check",
                "codex_version",
                "--skip-check",
                "codex_host_probe_receipt",
            ]
        )
        require(code != 0 and "FAIL:codex_retired_router_runtime_absent" in out,
                "verifier must reject a dangling symlink at the retired runtime hook path")

    print("[PASS] full sync + verify")


def test_runtime_immutable_flags():
    """SHI-634: deployed hooks and policy files are locked between syncs; config.toml and __pycache__ never are."""
    helper_path = ROOT / "scripts" / "runtime_immutable.py"
    saved_setting = os.environ.pop("DHF_RUNTIME_IMMUTABLE", None)
    try:
        _check_runtime_immutable_flags(helper_path)
    finally:
        if saved_setting is not None:
            os.environ["DHF_RUNTIME_IMMUTABLE"] = saved_setting
    print("[PASS] runtime immutable flags: targets, lock and unlock, sync wiring")


def _check_runtime_immutable_flags(helper_path):
    spec = importlib.util.spec_from_file_location("runtime_immutable_under_test", helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / ".codex"
        for relative in ("hooks/harness_guard.py", "hooks/task_state.py", "hooks/__pycache__/task_state.cpython-39.pyc",
                         "runtime/tool-policy.json", "runtime/action-registry.json", "runtime/evidence.schema.json", "config.toml"):
            write(home / relative, "x")
        os.symlink(home / "config.toml", home / "hooks" / "link.toml")
        real_home = Path(os.path.realpath(home))
        names = sorted(str(path.relative_to(real_home)) for path in helper.targets(home))
        require(names == ["hooks/harness_guard.py", "hooks/task_state.py", "runtime/action-registry.json", "runtime/tool-policy.json"],
                f"only hook files and policy files are locked, never config.toml (also through a link), __pycache__, or other runtime files: {names}")
        shared = Path(tmp) / "shared-hooks"
        os.rename(home / "hooks", shared)
        os.symlink(shared, home / "hooks")
        names = sorted(str(path) for path in helper.targets(home))
        require(str(Path(os.path.realpath(shared)) / "harness_guard.py") in names and len(names) == 4,
                f"a symlinked hooks directory is locked at its destination: {names}")

        flags = {}

        class Shim:
            def __getattr__(self, name):
                return getattr(os, name)

            @staticmethod
            def lstat(path):
                return types.SimpleNamespace(st_flags=flags.get(str(path), 0))

            @staticmethod
            def chflags(path, value, follow_symlinks=True):
                require(follow_symlinks is False, "flags must never follow a symlink")
                flags[str(path)] = value

        real_os = helper.os
        helper.os = Shim()
        try:
            out = io.StringIO()
            with redirect_stdout(out):
                require(helper.main(["lock", "--codex-home", str(home), "--json"]) == 0, "lock must succeed")
            result = json.loads(out.getvalue())
            require(result["status"] == "ok" and result["locked"] == 4 and result["changed"] == 4, f"lock sets the flag on every target: {result}")
            require(all(value & stat.UF_IMMUTABLE for value in flags.values()) and str(home / "config.toml") not in flags,
                    f"lock must not touch config.toml: {flags}")
            out = io.StringIO()
            with redirect_stdout(out):
                helper.main(["lock", "--codex-home", str(home), "--json"])
            require(json.loads(out.getvalue())["changed"] == 0, "locking twice changes nothing")
            os.environ["DHF_RUNTIME_IMMUTABLE"] = "0"
            try:
                out = io.StringIO()
                with redirect_stdout(out):
                    helper.main(["unlock", "--codex-home", str(home), "--json"])
                require(json.loads(out.getvalue())["locked"] == 0, "unlock clears the flag even when locking is turned off")
                out = io.StringIO()
                with redirect_stdout(out):
                    helper.main(["lock", "--codex-home", str(home), "--json"])
                require(json.loads(out.getvalue())["status"] == "disabled", "DHF_RUNTIME_IMMUTABLE=0 turns lock into a no-op")
            finally:
                os.environ.pop("DHF_RUNTIME_IMMUTABLE", None)  # the caller restores the suite's setting
        finally:
            helper.os = real_os
        if not hasattr(os, "chflags"):
            code, out, err = run([sys.executable, str(helper_path), "lock", "--codex-home", str(home)])
            require(code == 0 and "unsupported" in out, f"without os.chflags the helper reports unsupported and changes nothing: {out} {err}")

    sync_text = SYNC.read_text(encoding="utf-8")
    require(sync_text.index("\nunlock_runtime_files\n") < sync_text.index('rsync_runtime_dir "${REPO_ROOT}/codex/hooks"'),
            "the sync must clear the flags before it writes hooks")
    unlock_fn = sync_text[sync_text.index("unlock_runtime_files() {"):]
    require(unlock_fn.index("trap 'python3") < unlock_fn.index('"${RUNTIME_IMMUTABLE}" unlock'),
            "the relock trap must be registered before the unlock starts")
    require("trap 'python3 \"${RUNTIME_IMMUTABLE}\" lock" in sync_text,
            "the sync must set the flags again on exit")
    promote = sync_text[sync_text.index('if [[ "${PROMOTE_HARNESS_GUARD}" == "true" ]]; then'):]
    require(promote.index("acquire_sync_lock") < promote.index("unlock_runtime_files") < promote.index("sync_harness_targets"),
            "Guard promotion must take the sync lock, then clear the flags, then write")
    main_path = sync_text[sync_text.index('if [[ "${TRANSITION_VERDICT}" == "equal" ]]; then'):]
    require(main_path.index("\nacquire_sync_lock\n") < main_path.index("\nunlock_runtime_files\n"),
            "a full sync must take the lock before it touches the flags")
    dry_run = (ROOT / "scripts" / "sync_dry_run.py").read_text(encoding="utf-8")
    require("clear_immutable(sandbox)" in dry_run and 'DHF_RUNTIME_IMMUTABLE="0"' in dry_run,
            "the dry-run sandbox must drop copied flags and never lock its copies")
