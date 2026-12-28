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

For each setting, `org` and `user` use the first value they find in this order:

1. A flag you pass on the command line.
2. The corresponding environment variable: `MUSTER_DIR`, `MUSTER_WORKERS`,
   `MUSTER_VERBOSE`, or `MUSTER_INCLUDE_ARCHIVED`.
3. The corresponding key in the optional `~/.config/muster/config.toml` file.
4. Muster's built-in default.

If `config.toml` has a syntax error, Muster can't sync repositories even if
you set all four values with flags. Help and version still work.
For each setting, Muster validates only the first value it finds.

For example, `config.toml` can set all four values:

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
