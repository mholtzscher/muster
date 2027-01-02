# Muster Engineering Rules

These rules govern complexity, scope, and design decisions in `muster`. Keep changes aligned with them.

## Threat Model & Git Execution

1. **Personal-tool threat model.** `muster` runs as the local user in their own workspace, not as a privileged daemon. Do not add active-attacker TOCTOU defenses (FD-pinning loops, `FileId` identity re-verification, recursive `.git/refs` or `.git/logs` symlink walks, or interactive `git update-ref --stdin` ref transactions).
2. **Check once, update once — let Git be Git.** Inspect each repository once, check preconditions once (clean tracked tree, expected branch/upstream, no in-progress Git operation, no linked-worktree branch conflict), and apply updates with Git's own commands (`git merge --ff-only` for sync; `git reset --hard` for `--force-update`). Do not re-implement Git's checkout/index collision engine or run multi-pass re-verification.
3. **Subprocess budget.** Keep per-repository `git` invocations lean: target **≤4** `git` calls for an up-to-date repository and **≤6** for a fast-forward or reset. Prefer combined queries (`git status --porcelain=v2 --branch`) over separate probes.

## Domain Model & Hygiene

4. **Model decisions, not every failure mode.** Keep enum variants for states the program actually branches on (`Cloned`, `FastForwarded`, `Reset`, `Skipped`, `Blocked`, `Failed`). Do not create giant diagnostic enums for individual `.git` sentinel files or single-caller pipeline wrapper types.
5. **No dead diagnostic fields; one sanitizer.** Do not construct diagnostic detail strings that are never displayed. Keep terminal escaping and secret redaction unified in a single display sanitizer shared by `report.blood` and `hook.blood`.
6. **Resolve config once per target; no single-function dependencies.** Look up the target's `[org.<login>]` or `[user.<login>]` TOML table once per target instead of rescanning the section per key. Avoid pulling in external package dependencies (especially with extra capabilities) for trivial helpers.

## Configuration & Features

7. **Environment variables are global-only.** Support `MUSTER_DIR`, `MUSTER_WORKERS`, `MUSTER_VERBOSE`, `MUSTER_COLOR`, and `MUSTER_CONFIG` (`CLI > env > global config.toml > default`). Per-filter and hook settings resolve via `CLI > per-target config.toml > global config.toml > default` (with `--no-hooks` highest for hooks) and do not accept `MUSTER_*` environment variables.
8. **Single-pass `--force-update`.** Apply forced resets directly in the single worker pass without a two-phase upfront reset preview list.
9. **Simple terminal UI.** Keep a clean single-line spinner (capped active repo list + elapsed age starting at 3s, cleared with `\x1b[2K`) and single-line aligned status rows. Do not add terminal width queries (`winsize` / `Libc` / `Tty`), resize reflow handling, middle-ellipsis truncation, hyphen-aware wrapping, or a background spinner thread for discovery.
10. **Kept features.** Maintain repository filtering (`include_archived`, `include_forks`, `visibility`, `include`/`exclude` globs), cross-user private repo discovery (GraphQL), post-clone/post-update hooks, and the linked-worktree branch conflict pre-check.

## Verification

Run `mise run muster:verify` (unit tests, type checks, lint, build, and offline integration tests) before finishing changes.
