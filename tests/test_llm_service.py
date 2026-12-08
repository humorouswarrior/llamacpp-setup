#!/usr/bin/env python3
"""Tests for `llm service` (llama-server as a persistent systemd user service) and `llm start` with it, in a
sandbox: a temporary config folder, and stand-ins for systemctl, systemd-run, pgrep and curl that record what
they're asked. Nothing is installed, and the real llama-server is never stopped or started. The unit written is
checked with the real `systemd-analyze verify`.

  python3 tests/test_llm_service.py
"""
import http.server, os, shutil, subprocess, tempfile, threading, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LLM = os.path.join(REPO, "bin", "llm")

STUBS = {
    # systemctl: records; "start" marks the server running, "stop" not; is-active / is-enabled from the state
    "systemctl": r'''#!/usr/bin/env bash
echo "systemctl $*" >> "$FAKE_STATE/calls"
args=" $* "
case "$args" in
  *" show-environment "*) exit 0 ;;
  *" is-active "*) [ -f "$FAKE_STATE/running" ] && { echo active; exit 0; } || { echo inactive; exit 3; } ;;
  *" is-enabled "*) [ -f "$FAKE_STATE/enabled" ] && { echo enabled; exit 0; } || { echo disabled; exit 1; } ;;
  *" enable "*) touch "$FAKE_STATE/enabled" ;;
  *" disable "*) rm -f "$FAKE_STATE/enabled" ;;
  *" start "*) touch "$FAKE_STATE/running" ;;
  *" stop "*) rm -f "$FAKE_STATE/running" ;;
esac
exit 0
''',
    "systemd-run": '#!/usr/bin/env bash\necho "systemd-run $*" >> "$FAKE_STATE/calls"\ntouch "$FAKE_STATE/running"\n',
    "pgrep": '#!/usr/bin/env bash\n[ -f "$FAKE_STATE/running" ]\n',
    "pkill": '#!/usr/bin/env bash\nrm -f "$FAKE_STATE/running"\n',
    "curl": '#!/usr/bin/env bash\n[ -f "$FAKE_STATE/running" ] || exit 7\necho \'{"data":[{"id":"coder","status":{"value":"loaded"}}]}\'\n',
}


