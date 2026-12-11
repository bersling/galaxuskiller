"""End-to-end test of the app server with a fake agent. Run: python3 -m unittest discover -s tests"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class App(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.port = free_port()
        agents = {"fake": {"label": "Fake", "bin": sys.executable,
                           "args": [os.path.join(ROOT, "tests", "fake_agent.py")], "note": "test"}}
        with open(os.path.join(cls.tmp, "agents.json"), "w") as f:
            json.dump(agents, f)
        env = {**os.environ, "GK_HOME": os.path.join(cls.tmp, "runs"), "GK_PORT": str(cls.port),
               "GK_AGENTS_FILE": os.path.join(cls.tmp, "agents.json")}
        cls.srv = subprocess.Popen([sys.executable, os.path.join(ROOT, "app", "server.py"), "serve"], env=env,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                cls.get("/api/agents")
                break
            except OSError:
                time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.srv.terminate()
        cls.srv.wait(5)

    @classmethod
    def req(cls, path, body=None, origin=True):
        host = f"127.0.0.1:{cls.port}"
        headers = {"Host": host}
        if body is not None:
            headers["Content-Type"] = "application/json"
            if origin:
                headers["Origin"] = f"http://{host}"
        r = urllib.request.Request(f"http://{host}{path}", data=None if body is None else json.dumps(body).encode(),
                                   headers=headers)
        with urllib.request.urlopen(r, timeout=5) as resp:
            return resp.status, resp.read()

    @classmethod
    def get(cls, path):
        return json.loads(cls.req(path)[1])

    def test_run_produces_report(self):
        status, body = self.req("/api/runs", {"query": "Test drill", "extras": "battery", "agent": "fake"})
        rid = json.loads(body)["id"]
        for _ in range(100):
            d = self.get(f"/api/runs/{rid}")
            if d["state"]["status"] != "running":
                break
            time.sleep(0.1)
        self.assertEqual(d["state"]["status"], "done", d["state"])
        self.assertTrue(d["report"])
        self.assertIn("Toppreise: 3 offers", d["progress"])
        kinds = [e["k"] for e in d["entries"]]
        self.assertEqual(kinds, ["agent", "tool", "done"])
        html = self.req(f"/runs/{rid}/report.html")[1].decode()
        self.assertIn("less than Galaxus", html)

    def test_post_without_origin_is_refused(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.req("/api/runs", {"query": "x", "agent": "fake"}, origin=False)
        self.assertEqual(cm.exception.code, 403)

    def test_bad_run_id(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.req("/api/runs/..%2f..%2fetc")
        self.assertIn(cm.exception.code, (400, 404))


class Prompt(unittest.TestCase):
    def test_prompt_is_agent_agnostic_and_safe(self):
        import server
        p = server.build_prompt({"query": "Bosch GBH 18V-22", "extras": "battery", "germany": False}, "codex")
        self.assertIn("SKILL.md", p)
        self.assertIn("Germany: off", p)
        self.assertIn("Never buy, bid", p)
        self.assertNotIn("Chrome", p)
        p2 = server.build_prompt({"query": "x", "chrome": True}, "claude")
        self.assertIn("own Chrome", p2)

    def test_command_prompt_placement(self):
        import server
        cmd, stdin = server.build_command("claude", "PROMPT", chrome=True)
        self.assertTrue(stdin)
        self.assertIn("--chrome", cmd)
        cmd, stdin = server.build_command("gemini", "PROMPT", chrome=True)
        self.assertFalse(stdin)
        self.assertIn("PROMPT", cmd)
        self.assertNotIn("--chrome", cmd)


if __name__ == "__main__":
    unittest.main()
