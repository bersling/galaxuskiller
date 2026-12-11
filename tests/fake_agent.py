"""Stand-in for an agent CLI in tests: reads the prompt, writes research.json, prints claude-style stream-json."""
import json
import os
import shutil
import sys
import time

prompt = sys.stdin.read()
assert "galaxuskiller" in prompt and "research.json" in prompt, "unexpected prompt"
fixture = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "research.json")


def emit(ev):
    print(json.dumps(ev), flush=True)


emit({"type": "system", "subtype": "init", "session_id": "fake"})
with open("progress.log", "a") as f:
    f.write("Toppreise: 3 offers\n")
emit({"type": "assistant", "message": {"content": [{"type": "text", "text": "Searching Toppreise."},
                                                    {"type": "tool_use", "name": "Bash", "input": {"command": "python3 gk.py urls x"}}]}})
time.sleep(float(os.environ.get("FAKE_AGENT_SLEEP", "0.3")))
shutil.copy(fixture, "research.json")
emit({"type": "result", "duration_ms": 1200, "is_error": False})
