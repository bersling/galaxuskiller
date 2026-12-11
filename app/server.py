#!/usr/bin/env python3
"""galaxuskiller app: a local GUI that runs the research with a coding-agent CLI.

  python3 app/server.py          start the server if needed and open the app
  python3 app/server.py serve    run the server in the foreground
  python3 app/server.py stop     stop a background server

Standard library only. Listens on 127.0.0.1 only. Runs live in ./runs (or $GK_HOME).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

APP_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(APP_DIR)
SKILL_DIR = os.path.join(ROOT, "skills", "galaxuskiller")
GK = os.path.join(SKILL_DIR, "scripts", "gk.py")
HOME = os.path.abspath(os.environ.get("GK_HOME") or os.path.join(ROOT, "runs"))
PORT = int(os.environ.get("GK_PORT", "8742"))
RUN_ID = re.compile(r"^[0-9]{8}-[0-9]{6}-[a-f0-9]{4}$")

LOCK = threading.RLock()
PROCS: dict = {}
LOG_CACHE: dict = {}


def load_agents() -> dict:
    path = os.environ.get("GK_AGENTS_FILE") or os.path.join(APP_DIR, "agents.json")
    with open(path, encoding="utf-8") as f:
        return {k: v for k, v in json.load(f).items() if not k.startswith("_")}


AGENTS = load_agents()


# ------------------------------------------------------------------ run state


def run_dir(rid: str) -> str:
    if not RUN_ID.match(rid):
        raise ValueError("bad run id")
    return os.path.join(HOME, rid)


def read_state(rid: str) -> dict:
    with open(os.path.join(run_dir(rid), "state.json"), encoding="utf-8") as f:
        return json.load(f)


def write_state(rid: str, state: dict) -> None:
    path = os.path.join(run_dir(rid), "state.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp, path)


def update_state(rid: str, **changes) -> dict:
    with LOCK:
        s = read_state(rid)
        s.update(changes)
        write_state(rid, s)
        return s


def pid_alive(pid) -> bool:
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, TypeError, ValueError):
        return False


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


# ------------------------------------------------------------------ prompt


def onoff(v) -> str:
    return "on" if v else "off"


def build_prompt(req: dict, agent: str) -> str:
    gk = f"python3 {GK}"
    chrome = bool(req.get("chrome")) and "chrome_args" in AGENTS.get(agent, {})
    if chrome:
        browser = (
            "- You have the user's own Chrome (browser extension, with their sessions). Use it for every "
            "site that blocks automated fetches. Follow references/logged-in-browser.md for Ricardo, but do "
            "NOT perform any account action in this run. Open your own tabs and close them when done. Read "
            "pages with page text or short scripts, not screenshots."
        )
    else:
        browser = (
            "- Use whatever web access you have: a browser tool if you have one, otherwise web search and "
            "fetch. Many shops block plain fetches: record that in sources_checked instead of guessing prices."
        )
    extras = (req.get("extras") or "").strip() or "none"
    region = (req.get("region") or "").strip() or "not given (assume Zürich)"
    return f"""You are running the galaxuskiller skill from the galaxuskiller app. No human is watching
this run, so nobody can answer questions.

Read the skill first: {SKILL_DIR}/SKILL.md, and the reference files it points to in that folder.
The helper script is: {gk}

## The request

{req.get('query', '').strip()}

Accessories / extras: {extras}
If the extras ask for suggestions, add up to 3 suggested accessories as optional items, each with a one-line why.

Settings: delivery to Switzerland. Germany: {onoff(req.get('germany'))}. New: {onoff(req.get('new', True))}. Used and auctions: {onoff(req.get('used', True))}. Pickup region: {region}.

## How this run works

- Make sensible assumptions instead of asking, and list them under caveats.
- Your working directory is this run's folder. Write research.json here (schema:
  {SKILL_DIR}/references/research-schema.md), then render the report:
  {gk} report research.json --out report.html
- Whenever you start or finish a step, append one short line to progress.log in this folder, e.g.
  "Toppreise: 5 offers for the bare tool". The app shows this file live.
