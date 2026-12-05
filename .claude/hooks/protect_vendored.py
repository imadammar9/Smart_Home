#!/usr/bin/env python3
"""Blocks edits to third-party files that are copied in as-is."""
import json, os, sys

VENDORED = {"qrcode.js"}

path = (json.load(sys.stdin).get("tool_input") or {}).get("file_path", "")
if os.path.basename(path) in VENDORED:
    print(f"{os.path.basename(path)} is a third-party library kept unmodified. "
          "Replace the whole file with a new release instead of editing it.", file=sys.stderr)
    sys.exit(2)
