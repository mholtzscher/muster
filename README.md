# Muster

Clone a GitHub user's or organization's repositories and keep them up to date.

![Muster clones three sample repositories, then fast-forwards one on the next run.](demo/muster.gif)

[Watch the demo with playback controls (MP4, 11s)](demo/muster.mp4)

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
