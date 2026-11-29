#!/usr/bin/env python3
"""Ensure every posted social slug and every current ranking id has a /meme/<slug>/ page.

Social captions often use the candidate id (or the pool slug), while build.py's
canonical explainer lives at the slugified name. After a build, this check
confirms a local page exists at each of those URLs (the canonical explainer or
an alias/redirect page). It does not invent explainers, change ranks, or post.

Usage (from the repo root, after build.py):

  python3 tools/ensure_posted_meme_pages.py
  python3 tools/ensure_posted_meme_pages.py --social-state /workspace/memestand-video/new-entry-social-state.json

Exit 0 if every required slug has meme/<slug>/index.html. Exit 1 and print the
missing slugs otherwise. A published pool item with no page needs a short
explainer in data/meme_pages.json (or its posted slug added to an existing
entry's ids[] if it is the same meme). Then rebuild.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STATE = Path("/workspace/memestand-video/new-entry-social-state.json")
POSTED_KEYS = (
    "posted_new_entries",
    "hourly_fresh_posts",
    "daily_spotlights",
    "prior_posts",
    "manual_repeat_posts",
    "manual_engagement_posts",
)


def _extract_records(obj):
    found = []
    if isinstance(obj, dict):
        if "slug" in obj or "meme" in obj:
            found.append(obj)
        else:
            for value in obj.values():
                found.extend(_extract_records(value))
    elif isinstance(obj, list):
        for value in obj:
            found.extend(_extract_records(value))
    return found


def _is_published(obj):
    status = str(obj.get("status") or "").lower()
    if any(token in status for token in ("published", "sent", "posted")):
        return True
    channels = obj.get("channels")
    if isinstance(channels, dict):
        for channel in channels.values():
            if isinstance(channel, dict) and any(
                token in str(channel.get("status") or "").lower()
                for token in ("published", "sent", "posted")
            ):
                return True
    if obj.get("external_link"):
        return True
    return False


def published_slugs(state_path: Path) -> list[str]:
    if not state_path.exists():
        return []
    data = json.loads(state_path.read_text())
    slugs = []
    seen = set()
    for key in POSTED_KEYS:
        if key not in data:
            continue
        for rec in _extract_records(data[key]):
            if not _is_published(rec):
                continue
            slug = rec.get("slug") or rec.get("meme")
            if not slug or slug in seen:
                continue
            seen.add(slug)
            slugs.append(slug)
    return slugs


def ranking_ids(memes_path: Path) -> list[str]:
    data = json.loads(memes_path.read_text())
    slugs = []
    seen = set()
    for period in ("daily", "weekly", "monthly"):
        for item in data.get(period) or []:
            mid = item.get("id")
            if not mid or mid in seen or item.get("removed"):
                continue
            seen.add(mid)
            slugs.append(mid)
    return slugs


def page_exists(root: Path, slug: str) -> bool:
    return (root / "meme" / slug / "index.html").is_file()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("Usage")[0].strip())
    parser.add_argument(
        "--social-state",
        type=Path,
        default=DEFAULT_STATE,
        help="new-entry-social-state.json (optional; skipped if the file is missing)",
    )
    parser.add_argument("--root", type=Path, default=ROOT, help="memestand repo root")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    needed = []
    seen = set()
    for slug in ranking_ids(root / "data" / "memes.json") + published_slugs(args.social_state):
        if slug in seen:
            continue
        seen.add(slug)
        needed.append(slug)
    missing = [slug for slug in needed if not page_exists(root, slug)]
    if missing:
        print("Missing meme pages for posted or ranked slugs:")
        for slug in missing:
            print(f"  /meme/{slug}/")
        print(
            "Fix: if the meme already has a canonical page, add this slug to that "
            "entry's ids[] in data/meme_pages.json. If it is a posted pool item "
            "with no page, add a short written explainer (do not add it to the "
            "rankings). Then run build.py and re-check."
        )
        return 1
    print(f"ok: {len(needed)} posted or ranked slugs have a local /meme/<slug>/ page")
    return 0


if __name__ == "__main__":
    sys.exit(main())
