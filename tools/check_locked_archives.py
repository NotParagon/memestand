#!/usr/bin/env python3
"""Abort if a locked archive page differs from its last committed version.

Locked pages are archive/YYYY-MM-DD.html for Pacific days before today.
Pager-only changes are allowed, because the next-day link is added after midnight.
Exit 1 if any other difference is found. Local check only; no CI.
"""
import datetime, re, subprocess, sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
TODAY = datetime.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()
PAGER = re.compile(r'<p class="pager">.*?</p>', re.S)

def strip_pagers(text):
    return PAGER.sub('<p class="pager"></p>', text)

def committed(rel):
    r = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True)
    if r.returncode != 0:
        return None
    return r.stdout.decode("utf-8")

bad = []
checked = 0
for path in sorted((ROOT / "archive").glob("????-??-??.html")):
    if path.stem >= TODAY:
        continue
    rel = f"archive/{path.name}"
    old = committed(rel)
    if old is None:
        continue
    checked += 1
    now = path.read_text()
    if strip_pagers(now) != strip_pagers(old):
        bad.append(rel)

print(f"locked archive pages checked: {checked}")
if bad:
    print("LOCKED ARCHIVE CHANGED:")
    for rel in bad:
        print(" ", rel)
    sys.exit(1)
print("locked archive pages match HEAD (pager-only changes allowed)")
