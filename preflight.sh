#!/bin/sh
# Checks to run before landing a change on main.
set -e
cd "$(dirname "$0")"
python3 -B -m unittest discover -s tests
python3 -c "import json; [json.load(open(f)) for f in ['skills/galaxuskiller/data/sources.json','skills/galaxuskiller/data/fees.json','app/agents.json','.claude-plugin/plugin.json','.claude-plugin/marketplace.json']]"
if command -v claude >/dev/null 2>&1; then claude plugin validate . >/dev/null && echo "plugin manifest ok"; fi
echo "preflight ok"
