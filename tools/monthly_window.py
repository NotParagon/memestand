#!/usr/bin/env python3
"""Keep the monthly list to memes from the current calendar month (Pacific time).

Roger, Dec 9 2026: the monthly page shows the calendar month only (December = Dec 1 to today),
not a rolling last 30 days. It resets on the 1st of each month.

History: the monthly list was built from a hand-kept `monthly` tag in data/candidates.json and
nothing aged it out, so by Dec 8 2026 it still held October memes. On Dec 8 a 30-day window was
added (commit ef161a5); on Dec 9 Roger chose the calendar month instead.

apply() recomputes the monthly list from recorded data only:
  in month = the candidate's first_seen, or a day it was on a daily top 10 (data/archive/*.json,
             plus today's live daily list), falls between the 1st of the current Pacific month
             and today (inclusive)
  listed   = it has at least one period tag, or it lost its last tag only to a logged age-out note
             ("'weekly'/'monthly' removed (no evidence of activity ...)")
  a candidate with no period tag and no age-out note was taken off every list on purpose
  (mod-removed post, broadcast footage, safety) and stays off.
Being on today's weekly list does not qualify a meme by itself.
Eligible = in month and listed and not excluded by tools/legal.py. The top 10 by the unchanged
score (ties keep candidate order, as in rank.py) becomes data/memes.json "monthly". If fewer than
10 qualify, the list is shorter; it is never padded with older memes.
Rows are copied from the candidate the same way rank.py builds them. Existing rows keep their
stored image. Scores, titles and credits are never changed.
"""
import copy, datetime, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import rank  # noqa: E402
from legal import load_blocklist, blocked_by, exclusion_reason  # noqa: E402
from stamp import pacific_now  # noqa: E402

DATA = ROOT / "data"
AGE_OUT_NOTE = re.compile(r"'(weekly|monthly)' removed \(no evidence of activity")


def _load(path):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except Exception:
        return None


def daily_days_by_id(live=None):
    days = {}
    for f in sorted((DATA / "archive").glob("????-??-??.json")):
        d = _load(f)
        if not d:
            continue
        for m in d.get("daily", []):
            days.setdefault(m.get("id"), set()).add(f.stem)
    if live:
        stamp = str(live.get("updated") or "")[:10]
        if re.match(r"\d{4}-\d{2}-\d{2}$", stamp):
            for m in live.get("daily", []):
                days.setdefault(m.get("id"), set()).add(stamp)
    return days


def month_start(today):
    """First day of today's Pacific calendar month."""
    return today.replace(day=1).isoformat()


def monthly_pool(today=None, live=None):
    """Ranked eligible candidates for the monthly list (best first), current calendar month only."""
    today = today or pacific_now().date()
    start, end = month_start(today), today.isoformat()
    doc = _load(DATA / "candidates.json") or {"candidates": []}
    blocks = load_blocklist()
    daily_days = daily_days_by_id(live)
    pool = []
    for pos, c in enumerate(doc.get("candidates", [])):
        if blocked_by(c, blocks) or exclusion_reason(c):
            continue
        periods = set(c.get("periods") or [])
        fs = str(c.get("first_seen") or "")[:10]
        in_month = (start <= fs <= end) or any(start <= d <= end for d in daily_days.get(c["id"], set()))
        listed = bool(periods) or bool(AGE_OUT_NOTE.search(c.get("notes") or ""))
        if in_month and listed:
            pool.append((pos, c))
    pool.sort(key=lambda pc: (-rank.score(pc[1].get("ev", {})), pc[0]))
    return [c for _, c in pool[:10]]


def _row_from_candidate(c, rank_no, authors, old_rows):
    old = old_rows.get(c["id"])
    if old is not None and (old.get("image") or old.get("image_url") or old.get("removed")):
        row = copy.deepcopy(old)
        row["rank"] = rank_no
        row["score"] = rank.score(c.get("ev", {}))
        return row
    pol = c.get("image_policy", "local")
    raw_img = c.get("image_url")
    img_url = rank.accepted_url(raw_img, "image_url", c["id"]) if isinstance(raw_img, str) else ""
    local = None
    if pol == "local" and (rank.IMG / f"{c['id']}.jpg").exists():
        local = f"images/{c['id']}.jpg"
    ext = img_url if pol == "hotlink" and img_url else None
    local = rank.post_card_image(c, local, ext)
    row = {"rank": rank_no, "id": c["id"], "title": c["title"], "image": local, "image_url": ext,
           **({"image_kind": "post_card"} if local and local.startswith("images/post-cards/") else {}),
           "card_text": c.get("card_text"), "source_url": rank.accepted_url(c["source_url"], "source_url", c["id"]),
           "source_name": c["source_name"],
           "credit": rank.default_credit(c, authors),
           "also": rank.accepted_also(c.get("also") or [], c["id"]),
           "first_seen": c["first_seen"], "score": rank.score(c.get("ev", {})), "sources": rank.sources(c.get("ev", {})),
           "notes": c.get("notes", "")}
    for k in ("name", "explainer", "origin", "kym_url"):
        if not c.get(k):
            continue
        if k == "kym_url":
            ok = rank.accepted_url(c[k], "kym_url", c["id"])
            if ok:
                row[k] = ok
            continue
        row[k] = c[k]
    return row


def compute(live, today=None):
    """Return the monthly rows for the given live memes.json dict."""
    pool = monthly_pool(today=today, live=live)
    old_rows = {m.get("id"): m for m in live.get("monthly", [])}
    # rows that are no longer on the live monthly list can be copied from any archive snapshot
    if any(c["id"] not in old_rows for c in pool):
        for f in sorted((DATA / "archive").glob("????-??-??.json"), reverse=True):
            d = _load(f) or {}
            for p in ("monthly", "weekly", "daily"):
                for m in d.get(p, []):
                    old_rows.setdefault(m.get("id"), m)
    authors = rank.reddit_authors()
    return [_row_from_candidate(c, i, authors, old_rows) for i, c in enumerate(pool, 1)]


def apply(path=None, today=None, write=True):
    """Recompute data/memes.json "monthly" in place. Returns True if it changed."""
    path = pathlib.Path(path) if path else DATA / "memes.json"
    raw = path.read_text()
    live = json.loads(raw)
    rows = compute(live, today=today)
    # An empty result is written too (a new month can start with no qualifying meme yet).
    if [r.get("id") for r in rows] == [m.get("id") for m in live.get("monthly", [])] and \
            [r.get("score") for r in rows] == [m.get("score") for m in live.get("monthly", [])]:
        return False
    live["monthly"] = rows
    indent = 2
    m = re.search(r"\n(\s+)\"", raw)
    if m and len(m.group(1)) <= 4:
        indent = len(m.group(1))
    if write:
        path.write_text(json.dumps(live, indent=indent, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    return True


if __name__ == "__main__":
    changed = apply()
    live = _load(DATA / "memes.json")
    print("monthly list", "updated" if changed else "unchanged")
    for r in live.get("monthly", []):
        print(f"  {r['rank']:>2}. {r['score']:5.1f}  {r['title'][:70]}")
