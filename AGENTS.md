# galaxuskiller for any coding agent

This repo is an agent skill. To use it with any agent (Codex, Gemini/agy, opencode, Cursor,
Claude Code, ...):

1. Read `skills/galaxuskiller/SKILL.md` and follow it. The paths it mentions are relative to
   `skills/galaxuskiller/`.
2. Run the helper with `python3 skills/galaxuskiller/scripts/gk.py` (Python 3.9+, no dependencies).
3. The deliverable is an HTML report: write `research.json`, then
   `python3 skills/galaxuskiller/scripts/gk.py report research.json --out galaxuskiller-<slug>.html`.

Working on the repo itself: run `./preflight.sh` before committing.
