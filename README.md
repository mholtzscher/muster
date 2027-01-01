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
./muster user octocat -d ~/code
./muster
```

Muster clones repositories into `~/code/<owner>/<repo>` in these examples.
It skips archived repositories by default.

Run `./muster` without a subcommand to sync every `[org.<login>]` and
`[user.<login>]` table in your `config.toml`. See
[Configuration](#configuration) for file locations, examples, and exit statuses.

Run the same command again to clone new repositories and fast-forward clean
default branches. Muster leaves feature branches and local commits alone.
Use `--clone-only` to skip existing clones, or `--dry-run` (`-n`) to inspect
and plan every repository action without creating directories, updating
checkouts, or executing hooks.

**Warning:** `--force-update` (`-f`, available on `org` and `user` only) can
discard local commits without prompting. Combine `-fn` (`--force-update --dry-run`)
to preview which branches would be reset before applying changes.

Run `./muster --help`, `./muster org --help`, or `./muster user --help` for all options.

### Common flags

| Flag | Short | Bare `muster` | `org` / `user` | Description |
|---|---|---|---|---|
| `--dir <PATH>` | `-d` | Yes | Yes | Destination root `[default: .]` |
| `--workers <N>` | `-j` | Yes | Yes | Maximum concurrent repository workers `[default: 8]` |
| `--config <PATH>` | `-c` | Yes | Yes (and `config`) | Path to `config.toml` |
| `--clone-only` | | Yes | Yes | Leave existing clones unchanged |
| `--force-update` | `-f` | No | Yes | Reset ahead or diverged default branches without prompting |
| `--dry-run` | `-n` | Yes | Yes | Plan actions (`would clone`, `would update`, `would reset`) without cloning, modifying checkouts, or running hooks (still fetches remote refs) |
| `--no-hooks` | | Yes | Yes | Skip configured `post_clone` and `post_update` hooks |
| `--verbose` / `--no-verbose` | `-v` | Yes | Yes | Show or hide `current` and `skipped` repositories |
| `--color <WHEN>` | | Yes | Yes | Color output: `auto`, `always`, or `never` `[default: auto]` |
| `--json` | | Yes | Yes | Emit structured machine-readable JSON to stdout |

## Output, color, dry-run, and JSON

### Color (`--color` and `NO_COLOR`)

Muster resolves color mode in this order: `--color <auto|always|never>`,
`MUSTER_COLOR`, `color` in `config.toml`, then `auto`.

In `auto` mode, Muster follows [no-color.org](https://no-color.org/):
- A non-empty `NO_COLOR` disables ANSI color (an empty `NO_COLOR=""` does not).
- A non-empty, non-`"0"` `FORCE_COLOR` or `CLICOLOR_FORCE` enables color even when stdout is redirected.
- `CLICOLOR=0` or `TERM=dumb` disables color.
- Otherwise, color is enabled when stdout is a terminal.

### Dry-run (`--dry-run` / `-n`)

`--dry-run` runs GitHub discovery, repository filtering, local inspection,
checkout status checks, `git fetch`, commit comparison, and overwrite-safety
checks without creating `<dir>/<owner>`, cloning repositories, fast-forwarding
or resetting branches, or running hooks. Planned mutations report `would clone`,
`would update`, or `would reset`, exiting `0` when all planned actions are
clean and `1` if any repository is blocked or fails inspection/fetch.

### JSON (`--json`)

`--json` suppresses interactive progress spinners and human text lines, writing
one structured JSON document to stdout while preserving exit codes (`0` on
success, `1` on repository or hook failure, `2` on usage, configuration, or
discovery failure).

- Single-target runs (`muster org <login> --json`, `muster user <login> --json`)
  emit a report object with `kind`, `target`, `owner`, `directory`, `mode`,
  `dry_run`, `discovered`, `matched`, `filtered`, `elapsed_ms`, `ok`, `counts`,
  and `repositories` (sorted by repository name).
- Bare multi-target runs (`muster --json`) emit `{ "dry_run", "ok", "targets": [...] }`
  with one report object per configured target in execution order.

## Shell completions

Generate completion scripts for Bash, Zsh, or Fish:

```sh
./muster completions bash
./muster completions zsh
./muster completions fish
```

## Configuration

```sh
./muster config --path   # Print the resolved config.toml path.
./muster config --init   # Create a starter config.toml if missing.
./muster config --check  # Parse and validate config.toml without syncing.
./muster config          # Print the saved file unchanged.
```

Muster locates `config.toml` in this order:

1. `--config <PATH>` (`-c`), accepted on `muster`, `org`, `user`, and `config`.
2. `MUSTER_CONFIG` environment variable.
3. `$XDG_CONFIG_HOME/muster/config.toml` when `XDG_CONFIG_HOME` is set and non-empty,
   otherwise `~/.config/muster/config.toml`.

`./muster config` shows the file contents verbatim. If the file is missing,
Muster suggests `--init`. `--init` creates parent directories, writes starter
defaults with commented examples, and never overwrites an existing file (exiting
with status `2` instead). `--path` prints the resolved file path, and `--check`
validates TOML syntax, top-level keys, and every `[org.<login>]` and
`[user.<login>]` table without calling Git or GitHub tools.

Unknown keys in `config.toml` (both at the top level and inside `[org.<login>]`
or `[user.<login>]` tables) are rejected with an error naming the unknown key,
and TOML syntax errors report the file path along with `line:col` and parser
reason. When an explicit `--config` or `MUSTER_CONFIG` path does not exist,
sync commands fail with status `2` rather than falling back to defaults.

For `dir`, `workers`, `verbose`, and `color`, Muster uses the first value it
finds in this order:

1. A flag you pass on the command line.
2. The corresponding environment variable: `MUSTER_DIR`, `MUSTER_WORKERS`,
   `MUSTER_VERBOSE`, or `MUSTER_COLOR`.
3. The corresponding top-level key in `config.toml`.
4. Muster's built-in default.

Bare `./muster` accepts `--dir` (`-d`), `--workers` (`-j`), `--config` (`-c`),
`--clone-only`, `--dry-run` (`-n`), `--no-hooks`, `--verbose` (`-v`),
`--no-verbose`, `--color`, and `--json`, applying them across every configured
target. `--force-update` (`-f`) and per-run filter or hook command flags require
an explicit `org` or `user` subcommand.

Filter settings (`include_archived`, `include_forks`, `visibility`,
`include`, and `exclude`) add one layer between the environment variable
and the top-level `config.toml` key: the `[org.<login>]` or
`[user.<login>]` table for the target. See [Filtering](#filtering) for the
full order.

Hooks use a different precedence; see [Hooks](#hooks).

If `config.toml` has a syntax error or an unknown key, Muster refuses to sync
even if values are overridden with flags. Help, version, and `completions`
still work.

`./muster` without a subcommand syncs organizations, then users, sequentially
and in file order within each group. You can configure just users or just
organizations. Even empty tables select a target.
For example, `anomalyco` syncs before `octocat`, even though the
`[user.octocat]` table is empty:

```toml
[org.anomalyco]
exclude = ["*-old"]

