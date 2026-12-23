"""Run with python3 tests/integration.py /absolute/or/relative/path/to/reposync."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


GH = r'''
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
env = os.environ
if args[0] in ("--version", "version"):
    print("gh version 2.70.0")
elif args[:2] == ["config", "get"] and "git_protocol" in args:
    print(env["PROTO"])
elif args[:2] == ["auth", "status"]:
    sys.exit(int(env.get("FAULT") == "auth"))
elif args[0] == "api":
    if env.get("FAULT") == "auth":
        sys.exit(4)
    endpoint = next(a.lstrip("/") for a in args if a.lstrip("/").split("?")[0] == "user"
                    or a.lstrip("/").startswith(("orgs/", "users/", "user/")))
    if endpoint.split("?")[0] == "user":
        print("Tester" if any(a in args for a in ("--jq", "-q")) else '{"login":"Tester"}')
    else:
        assert "--paginate" in args and "--slurp" in args
        Path(env["REQUEST"]).write_text(" ".join(args))
        pages = json.loads(Path(env["PAGES"]).read_text())
        if env.get("FAULT") == "page":
            print(json.dumps(pages[:1]))
            sys.exit(1)
        print("[" if env.get("FAULT") == "json" else json.dumps(pages))
else:
    sys.exit(1)
'''

# Run real Git, injecting failures or a concurrent writer at a Git command boundary.
GIT = r'''
printf '%s\n' "$*" >> "$HOME/git.log"
# The coordinator writes the reset list to stderr before revalidating plans.
if [ "$INJECT" = stale ] && grep -q gamma "$HOME/stderr" && mkdir "$HOME/injected" 2>/dev/null; then
    printf 'late edit' > "$VICTIM/tracked"
fi
if [ "$INJECT" = swap ] && grep -q 'beta .* -> ' "$HOME/stderr" && mkdir "$HOME/injected" 2>/dev/null; then
    mv "$VICTIM" "$HOME/original" && mv "$HOME/replacement" "$VICTIM" || exit 8
fi
# Snapshot stderr before the first mutating command, including worktree writes.
if [ "$WATCH" = 1 ]; then
    case " $* " in
      *" read-tree -n "*|*" --dry-run "*) ;;
      *" read-tree "*|*" update-ref "*|*" reset "*|*" checkout "*|*" restore "*)
        if mkdir "$HOME/first-mutation" 2>/dev/null; then
            cp "$HOME/stderr" "$HOME/first-mutation/preview" || exit 9
        fi ;;
    esac
fi
case " $* " in
  *" clone "*)
    "$REAL" "$@" || exit $?
    case "$INJECT" in
      interrupt) exit 7 ;;
      race) mkdir "$FINAL" && ls -di "$FINAL" > "$HOME/inode" ;;
    esac
    exit 0 ;;
esac
exec "$REAL" "$@"
'''


class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = self.home / "checkout root"
        self.owner = self.root / "Acme"
        self.remote = self.home / "bare"
        self.seed = self.home / "seed"
        self.log = self.home / "git.log"
        self.rows = []
        self.env = dict(HOME=str(self.home), PATH=f"{self.home}:{os.defpath}",
                        REAL=shutil.which("git"), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=str(self.home / "config"),
                        GIT_CEILING_DIRECTORIES=str(self.home.parent),
                        GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0",
                        LC_ALL="C", PROTO="https", PAGES=str(self.home / "pages"),
                        REQUEST=str(self.home / "request"))
        for tool in ("mkdir", "ls", "grep", "mv", "cp"):
            (self.home / tool).symlink_to(shutil.which(tool))
        for name, body in (("gh", f"#!{sys.executable} -I\n" + GH), ("git", "#!/bin/sh\n" + GIT)):
            path = self.home / name
            path.write_text(body)
            path.chmod(0o700)
        for key, value in (("user.name", "Fixture"), ("user.email", "test@example.invalid"),
                           ("init.defaultBranch", "main")):
            self.git(self.home, "config", "--global", key, value)
        for prefix in ("https://github.com/", "git@github.com:", "ssh://git@github.com/"):
            self.git(self.home, "config", "--global", "--add",
                     f"url.{self.remote.as_uri()}/.insteadOf", prefix)
        self.seed.mkdir()
        self.git(self.seed, "init")
        self.commit(self.seed, "base", {".gitignore": "ignored\nspare\n", "tracked": "base"})

    def git(self, cwd, *args):
        return subprocess.check_output([self.env["REAL"], *args], cwd=cwd, env=self.env,
                                       stderr=subprocess.PIPE, text=True).strip()

    def commit(self, cwd, message, files=None):
        for name, data in (files or {}).items():
            path = cwd / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(data)
        self.git(cwd, "add", "-A")
        self.git(cwd, "commit", "--allow-empty", "-m", message)
        return self.git(cwd, "rev-parse", "HEAD")

    def add(self, name, owner="Acme", empty=False, missing=False, **fields):
        private = fields.get("private", False)
        row = dict(name=name, owner={"login": owner}, full_name=f"{owner}/{name}",
                   private=private, visibility="private" if private else "public",
                   default_branch="main", archived=False, fork=False)
        self.rows.append({**row, **fields})
        bare = self.remote / owner / (name + ".git")
        if not missing:
            self.git(self.home, "init", "--bare", bare)
            if not empty:
                self.push(name, owner)
        return self.root / owner / name

    def push(self, name, owner="Acme", ref="main"):
        self.git(self.seed, "push", "--force", self.remote / owner / (name + ".git"),
                 "HEAD:refs/heads/" + ref)

    def sync(self, *flags, code=0, target=("org", "acme"), **env):
        pages = [self.rows[:1], self.rows[1:]] if len(self.rows) > 1 else [self.rows]
        Path(self.env["PAGES"]).write_text(json.dumps(pages))
        self.log.write_text("")
        errors = self.home / "stderr"
        with errors.open("w") as stderr:
            run = subprocess.run([BINARY, *target, "--dir", self.root, "--verbose", *flags],
                                 cwd=self.home, env={**self.env, **env}, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=stderr, text=True, timeout=45)
        output = run.stdout + errors.read_text()
        self.assertEqual(run.returncode, code, output + self.log.read_text())
        return output

    def state(self, path):
        files = {p.relative_to(path): (os.readlink(p) if p.is_symlink() else p.read_bytes())
                 for p in path.rglob("*") if ".git" not in p.relative_to(path).parts
                 and (p.is_symlink() or p.is_file())}
        return ((path / ".git/HEAD").read_text(), self.git(path, "rev-parse", "HEAD"),
                self.git(path, "ls-files", "--stage"), (path / ".git/config").read_bytes(), files)

    def test_discovery(self):
        self.sync()
        for owner, endpoint, proto in (("Tester", "user/repos?affiliation=owner", "ssh"),
                                       ("Other", "users/other/repos?type=owner", "https"),
                                       ("Acme", "orgs/acme/repos?type=all", "https")):
            self.rows.clear()
            fork = self.add("Fork", owner, fork=True)
            self.add("Second", owner, private=owner != "Other")
            self.rows.append(self.rows[0])
            kind = "org" if owner == "Acme" else "user"
            self.sync(target=(kind, owner.lower()), PROTO=proto)
            request = Path(self.env["REQUEST"]).read_text().lower()
            path, query = endpoint.split("?")
            self.assertIn(path, request)
            self.assertIn(query, request)
            self.assertEqual(self.log.read_text().count("clone "), 2)
            self.assertTrue((fork.parent / "Second/.git").is_dir())
            url = self.git(fork, "config", "remote.origin.url")
            self.assertTrue(url.startswith(("git@", "ssh://") if proto == "ssh" else "https://"), url)

    def test_incomplete_inventory(self):
        self.add("good")
        self.add("second")
        for fault in ("page", "json", "auth", "owner", "name", "duplicate", "root"):
            with self.subTest(fault=fault):
                saved = self.rows.copy()
                if fault == "owner":
                    self.rows[-1] = dict(self.rows[-1], owner={"login": "Other"})
                if fault == "name":
                    self.rows[-1] = dict(self.rows[-1], name="../escape")
                if fault == "duplicate":
                    self.rows.append(dict(self.rows[0], archived=True))
                if fault == "root":
                    self.root.write_text("occupied")
                self.sync("--force-update", code=2, FAULT=fault)
                self.assertNotRegex(self.log.read_text(), r"\b(clone|fetch|reset)\b")
                self.assertFalse(self.owner.exists())
                self.rows = saved

    def test_resume_and_publication(self):
        done = self.add("done")
        self.sync()
        before = self.state(done)
        new = self.add("new")
        self.sync(code=1, INJECT="interrupt")
        self.assertFalse(new.exists())
        orphan = self.owner / ".reposync-abandoned"
        orphan.mkdir()
        (orphan / "keep").write_text("mine")
        self.sync()
        self.assertEqual(self.log.read_text().count("clone "), 1)
        published = self.state(new)
        self.sync()
        self.assertEqual(self.state(done), before)
        self.assertEqual(self.state(new), published)
        self.assertEqual((orphan / "keep").read_text(), "mine")
        race = self.add("race")
        self.sync(code=1, INJECT="race", FINAL=str(race))
        self.assertEqual(race.stat().st_ino, int((self.home / "inode").read_text().split()[0]))
        self.assertEqual(list(race.iterdir()), [])

    def test_identity(self):
        paths = [self.add(n) for n in ("host", "owner", "absent", "multi", "valid")]
        self.sync()
        host, owner, absent, multi, valid = paths
        for path, url in ((host, "https://example.invalid/Acme/host"),
                          (owner, "git@github.com:Other/owner.git"),
                          (valid, "ssh://git@github.com/ACME/VALID")):
            self.git(path, "remote", "set-url", "origin", url)
        self.git(absent, "remote", "remove", "origin")
        self.git(multi, "config", "--add", "remote.origin.url", "git@github.com:Other/multi")
        self.git(self.owner, "init")
        self.git(self.owner, "remote", "add", "origin", "https://github.com/Acme/nested.git")
        nested = self.add("nested")
        nested.mkdir()
        link = self.add("link")
        link.symlink_to(valid)
        before = list(map(self.state, paths))
        out = self.sync("--clone-only", code=1)
        for name in ("host", "owner", "absent", "multi", "nested", "link"):
            self.assertRegex(out, rf"blocked\s+{name}\b")
        self.assertRegex(out, r"skipped\s+valid\b")
        self.assertTrue(link.is_symlink())
        self.assertEqual(list(nested.iterdir()), [])
        self.assertEqual(list(map(self.state, paths)), before)

    def test_archive_and_fetch_scope(self):
        live = self.add("live")
        archive = self.add("legacy", archived=True)
        self.push("live", ref="topic")
        self.sync()
        self.assertFalse(archive.exists())
        self.sync("--clone-only", "--include-archived")
        old = self.state(archive)
        topic = self.git(live, "rev-parse", "origin/topic")
        tip = self.commit(self.seed, "advance", {"tracked": "new"})
        self.push("live")
        self.push("legacy")
        self.push("live", ref="topic")
        self.git(self.seed, "push", self.remote / "Acme/live.git", "HEAD:refs/tags/new")
        missing = self.add("missing")
        self.sync("--clone-only")
        self.assertNotRegex(self.log.read_text(), r"(?m)^(?:.* )?fetch ")
        self.assertEqual(self.git(live, "rev-parse", "HEAD"), topic)
        self.assertTrue((missing / ".git").exists())
        self.sync()
        self.assertEqual(self.state(archive), old)
        self.assertEqual(self.git(live, "rev-parse", "HEAD"), tip)
        self.assertEqual(self.git(live, "rev-parse", "origin/topic"), topic)
        self.assertEqual(self.git(live, "tag"), "")
        self.sync("--include-archived")
        self.assertEqual(self.git(archive, "rev-parse", "HEAD"), tip)

    def test_checkout_guards(self):
        current = self.add("current")
        empty = self.add("empty", empty=True)
        self.sync()
        (current / "tracked").write_text("edited")
        self.push("empty")
        self.sync()
        self.assertEqual((current / "tracked").read_text(), "edited")
        self.assertFalse((empty / "tracked").exists())
        self.assertEqual(self.git(empty, "branch", "--list"), "")
        self.rows.clear()
        repos = {n: self.add(n) for n in ("dirty", "staged", "detached", "feature",
                                         "renamed", "wrong", "unset", "busy")}
        self.sync()
        for n in ("dirty", "staged"):
            (repos[n] / "tracked").write_text("mine")
        self.git(repos["staged"], "add", "tracked")
        self.git(repos["detached"], "checkout", "--detach")
        self.git(repos["feature"], "checkout", "-b", "work")
        self.git(repos["wrong"], "config", "branch.main.merge", "refs/heads/other")
        self.git(repos["unset"], "branch", "--unset-upstream")
        (repos["busy"] / ".git/MERGE_HEAD").write_text(self.git(self.seed, "rev-parse", "HEAD") + "\n")
        self.commit(self.seed, "advance", {"tracked": "remote"})
        for row in self.rows:
            if row["name"] == "renamed":
                row["default_branch"] = "trunk"
            self.push(row["name"], ref=row["default_branch"])
        before = list(map(self.state, repos.values()))
        for flags in ([], ["--force-update"]):
            out = self.sync(*flags, code=1)
            for name in repos:
                self.assertRegex(out, rf"blocked\s+{name}\b")
            self.assertRegex(out, r"feature\b.*work.*main")
            self.assertRegex(out, r"renamed\b.*main.*trunk")
            self.assertEqual(list(map(self.state, repos.values())), before)

    def test_history_and_failed_fetch(self):
        ahead = self.add("ahead")
        rewritten = self.add("rewritten")
        stale = self.add("stale")
        self.sync()
        self.commit(ahead, "local")
        self.commit(self.seed, "original")
        self.push("rewritten")
        self.push("stale")
        self.git(rewritten, "pull", "--ff-only")
        self.git(stale, "fetch")
        (self.remote / "Acme/stale.git").rename(self.home / "offline")
        self.git(self.seed, "reset", "--hard", "HEAD~")
        self.commit(self.seed, "replacement")
        self.commit(self.seed, "another")
        self.push("rewritten")
        before = [self.state(p) for p in (ahead, rewritten, stale)]
        out = self.sync(code=1)
        self.assertRegex(out, r"blocked\s+ahead\b.*\b1\b")
        self.assertRegex(out, r"blocked\s+rewritten\b.*\b1\b.*\b2\b")
        self.assertRegex(out, r"failed\s+stale\b")
        self.assertEqual([self.state(p) for p in (ahead, rewritten, stale)], before)
        self.sync("--force-update", code=1)
        self.assertEqual(self.state(stale), before[-1])
        for path in (ahead, rewritten):
            self.assertEqual(self.git(path, "rev-parse", "HEAD"),
                             self.git(self.remote / "Acme" / (path.name + ".git"), "rev-parse", "HEAD"))

    def test_collisions(self):
        for force in (False, True):
            self.rows.clear()
            self.git(self.seed, "reset", "--hard", self.git(self.seed, "rev-list", "--max-parents=0", "HEAD"))
            paths = [self.add(f"{kind}{int(force)}") for kind in
                     ("safe", "file", "ignored", "prefix", "directory", "symlink")]
            self.sync()
            if force:
                for path in paths:
                    self.commit(path, "local")
            safe, file, ignored, prefix, directory, link = paths
            (safe / "spare").write_text("keep")
            (safe / "scratch").write_text("keep")
            (file / "incoming").write_text("mine")
            (ignored / "ignored").write_text("mine")
            (prefix / "folder").write_text("mine")
            (directory / "incoming").mkdir()
            (directory / "incoming/child").write_text("mine")
            link.joinpath("folder").symlink_to(self.home)
            self.commit(self.seed, "incoming", {"incoming": "new", "folder/leaf": "new"})
            (self.seed / "ignored").write_text("new")
            self.git(self.seed, "add", "-f", "ignored")
            tip = self.commit(self.seed, "ignored target")
            for path in paths:
                self.push(path.name)
            before = list(map(self.state, paths[1:]))
            out = self.sync(*(["--force-update"] if force else []), code=1)
            for path in paths[1:]:
                self.assertRegex(out, rf"blocked\s+{path.name}\b")
            self.assertEqual(list(map(self.state, paths[1:])), before)
            self.assertFalse((self.home / "leaf").exists())
            self.assertEqual(self.git(safe, "rev-parse", "HEAD"), tip)
            for name in ("spare", "scratch"):
                self.assertEqual((safe / name).read_text(), "keep")

    def test_force_batch_and_stale_plan(self):
        first, second, stale, behind, dirty = [
            self.add(n) for n in ("alpha", "beta", "gamma", "healthy", "modified")]
        self.sync()
        for path in (first, second, stale, dirty):
            self.commit(path, "local", {"tracked": "local"})
        (dirty / "tracked").write_text("mine")
        protected = self.state(dirty)
        old = self.git(stale, "rev-parse", "HEAD")
        tip = self.commit(self.seed, "remote", {"tracked": "remote"})
        for row in self.rows:
            self.push(row["name"])
        missing = self.add("zzlast")
        self.sync("--force-update", "--jobs", "1", code=1, INJECT="stale", VICTIM=str(stale))
        for path in (first, second, behind, missing):
            self.assertEqual(self.git(path, "rev-parse", "HEAD"), tip)
            self.assertEqual((path / "tracked").read_text(), "remote")
        self.assertTrue((self.home / "injected").exists())
        self.assertEqual(self.state(dirty), protected)
        self.assertEqual(self.git(stale, "rev-parse", "HEAD"), old)
        self.assertEqual((stale / "tracked").read_text(), "late edit")

    def test_clone_default_remote(self):
        self.git(self.home, "config", "--global", "clone.defaultRemoteName", "upstream")
        path = self.add("custom")
        self.sync()
        self.assertEqual(self.git(path, "remote"), "origin")
        self.assertEqual(self.git(path, "rev-parse", "--abbrev-ref", "@{upstream}"), "origin/main")
        tip = self.commit(self.seed, "advance", {"tracked": "new"})
        self.push(path.name)
        self.sync()
        self.assertEqual(self.git(path, "rev-parse", "HEAD"), tip)

    def test_git_destination(self):
        self.add("good")
        self.add(".git", missing=True)
        self.sync(code=2)
        self.assertFalse(self.owner.exists())
        self.assertNotRegex(self.log.read_text(), r"\b(clone|fetch|reset)\b")

    def forged_history(self, kind):
        path = self.add(kind)
        self.sync()
        local = self.commit(path, "local", {"tracked": "mine"})
        remote = self.commit(self.seed, "remote", {"tracked": "theirs"})
        self.push(kind)
        self.git(path, "fetch", "origin")
        # Make the remote appear to descend from an unrelated local-only commit.
        if kind == "replace":
            self.git(path, "replace", "--graft", remote, local)
        else:
            (path / ".git/info/grafts").write_text(f"{remote} {local}\n")
        self.assertEqual(self.git(path, "merge-base", local, remote), local)
        before = self.state(path)
        out = self.sync(code=1)
        self.assertRegex(out, rf"blocked\s+{kind}\b")
        self.assertEqual(self.state(path), before)

    def test_grafts(self):
        self.forged_history("grafts")

    def test_replace_refs(self):
        self.forged_history("replace")

    def pending(self):
        paths = [self.add(name) for name in ("alpha", "beta")]
        self.sync()
        for path in paths:
            self.commit(path, path.name, {"tracked": path.name})
        return paths

    def test_reset_order(self):
        paths = self.pending()
        target = self.git(self.seed, "rev-parse", "HEAD")
        old = [self.git(p, "rev-parse", "HEAD") for p in paths]
        self.sync("--force-update", WATCH="1")
        preview = (self.home / "first-mutation/preview").read_text()
        for path, commit in zip(paths, old):
            self.assertRegex(preview, rf"(?m)^\s*{path.name}\s+main\s+{commit[:7]}[a-f0-9]*"
                                      rf"\s+->\s+{target[:7]}[a-f0-9]*\s+1 local commit\b")
            self.assertEqual(self.git(path, "rev-parse", "HEAD"), target)

    def test_closed_stderr(self):
        paths = self.pending()
        before = list(map(self.state, paths))
        read, write = os.pipe()
        os.close(read)  # No reader even at process startup: the first write gets EPIPE.
        with os.fdopen(write, "wb") as broken:
            result = subprocess.run([BINARY, "org", "acme", "--dir", self.root, "--force-update"],
                                    cwd=self.home, env={**self.env, "WATCH": "1"},
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=broken, timeout=45)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertFalse((self.home / "first-mutation").exists())
        self.assertEqual(list(map(self.state, paths)), before)

    def test_replaced_checkout(self):
        other, victim = self.pending()
        before = self.state(victim)
        shutil.copytree(victim, self.home / "replacement", symlinks=True)
        out = self.sync("--force-update", "--jobs", "1", code=1,
                        INJECT="swap", VICTIM=str(victim))
        self.assertRegex(out, r"blocked\s+beta\b.*stale")
        self.assertEqual(self.state(self.home / "original"), before)
        self.assertEqual(self.state(victim), before)
        self.assertEqual(self.git(other, "rev-parse", "HEAD"), self.git(self.seed, "rev-parse", "HEAD"))

    def test_mixed_results(self):
        self.add("private", private=True, missing=True)
        self.add("occupied").mkdir(parents=True)
        self.add("archive", archived=True)
        good = self.add("good")
        self.rows.append(self.rows[-1])
        out = self.sync(code=1)
        for result in ("1 cloned", "1 archived", "1 blocked", "1 failed"):
            self.assertEqual(out.count(result), 1, out)
        self.assertTrue((good / ".git").exists())
        self.rows = self.rows[2:]
        self.sync()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    BINARY = Path(sys.argv.pop(1)).resolve(strict=True)
    unittest.main()