- Never buy, bid, log in, add favourites, save searches or message sellers. Put such ideas in the verdict.
{browser}
- Done means research.json and report.html exist here. End with one line: the headline and the basket total.
"""


def build_command(agent: str, prompt: str, chrome: bool) -> tuple:
    a = AGENTS[agent]
    args = []
    for x in a["args"]:
        args.append(x.replace("{skill_dir}", SKILL_DIR).replace("{prompt}", prompt))
    if chrome and a.get("chrome_args"):
        args += a["chrome_args"]
    uses_stdin = not any("{prompt}" in x for x in a["args"])
    return [a["bin"]] + args, uses_stdin


# ------------------------------------------------------------------ runs


def start_run(req: dict) -> dict:
    query = (req.get("query") or "").strip()
    if not query:
        raise ValueError("What do you want to buy?")
    agent = req.get("agent") or "claude"
    if agent not in AGENTS:
        raise ValueError(f"unknown agent {agent}")
    if not shutil.which(AGENTS[agent]["bin"]):
        raise ValueError(f"{AGENTS[agent]['bin']} is not installed")
    rid = dt.datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
    d = run_dir(rid)
    os.makedirs(d)
    chrome = bool(req.get("chrome")) and "chrome_args" in AGENTS[agent]
    prompt = build_prompt(req, agent)
    with open(os.path.join(d, "request.json"), "w", encoding="utf-8") as f:
        json.dump(req, f, indent=2, ensure_ascii=False)
    with open(os.path.join(d, "prompt.md"), "w", encoding="utf-8") as f:
        f.write(prompt)
    cmd, uses_stdin = build_command(agent, prompt, chrome)
    env = {**os.environ, **AGENTS[agent].get("env", {})}
    out = open(os.path.join(d, "agent.log"), "ab")
    err = open(os.path.join(d, "agent.err"), "ab")
    stdin = open(os.path.join(d, "prompt.md"), "rb") if uses_stdin else subprocess.DEVNULL
    proc = subprocess.Popen(cmd, cwd=d, stdin=stdin, stdout=out, stderr=err, env=env, start_new_session=True)
    for fh in (out, err) + ((stdin,) if uses_stdin else ()):
        fh.close()
    title = query if len(query) <= 90 else query[:87] + "..."
    state = {"id": rid, "title": title, "agent": agent, "chrome": chrome, "status": "running",
             "pid": proc.pid, "started": now(), "ended": None, "exit": None}
    write_state(rid, state)
    with LOCK:
        PROCS[rid] = proc
    threading.Thread(target=watch, args=(rid, proc), daemon=True).start()
    return state


def watch(rid: str, proc) -> None:
    code = proc.wait()
    finish(rid, code)


def watch_pid(rid: str, pid: int) -> None:
    while pid_alive(pid):
        time.sleep(5)
    finish(rid, None)


def finish(rid: str, code) -> None:
    d = run_dir(rid)
    research, report = os.path.join(d, "research.json"), os.path.join(d, "report.html")
    note = ""
    if os.path.exists(research) and (not os.path.exists(report) or os.path.getmtime(report) < os.path.getmtime(research)):
        r = subprocess.run([sys.executable, GK, "report", research, "--out", report],
                           cwd=d, capture_output=True, text=True, timeout=120)
        if r.returncode:
            note = "report rendering failed: " + (r.stderr.strip().splitlines() or ["?"])[-1]
    with LOCK:
        PROCS.pop(rid, None)
        s = read_state(rid)
        if s.get("status") == "cancelled":
            status = "cancelled"
        else:
            status = "done" if os.path.exists(report) else "failed"
        if status == "failed" and not note:
            note = err_tail(rid)
        title = s.get("title")
        try:
            with open(research, encoding="utf-8") as f:
                title = (json.load(f).get("query") or title)[:120]
        except (OSError, ValueError, AttributeError):
            pass
        update_state(rid, status=status, ended=now(), exit=code, note=note or None, title=title)


def err_tail(rid: str) -> str:
    try:
        with open(os.path.join(run_dir(rid), "agent.err"), encoding="utf-8", errors="replace") as f:
            lines = [x.strip() for x in f.read().splitlines() if x.strip()]
        return " / ".join(lines[-3:])[:400] or "the agent ended without writing report.html"
    except OSError:
        return "the agent ended without writing report.html"


def cancel_run(rid: str) -> dict:
    s = read_state(rid)
    if s.get("status") != "running":
        raise ValueError("run is not running")
    update_state(rid, status="cancelled")
    pid = s.get("pid")
    try:
        os.killpg(pid, signal.SIGTERM)
        for _ in range(50):
            if not pid_alive(pid):
                break
            time.sleep(0.1)
        else:
            os.killpg(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    if rid not in PROCS:
        finish(rid, None)
    return read_state(rid)


def list_runs() -> list:
    out = []
    if not os.path.isdir(HOME):
        return out
    for name in sorted(os.listdir(HOME), reverse=True):
        if RUN_ID.match(name) and os.path.exists(os.path.join(HOME, name, "state.json")):
            try:
                out.append(read_state(name))
            except (OSError, json.JSONDecodeError):
                continue
    return out


def reattach() -> None:
    for s in list_runs():
        if s.get("status") == "running":
            if pid_alive(s.get("pid")):
                threading.Thread(target=watch_pid, args=(s["id"], s["pid"]), daemon=True).start()
            else:
                finish(s["id"], None)


# ------------------------------------------------------------------ agent log -> entries


def tool_line(block: dict) -> str:
    name = block.get("name", "tool")
    inp = block.get("input") or {}
    short = name.replace("mcp__claude-in-chrome__", "browser:").replace("mcp__", "")
    for k in ("url", "command", "query", "file_path", "pattern", "text", "description"):
        if isinstance(inp.get(k), str) and inp[k].strip():
            return f"{short}: {inp[k].strip().splitlines()[0][:140]}"
    return short


def parse_event(line: str) -> list:
    line = line.strip()
    if not line:
        return []
    try:
        ev = json.loads(line)
    except json.JSONDecodeError:
        return [{"k": "text", "t": line[:400]}]
    if not isinstance(ev, dict):
        return []
    t = ev.get("type")
    if t == "assistant" and not ev.get("parent_tool_use_id"):  # claude stream-json
        out = []
        for b in (ev.get("message") or {}).get("content") or []:
            if b.get("type") == "text" and b.get("text", "").strip():
                out.append({"k": "agent", "t": b["text"].strip()[:1500]})
            elif b.get("type") == "tool_use":
                out.append({"k": "tool", "t": tool_line(b)})
        return out
    if t == "result":
        secs = (ev.get("duration_ms") or 0) / 1000
        return [{"k": "done", "t": f"agent finished after {secs / 60:.1f} min" + (" with an error" if ev.get("is_error") else "")}]
    item = ev.get("item") or {}
    if t == "item.completed" and isinstance(item, dict):  # codex --json
        if item.get("type") == "agent_message":
            return [{"k": "agent", "t": str(item.get("text", ""))[:1500]}]
        if item.get("type") == "command_execution":
            return [{"k": "tool", "t": "$ " + str(item.get("command", ""))[:140]}]
        if item.get("type") == "web_search":
            return [{"k": "tool", "t": "search: " + str(item.get("query", ""))[:140]}]
    return []


def log_entries(rid: str) -> list:
    path = os.path.join(run_dir(rid), "agent.log")
    if not os.path.exists(path):
        return []
    with LOCK:
        off, entries = LOG_CACHE.get(rid, (0, []))
        size = os.path.getsize(path)
        if size < off:
            off, entries = 0, []
        if size > off:
            with open(path, "rb") as f:
                f.seek(off)
                chunk = f.read()
            end = chunk.rfind(b"\n")
            if end >= 0:
                for raw in chunk[: end + 1].decode("utf-8", errors="replace").splitlines():
                    entries.extend(parse_event(raw))
                off += end + 1
        LOG_CACHE[rid] = (off, entries)
        return entries


def run_detail(rid: str, since: int) -> dict:
    d = run_dir(rid)
    state = read_state(rid)
    progress = []
    p = os.path.join(d, "progress.log")
    if os.path.exists(p):
        with open(p, encoding="utf-8", errors="replace") as f:
            progress = [x.rstrip() for x in f.read().splitlines() if x.strip()][-200:]
    entries = log_entries(rid)
    return {"state": state, "progress": progress, "entries": entries[since:], "n": len(entries),
            "report": os.path.exists(os.path.join(d, "report.html"))}


# ------------------------------------------------------------------ http


class Handler(BaseHTTPRequestHandler):
    server_version = "galaxuskiller"

    def log_message(self, fmt, *args):  # keep the console quiet
        pass

    def host_ok(self) -> bool:
        return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def send(self, code: int, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_file(self, path: str, ctype: str):
        if not os.path.isfile(path):
            return self.send(404, {"error": "not found"})
        with open(path, "rb") as f:
            self.send(200, f.read(), ctype)

    def do_GET(self):
        if not self.host_ok():
            return self.send(403, {"error": "bad host"})
        path, _, qs = self.path.partition("?")
        params = dict(p.split("=", 1) for p in qs.split("&") if "=" in p)
        try:
            if path in ("/", "/index.html"):
                return self.send_file(os.path.join(APP_DIR, "index.html"), "text/html; charset=utf-8")
            if path == "/api/agents":
                return self.send(200, [{"id": k, "label": v["label"], "installed": bool(shutil.which(v["bin"])),
                                        "chrome": "chrome_args" in v, "unsafe": bool(v.get("unsafe")),
                                        "note": v.get("note", "")} for k, v in AGENTS.items()])
            if path == "/api/runs":
                return self.send(200, list_runs())
            m = re.match(r"^/api/runs/([\w-]+)$", path)
            if m:
                return self.send(200, run_detail(m.group(1), int(params.get("since", "0") or 0)))
            m = re.match(r"^/runs/([\w-]+)/(report\.html|research\.json|prompt\.md)$", path)
            if m:
                ctype = {"html": "text/html; charset=utf-8", "json": "application/json; charset=utf-8"}.get(
                    m.group(2).rsplit(".", 1)[1], "text/plain; charset=utf-8")
                return self.send_file(os.path.join(run_dir(m.group(1)), m.group(2)), ctype)
            return self.send(404, {"error": "not found"})
        except (ValueError, FileNotFoundError) as e:
            return self.send(400, {"error": str(e)})

    def do_POST(self):
        if not self.host_ok():
            return self.send(403, {"error": "bad host"})
        if self.headers.get("Origin") != f"http://{self.headers.get('Host')}" or \
                not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self.send(403, {"error": "bad origin"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
            if self.path == "/api/runs":
                return self.send(200, start_run(body))
            m = re.match(r"^/api/runs/([\w-]+)/cancel$", self.path)
            if m:
                return self.send(200, cancel_run(m.group(1)))
            return self.send(404, {"error": "not found"})
        except (ValueError, FileNotFoundError, json.JSONDecodeError) as e:
            return self.send(400, {"error": str(e)})


def serve() -> None:
    os.makedirs(HOME, exist_ok=True)
    reattach()
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"galaxuskiller app on http://127.0.0.1:{PORT}  (runs in {HOME})", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


def up() -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/agents", timeout=1) as r:
            return r.status == 200
    except OSError:
        return False


def open_app() -> None:
    url = f"http://127.0.0.1:{PORT}/"
    if not up():
        os.makedirs(HOME, exist_ok=True)
        log = open(os.path.join(HOME, "server.log"), "ab")
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "serve"], stdout=log, stderr=log,
                             stdin=subprocess.DEVNULL, start_new_session=True)
        with open(os.path.join(HOME, "server.pid"), "w") as f:
            f.write(str(p.pid))
        for _ in range(50):
            if up():
                break
            time.sleep(0.1)
        else:
            sys.exit(f"server did not start, see {HOME}/server.log")
    print(url)
    webbrowser.open(url)


def stop() -> None:
    try:
        with open(os.path.join(HOME, "server.pid")) as f:
            os.kill(int(f.read().strip()), signal.SIGTERM)
        print("stopped")
    except (OSError, ValueError):
        print("no background server found")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "open"
    {"open": open_app, "serve": serve, "stop": stop}.get(cmd, lambda: sys.exit(__doc__))()