[user.octocat]
```

Existing environment, filter, and hook settings apply to each target as they
would to `./muster org <login>` or `./muster user <login>`. Muster validates
every configured target before syncing any of them. If no
`[org.<login>]` or `[user.<login>]` table exists, or if the configuration
is invalid, Muster syncs nothing and exits with status `2`. It prints a
summary per target, continues after a failure, and exits with `0` on
complete success, `1` after a repository or hook failure, or `2` after a
discovery or setup error. If failures have different statuses, the highest
status wins.

For example, `config.toml` can set these values:

```toml
dir = "~/code"
workers = 8
verbose = true
color = "auto"
include_archived = true
include_forks = true
visibility = "all"
include = []
exclude = []
```

In `config.toml` only, a `dir` of `~` expands to your home directory and `~/...`
expands under it; `~someone/...` and other paths are used as written. This
expansion does not apply to `--dir` or `MUSTER_DIR`.

Muster runs at most 8 repositories concurrently by default.

Use `--no-include-archived` to skip archived repositories for that run.
See [Filtering](#filtering) for the other filter flags.

## Filtering

Muster filters the discovered repositories before it creates
`<dir>/<owner>` or starts workers. A repository must pass every filter.
The header shows matched-of-discovered repositories and the summary counts
filtered ones. With two discovered repositories and one match that clones,
the header reads `Team · 1 of 2 repositories · 8 workers` and the summary
reads `1 cloned · 1 filtered`. If no repository matches, the header reads
`Team · 0 of 2 repositories · 8 workers`, the summary reads `2 filtered`,
and Muster does not create `<dir>/<owner>`. Filtered repositories do not
appear as `skipped` lines under `--verbose`.

| Filter | Flag | Environment variable | `config.toml` key | Default |
|---|---|---|---|---|
| Archived repositories | `--include-archived` / `--no-include-archived` | `MUSTER_INCLUDE_ARCHIVED` | `include_archived` | `false` |
| Forks | `--include-forks` / `--no-include-forks` | `MUSTER_INCLUDE_FORKS` | `include_forks` | `true` |
| Visibility | `--visibility LEVEL` | `MUSTER_VISIBILITY` | `visibility` | `"all"` |
| Include patterns | `--include PATTERN` (repeatable) | `MUSTER_INCLUDE` (comma-separated) | `include` | `[]` |
| Exclude patterns | `--exclude PATTERN` (repeatable) | `MUSTER_EXCLUDE` (comma-separated) | `exclude` | `[]` |

`--visibility` accepts `all`, `public`, `private`, or `internal` (ASCII case-insensitive).
Set `MUSTER_INCLUDE` and `MUSTER_EXCLUDE` to comma-separated patterns, for
example `MUSTER_EXCLUDE="*-old,scratch-*"`.

Muster resolves each filter separately, in this order:

1. The flag on the command line.
2. The environment variable.
3. The `[org.<login>]` or `[user.<login>]` table for the target.
4. The top-level key in `config.toml`.
5. The built-in default in the table above.

A flag replaces the configured list for its own key. Passing `--include`
does not clear `exclude`, and passing `--exclude` does not clear `include`.
There is no `--no-filters` flag.

`include` and `exclude` match repository names as globs. `*` matches any
run of characters, including an empty run. `?` matches exactly one
character. Matching ignores ASCII case. If `include` is not empty, the
name must match at least one include pattern. Any exclude match removes
the repository, even if an include pattern matches: exclude wins over
include. An empty `include` list matches every repository; an empty
`exclude` list excludes none.

To clear a configured list in `config.toml`, set `include = []` or
`exclude = []` in the `[org.<login>]` or `[user.<login>]` table (or at the
top level). To clear it for one run, pass a single `--include ""` or
`--exclude ""`, or set `MUSTER_INCLUDE=""` or `MUSTER_EXCLUDE=""`.

```toml
include = ["docs-*"]
exclude = ["*-draft"]

[org.example]
include_archived = true
visibility = "private"
```

## Hooks

Optional shell commands run after a repository is cloned or updated:

- `--post-clone CMD`, `MUSTER_POST_CLONE`, or `post_clone` in
  `config.toml` runs in each newly cloned repository.
- `--post-update CMD`, `MUSTER_POST_UPDATE`, or `post_update` in
  `config.toml` runs in each fast-forwarded or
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
fast-forward, or reset. It never runs one during `--dry-run` or for an
up-to-date, skipped, blocked, or failed repository.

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
environment, or in `config.toml`. It never executes scripts found inside
cloned repositories.
