#!/usr/bin/env python3
"""After an edit: run the guest-gateway tests for hub code, and remind about the
service-worker cache version when a cached app file changed."""
import json, os, re, subprocess, sys

root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
path = (json.load(sys.stdin).get("tool_input") or {}).get("file_path", "")
if not path:
    sys.exit(0)
rel = os.path.relpath(os.path.abspath(path), root).replace(os.sep, "/")

if rel.startswith("hub/") and rel.endswith(".py"):
    run = subprocess.run([sys.executable, "-m", "pytest", "hub/tests", "-q", "--no-header", "-p", "no:cacheprovider"],
                         cwd=root, capture_output=True, text=True)
    if run.returncode != 0:
        print("Guest gateway tests failed after this edit. Fix them before going on.\n"
              + (run.stdout + run.stderr)[-3000:], file=sys.stderr)
        sys.exit(2)
    sys.exit(0)

# Files the service worker keeps on the phone (the SHELL list in sw.js).
try:
    sw = open(os.path.join(root, "sw.js"), encoding="utf-8").read()
except OSError:
    sys.exit(0)
shell = set(re.findall(r"'\./([^']+)'", sw))
if rel in shell:
    cache = re.search(r"const CACHE = '([^']+)'", sw)
    note = (f"{rel} is cached on installed phones by sw.js (cache name {cache.group(1) if cache else 'unknown'}). "
            "Before this change ships, bump the CACHE name in sw.js once so phones pick up the new version.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}}))
