"""Offline acceptance tests: python3 tests/cli.py /path/to/reposync [unittest options]."""

import errno
import json
import os
from pathlib import Path
import pty
import re
import shutil
import signal
import subprocess as sp
import sys
import tempfile
import threading
import time
import unittest


def stub(tool, args):
    home = Path(os.environ["HOME"])
    with (home / "calls").open("a") as log:
        print(tool, *args, file=log)
    if tool == "gh":
        if "--version" in args:
            print("gh version 2.80.0")
        elif "config" in args:
            print("https")
        elif "api" in args and any("/repos" in arg for arg in args):
            if "DELAY" in os.environ:
                time.sleep(float(os.environ["DELAY"]))
            fault = os.getenv("FAULT")
            if fault == "signal":
                os.kill(os.getpid(), signal.SIGTERM)
            if fault == "exit":
                print("https://user:SECRET@github.com/\ncloned injected\x1b[31m\u202e"
                      + "x" * 16000, file=sys.stderr)
                sys.exit(7)
            pages = (home / "pages").read_text()
            if fault == "oversize":
                # Even a prefix ending in valid JSON must not pass as complete.
                print(pages, end="")
                for _ in range(64):
                    sys.stdout.write(" " * 1048576)
                print("!")
            else:
                print(pages[:-1] if fault == "broken" else pages)
        elif "api" in args:
            print("Viewer" if {"--jq", "-q"}.intersection(args) else '{"login":"Viewer"}')
        else:
            sys.exit(2)
        return

    git = os.environ["REAL_GIT"]
    if "clone" in args or "fetch" in args:
        os.environ["GIT_CONFIG_GLOBAL"] = str(home / "transport")
    if "clone" not in args or "LIMIT" not in os.environ:
        os.execv(git, [git, *args])
    name = next(a for a in args if a.startswith("https://github.com/")).split("/")[-1]
    name = name.removesuffix(".git")
    events = home / "events"

    def record(sign):
        with events.open("a") as log:
            print(sign + name, file=log)

    record("+")
    limit = int(os.environ["LIMIT"])
    deadline = time.monotonic() + 15
    while (events.read_text().count("+") < limit or
           (limit > 1 and name == "r00" and not (home / "release").exists())):
        if time.monotonic() > deadline:
            sys.exit("clone gate timed out")
        time.sleep(.01)
    status = sp.call([git, *args])
    record("-")
    sys.exit(status)


if Path(sys.argv[0]).name in ("git", "gh"):
    stub(Path(sys.argv[0]).name, sys.argv[1:])
    sys.exit(0)


class CLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = self.home / "work"
        self.bin = self.home / "bin"
        self.root.mkdir()
        self.bin.mkdir()
        git = shutil.which("git")
        self.assertIsNotNone(git)
        self.env = dict(HOME=str(self.home), PATH=str(self.bin), REAL_GIT=git,
                        GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file",
                        GIT_TERMINAL_PROMPT="0", TERM="xterm-256color", LC_ALL="C")
        for tool in ("gh", "git"):
            path = self.bin / tool
            path.write_text(f"#!{sys.executable}\n" + Path(__file__).read_text())
            path.chmod(0o755)
        self.inventory("docs")

    def inventory(self, *names):
        rows = [dict(name=n, owner={"login": "Team"}, full_name="Team/" + n,
                     archived=n == "legacy", private=False, visibility="public",
                     default_branch="main", fork=False) for n in names]
        (self.home / "pages").write_text(json.dumps([rows]))

    def seed(self):
        # Keep GitHub origins for verification; allow only local file transport.
        def git(*args):
            sp.run([self.env["REAL_GIT"], *args], env=self.env, cwd=self.home,
                   check=True, capture_output=True)

        git("init", "-b", "main", "source")
        git("-C", "source", "-c", "user.name=Test", "-c", "user.email=t@example.org",
            "commit", "--allow-empty", "-m", "initial")
        # Map each complete URL separately so every clone shares the seed.
        for row in json.loads((self.home / "pages").read_text())[0]:
            url = "https://github.com/" + row["full_name"]
            for suffix in ("", ".git"):
                git("config", "--file", "transport", "--add",
                    f"url.{self.home / 'source'}.insteadOf", url + suffix)

    def invoke(self, *args, code=0, terminal=False, **env):
        master, slave = pty.openpty() if terminal else (None, sp.PIPE)
        chunks = []
        errors = []

        def drain(fd):
            while True:
                try:
                    data = os.read(fd, 8192)
                except OSError as exc:
                    if terminal and exc.errno == errno.EIO:
                        return
                    errors.append(exc)
                    return
                if not data:
                    return
                chunks.append(data)
                if "LIMIT" in env and re.search(rb"(?m)^\s*cloned\s+r(?!00)\d\d\s*$",
                                                b"".join(chunks)):
                    (self.home / "release").touch()

        with tempfile.TemporaryFile() as stderr, sp.Popen([BINARY, *args], cwd=self.root, env={**self.env, **env},
                      stdin=sp.DEVNULL, stdout=slave, stderr=slave if terminal else stderr,
                      start_new_session=True) as proc:
            if terminal:
                os.close(slave)
            reader = threading.Thread(target=drain, args=(master if terminal else proc.stdout.fileno(),),
                                      daemon=True)
            reader.start()
            try:
                proc.wait(timeout=30)
                stderr.seek(0)
                err = stderr.read()
                reader.join(2)
                self.assertFalse(reader.is_alive(), "output pipe still open")
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGKILL)
                if terminal:
                    os.close(master)
        self.assertFalse(errors)
        out, err = b"".join(chunks).decode(), (err or b"").decode()
        self.assertEqual(proc.returncode, code, (out, err))
        if not terminal:
            self.assertNotRegex(out + err, r"[\x00-\x08\x0b-\x1f\x7f\u202a-\u202e]")
            if code == 2:
                self.assertTrue(err.strip())
                self.assertEqual(out, "")
            else:
                self.assertEqual(err, "")
        return err if code == 2 else out

    def test_help_without_tools(self):
        for path in self.bin.iterdir():
            path.unlink()
        for args in [(), ("org",), ("user",)]:
            text = " ".join(self.invoke(*args, "--help").lower().split())
            self.assertEqual(text.count("usage:"), 1)
            if args:
                self.assertIn("--force-update", text)
                self.assertIn("local commit", text)
                self.assertRegex(text, r"(without|no) (a )?(prompt|confirmation)")
        self.assertFalse(list(self.root.iterdir()))

    def test_invalid_before_discovery(self):
        alternative = self.root / "\ufffd"
        alternative.mkdir()
        cases = [(), ("org",), ("user", ""), ("other", "team"), ("org", "../bad"),
                 ("user", "a/b"), ("org", "a\nb"), ("org", "..")]
        options = [("--dir",), ("--dir", ""), ("--dir", b"\xff"), ("--jobs",),
                   ("--clone-only", "--force-update")]
        options += [("--jobs", n) for n in ("0", "-1", "1.5", str(2**64))]
        options += [(flag,) for flag in ("--yes", "--update", "--no-update", "--bogus")]
        for args in cases + [("org", "team", *opts) for opts in options]:
            with self.subTest(args=args):
                self.invoke(*args, code=2)
                self.assertFalse((self.home / "calls").exists())
                self.assertEqual(list(self.root.rglob("*")), [alternative])

    def test_unavailable_tools(self):
        for tool in ("git", "gh"):
            path = self.bin / tool
            original = path.read_bytes()
            for broken in (False, True):
                with self.subTest(tool=tool, broken=broken):
                    if broken:
                        path.write_text("#!/missing/interpreter\n")
                        path.chmod(0o755)
                    else:
                        path.unlink()
                    self.assertIn(tool, self.invoke("org", "team", code=2).lower())
                    self.assertFalse(list(self.root.iterdir()))
            path.write_bytes(original)
            path.chmod(0o755)

    def test_discovery_errors(self):
        for fault in ("exit", "signal", "broken", "oversize"):
            with self.subTest(fault=fault):
                err = self.invoke("org", "team", FAULT=fault, code=2)
                self.assertLess(len(err), 4096)
                self.assertNotRegex(err, r"SECRET|(?m:^\s*cloned injected)")
                if fault == "exit":
                    self.assertRegex(err, r"\b7\b")
                if fault == "signal":
                    self.assertRegex(err.lower(), rf"signal.*\b{int(signal.SIGTERM)}\b")
                self.assertFalse(list(self.root.iterdir()))

    def test_modes_and_reporting(self):
        self.inventory("docs", "legacy")
        self.seed()
        args = ("user", "team", "--dir", "new root")
        owner = self.root / "new root/Team"
        first = self.invoke(*args, "--clone-only", DELAY="0.35")
        self.assertGreaterEqual(float(re.search(r"Completed in ([\d.]+)s", first)[1]), .3)
        self.assertRegex(first, r"Team.*2 repositories.*4 jobs")
        self.assertRegex(first, r"(?m)^\s*cloned\s+docs\s*$")
        self.assertTrue((owner / "docs/.git").is_dir())
        self.assertFalse((owner / "legacy").exists())
        for verbose in (False, True):
            out = self.invoke(*args, *(["--verbose"] if verbose else []))
            self.assertRegex(out, r"1 current.*1 archived")
            self.assertRegex(out, r"Completed in \d+(?:\.\d+)?s")
            self.assertNotRegex(out, r"\b0 (cloned|updated|blocked|failed)|checked")
            for pattern in (r"current\s+docs", r"skipped\s+legacy\s+archived"):
                self.assertEqual(bool(re.search(pattern, out)), verbose, out)
            if not verbose:
                self.assertNotRegex(out, r"docs|legacy")
        self.invoke(*args, "--force-update", "--include-archived")
        self.assertTrue((owner / "legacy/.git").is_dir())
        self.assertIn("2 up to date", self.invoke(*args, "--include-archived"))

    def test_jobs(self):
        names = [f"r{i:02}" for i in range(17)]
        self.inventory(*names)
        self.seed()
        for limit in (1, 4, 8):
            with self.subTest(limit=limit):
                events = self.home / "events"
                events.write_text("")
                (self.home / "release").unlink(missing_ok=True)
                flags = [] if limit == 4 else ["--jobs", str(limit), "--dir", str(limit)]
                out = self.invoke("org", "team", *flags, LIMIT=str(limit))
                self.assertCountEqual([e[1:] for e in events.read_text().splitlines()
                                       if e.startswith("+")], names)
                active = set()
                peak = 0
                for line in events.read_text().splitlines():
                    if line.startswith("+"):
                        self.assertNotIn(line[1:], active)
                        active.add(line[1:])
                        peak = max(peak, len(active))
                    else:
                        active.remove(line[1:])
                self.assertFalse(active)
                self.assertEqual(peak, limit)
                results = re.findall(r"(?m)^[ \t]*cloned[ \t]+(r\d+)[ \t]*$", out)
                self.assertCountEqual(results, names)
                if limit > 1:
                    self.assertNotEqual(results[0], "r00")
                root = self.root if limit == 4 else self.root / str(limit)
                self.assertEqual(sorted(p.name for p in (root / "Team").iterdir()), names)

    def test_terminal(self):
        self.inventory("one", "two")
        self.seed()
        for color in (True, False):
            with self.subTest(color=color):
                out = self.invoke("org", "team", "--dir", str(color), terminal=True,
                                  **({} if color else {"NO_COLOR": "1"}))
                sgr = r"\x1b\[[0-9;]*m"
                self.assertEqual(bool(re.search(sgr, out)), color, out)
                plain = re.sub(sgr, "", out).replace("\r\n", "\n")
                self.assertRegex(plain, r"[01]/2 checked.*[12] active")
                self.assertNotRegex(plain, r"[3-9] active")
                self.assertIn("\r", plain)
                before, summary, after = plain.partition("2 cloned")
                self.assertTrue(summary, plain)
                self.assertNotIn("checked", after)
                self.assertIn("Completed in", after)
                # Replay carriage returns and erase-line sequences to catch
                # counters that scroll into the permanent transcript.
                for line in before.split("\n"):
                    visible = ""
                    for part in line.split("\r"):
                        if re.search(r"\x1b\[[02]?K", part):
                            visible = ""
                        part = re.sub(r"\x1b\[[02]?K", "", part)
                        visible = part + visible[len(part):]
                    self.assertNotRegex(visible, r"checked|active")


if __name__ == "__main__":
    BINARY = str(Path(sys.argv.pop(1)).resolve(strict=True))
    unittest.main()