class FakeModels(http.server.BaseHTTPRequestHandler):
    """Answers `llm status`'s GET /models, so the tests never read (or need) the real server on 8080."""
    def do_GET(self):
        body = b'{"data":[{"id":"coder","status":{"value":"loaded"}}]}'
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class Service(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeModels)
        threading.Thread(target=cls.fake.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.fake.shutdown()

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="llm-service-")
        self.conf, self.state, self.bin = (os.path.join(self.tmp, d) for d in ("config", "state", "bin"))
        for d in (self.conf, self.state, self.bin):
            os.makedirs(d)
        for name, body in STUBS.items():
            p = os.path.join(self.bin, name)
            with open(p, "w") as f:
                f.write(body)
            os.chmod(p, 0o755)
        self.env = {**os.environ, "XDG_CONFIG_HOME": self.conf, "FAKE_STATE": self.state,
                    "PATH": self.bin + os.pathsep + os.environ["PATH"], "HOME": os.path.join(self.tmp, "home"),
                    "LLM_HOST": "127.0.0.1", "LLM_PORT": str(self.fake.server_address[1])}
        # (after a start, `llm status` reads /models from FakeModels, not from a real server)
        self.unit = os.path.join(self.conf, "systemd", "user", "llm-server.service")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def llm(self, *args, check=True):
        r = subprocess.run(["bash", LLM, *args], env=self.env, capture_output=True, text=True, timeout=60)
        if check:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def calls(self):
        try:
            with open(os.path.join(self.state, "calls")) as f:
                return f.read()
        except OSError:
            return ""

    def read_unit(self):
        with open(self.unit) as f:
            return f.read()

    def test_install_writes_a_valid_unit(self):
        out = self.llm("service", "install").stdout
        self.assertIn("start it with: llm start", out)
        u = self.read_unit()
        self.assertIn(f'ExecStart="{REPO}/bin/llm" serve', u)  # quoted: this repo's path has a space
        for want in ("Restart=on-failure", "MemoryMax=11G", "StartLimitBurst=3", '"LLM_CACHE_RAM=1024"',
                     "WantedBy=default.target"):
            self.assertIn(want, u)
        self.assertEqual(u.count("StartLimit"), 2)
        self.assertLess(u.index("StartLimitBurst"), u.index("[Service]"))  # [Unit] settings, not [Service]
        self.assertNotIn(" enable ", self.calls())  # not at login unless asked
        self.assertNotIn(" start ", self.calls())  # and not started unless it was running
        if shutil.which("systemd-analyze"):
            r = subprocess.run(["systemd-analyze", "--user", "verify", self.unit], capture_output=True, text=True, timeout=60)
            self.assertEqual([l for l in (r.stdout + r.stderr).splitlines() if "llm-server.service" in l], [], r.stderr)

    def test_install_at_login_enables_and_starts(self):
        out = self.llm("service", "install", "--at-login").stdout
        self.assertIn("starts at login", out)
        self.assertIn("systemctl --user enable llm-server", self.calls())
        self.assertIn("systemctl --user start llm-server", self.calls())
        st = self.llm("service", "status").stdout
        self.assertIn("at login: enabled", st)
        self.assertIn("now:      active", st)

    def test_start_uses_the_installed_service(self):
        self.llm("service", "install")
        self.llm("start")
        self.assertIn("systemctl --user start llm-server", self.calls())
        self.assertNotIn("systemd-run", self.calls())
        self.llm("stop")
        self.llm("start", "chat")  # a preset: a one-off server, under another name (llm-server is the service's)
        self.assertIn("--unit=llm-server-oneoff", self.calls())

    def test_start_without_the_service_is_unchanged(self):
        self.llm("start")
        self.assertIn("systemd-run --user --quiet --collect --unit=llm-server ", self.calls())

    def test_install_while_a_one_off_server_runs_restarts_it_as_the_service(self):
        open(os.path.join(self.state, "running"), "w").close()
        out = self.llm("service", "install").stdout
        self.assertIn("stopping the running one-off server", out)
        self.assertIn("systemctl --user start llm-server", self.calls())

    def test_uninstall(self):
        self.llm("service", "install", "--at-login")
        out = self.llm("service", "uninstall").stdout
        self.assertIn("removed the service (it was running", out)
        self.assertFalse(os.path.exists(self.unit))
        self.assertIn("systemctl --user disable llm-server", self.calls())
        self.assertIn("not installed", self.llm("service", "status").stdout)
        self.assertIn("no service installed", self.llm("service", "uninstall").stdout)

    def test_bad_usage(self):
        r = self.llm("service", "frobnicate", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("usage: llm service", r.stderr)


class Preflight(unittest.TestCase):
    """deploy/preflight.sh must notice a broken tool (in a copy of the projects)."""

    def test_a_broken_tool_fails_the_preflight(self):
        tmp = tempfile.mkdtemp(prefix="preflight-")
        try:
            dst = os.path.join(tmp, "projects")
            shutil.copytree(os.path.join(REPO, "projects"), dst,
                            ignore=shutil.ignore_patterns("__pycache__", "eval-results-*", "*.png"))
            with open(os.path.join(dst, "codebase-guide", "codeguide"), "a") as f:
                f.write("\ndef broken(:\n")  # a half-saved edit
            r = subprocess.run(["bash", os.path.join(dst, "mcp-server", "deploy", "preflight.sh")], capture_output=True,
                               text=True, timeout=900)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("preflight FAILED", r.stdout)
            self.assertRegex(r.stdout, r"codebase-guide\s+test_codeguide.py\s+FAILED")
            self.assertIn("✗ codeguide", r.stdout)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
