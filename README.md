# Muster

Clone a GitHub user's or organization's repositories and keep them up to date.

![Muster clones three sample repositories, then fast-forwards one on the next run.](demo/muster.gif)

## Build and run

From the project root, use [mise](https://mise.jdx.dev/) and Clang 16+ to build Muster.
You'll also need Git and the [GitHub CLI](https://cli.github.com/).

```sh
mise run build
gh auth login --hostname github.com  # Skip if already signed in.

./muster org anomalyco --dir ~/code
./muster user octocat --dir ~/code
```

Muster clones repositories into `~/code/<owner>/<repo>` in these examples.
It skips archived repositories by default.

Run the same command again to clone new repositories and fast-forward clean
default branches. Muster leaves feature branches and local commits alone.
Use `--clone-only` to skip existing clones.

**Warning:** `--force-update` can discard local commits without prompting.

Run `./muster org --help` or `./muster user --help` for all options.

## Configuration

For `dir`, `workers`, `verbose`, and `include_archived`, `org` and `user`
use the first value they find in this order:

1. A flag you pass on the command line.
2. The corresponding environment variable: `MUSTER_DIR`, `MUSTER_WORKERS`,
   `MUSTER_VERBOSE`, or `MUSTER_INCLUDE_ARCHIVED`.
3. The corresponding key in the optional `~/.config/muster/config.toml` file.
4. Muster's built-in default.

Hooks use a different precedence; see [Hooks](#hooks).

If `config.toml` has a syntax error, Muster can't sync repositories even if
you set these values with flags. Help and version still work.
For each setting, Muster validates only the first value it finds.

For example, `config.toml` can set these values:

```toml
dir = "/home/alex/code"
workers = 8
verbose = true
include_archived = true
```

Muster runs at most 8 repositories concurrently by default.

Use `--no-verbose` to turn off verbose output for one run.
Use `--no-include-archived` to skip archived repositories for that run.

You can specify the target user or organization and the update mode
(`--clone-only` or `--force-update`) only on the command line.

## Hooks

Optional shell commands run after a repository is cloned or updated:

- `--post-clone CMD`, `MUSTER_POST_CLONE`, or `post_clone` in
  `~/.config/muster/config.toml` runs in each newly cloned repository.
- `--post-update CMD`, `MUSTER_POST_UPDATE`, or `post_update` in
  `~/.config/muster/config.toml` runs in each fast-forwarded or
  `--force-update` reset repository.
- `--no-hooks` (command line only) skips configured hooks for one run.

Hooks use this precedence, highest first: `--no-hooks`, CLI flag,
environment variable, per-target `config.toml` setting (below), top-level
`config.toml` setting, then none. Passing `""` at any layer disables
lower-precedence hooks for that key.

In `config.toml`, `[org.<login>]` and `[user.<login>]` tables can set
`post_clone` or `post_update` to replace the global hook for that owner.
Matching is ASCII case-insensitive; `""` disables the global hook for that
target.

```toml
post_clone = "deps fetch"
post_update = "make build"

[org.example]
post_update = ""
```

A hook runs via `/bin/sh -c` with the repository root as its working
directory, closed stdin, captured output, and a 60-second timeout. Its
stdout is discarded. Muster runs a hook only after an actual clone,
fast-forward, or reset. It never runs one for an up-to-date, skipped,
blocked, or failed repository.

Hooks receive these environment variables:

- `MUSTER_EVENT`: `cloned`, `updated`, or `reset`
- `MUSTER_OWNER`, `MUSTER_REPO`
- `MUSTER_PATH`: absolute repository root
- `MUSTER_BRANCH`, when known
- `MUSTER_OLD_COMMIT` and `MUSTER_NEW_COMMIT`, on `updated` and `reset` only

If a hook fails or times out, the repository change is kept, the failure is
reported to stderr with the last sanitized stderr line (and the last 20
sanitized lines, up to 4096 bytes, under `--verbose`), and Muster exits
with status `1`.

Muster only runs hooks you explicitly configure on the command line, in the
environment, or in `~/.config/muster/config.toml`. It never executes
scripts found inside cloned repositories.
