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
./muster
```

Muster clones repositories into `~/code/<owner>/<repo>` in these examples.
It skips archived repositories by default.

Run `./muster` without a subcommand to sync every `[org.<login>]` table,
then every `[user.<login>]` table, in `~/.config/muster/config.toml`.
Tables sync in file order within each group, including empty tables and
configs with only user tables. An uncommented user table runs the normal
sync, including its hooks. Without a subcommand, Muster uses only the
normal sync, so use `org` or `user` with `--clone-only` or
`--force-update` for those modes. See [Configuration](#configuration) for
an example and the exit statuses.

Run the same command again to clone new repositories and fast-forward clean
default branches. Muster leaves feature branches and local commits alone.
Use `--clone-only` to skip existing clones.

**Warning:** `--force-update` can discard local commits without prompting.

Run `./muster org --help` or `./muster user --help` for all options.

## Configuration

```sh
./muster config --init  # Create a starter config.toml if missing.
./muster config         # Print the saved file unchanged.
```

`./muster config` shows the file contents, including comments and
invalid TOML, and does not show resolved overrides. If the file is
missing, Muster suggests `--init`. `--init` creates parent directories,
writes starter defaults with commented examples, and prints the location.
It never overwrites an existing file. It exits with status `2` instead.
Neither form syncs repositories or calls GitHub tools. To run `./muster`
without a subcommand, uncomment an `[org.<login>]` or `[user.<login>]` table.

For `dir`, `workers`, and `verbose`, Muster uses the first value it
finds in this order:

1. A flag you pass on the command line.
2. The corresponding environment variable: `MUSTER_DIR`, `MUSTER_WORKERS`,
   or `MUSTER_VERBOSE`.
3. The corresponding key in the optional `~/.config/muster/config.toml` file.
4. Muster's built-in default.

Run `./muster --verbose` to show current and skipped repositories for every
target. `./muster --no-verbose` turns this off. Both flags override the
environment and file values. Other sync flags remain available only on
`org` and `user`.

Filter settings (`include_archived`, `include_forks`, `visibility`,
`include`, and `exclude`) add one layer between the environment variable
and the top-level `config.toml` key: the `[org.<login>]` or
`[user.<login>]` table for the target. See [Filtering](#filtering) for the
full order.

Hooks use a different precedence; see [Hooks](#hooks).

If `config.toml` has a syntax error, Muster can't sync repositories even if
you set these values with flags. Help and version still work.
For each setting, Muster validates only the first value it finds.

For example, `./muster` without a subcommand syncs `anomalyco` first and
`octocat` second, even though the `[user.octocat]` table is empty:

```toml
[org.anomalyco]
exclude = ["*-old"]

[user.octocat]
```

Existing environment, filter, and hook settings apply to each target as
they would to `./muster org <login>` or `./muster user <login>`. Muster
validates the configuration for every configured organization and user before
it syncs any of them. If no `[org.<login>]` or `[user.<login>]` table
exists, or the configuration is invalid, Muster syncs nothing and exits with
status `2`.

Without a subcommand, Muster syncs organizations, then users, sequentially,
prints a summary for each target, and continues after a failure. It exits
with `0` after complete success, `1` after a repository or hook failure,
and `2` after a discovery or setup error. If failures have different
statuses, the highest status wins.

For example, `config.toml` can set these values:

```toml
dir = "~/code"
workers = 8
verbose = true
include_archived = true
include_forks = true
visibility = "all"
include = []
exclude = []
```

In `config.toml` only, a `dir` of `~` expands to `$HOME` and `~/...`
expands under `$HOME`; `~someone/...` and other paths are used as
written. This expansion does not apply to `--dir` or `MUSTER_DIR`.

Muster runs at most 8 repositories concurrently by default.

Use `--no-verbose` to turn off verbose output for one run.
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

`--visibility` accepts `all`, `public`, `private`, or `internal`.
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
