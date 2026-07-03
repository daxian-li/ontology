#!/usr/bin/env python3
"""PostToolUse hook: rename plan files from random English to Chinese+timestamp."""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

project_dir = os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())

# Determine plan directory
plan_dir = Path(project_dir) / "plan"
if not plan_dir.is_dir():
    sys.exit(0)

# Find newest .md file
md_files = sorted(plan_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
if not md_files:
    sys.exit(0)

newest = md_files[0]

# Skip if already renamed to our convention
if re.match(r'方案_.+_\d{8}_\d{4}', newest.name):
    sys.exit(0)

# Extract title: first H1 or H2 heading
title = ""
try:
    content = newest.read_text(encoding="utf-8")
    for line in content.splitlines():
        m = re.match(r'^##?\s*(.+)', line.strip())
        if m:
            title = m.group(1).strip()
            # Clean: remove markdown links, keep only text
            title = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', title)
            title = re.sub(r'[\\/*?:"<>|]', '', title)
            title = title.strip()[:40]  # max 40 chars
            break
except Exception:
    pass

# Fallback title
if not title:
    title = "计划"

timestamp = datetime.fromtimestamp(newest.stat().st_mtime).strftime("%Y%m%d_%H%M")
new_name = f"方案_{title}_{timestamp}.md"
new_path = newest.with_name(new_name)

newest.rename(new_path)
print(f"[plan-hook] Renamed: {newest.name} → {new_name}")
