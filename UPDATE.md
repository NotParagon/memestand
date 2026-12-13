# MemeStand.com: refresh and deploy runbook

Static site. Plain HTML/CSS; JavaScript is the Cloudflare Web Analytics beacon plus a tiny first-party inline script that shows a relative "Updated … ago" stamp (see build.py). Everything is generated from JSON.

> **Chart viewer (charts.css / charts.js):** the homepage and the three live chart pages (/top-memes-today/, /trending-memes-this-week/, /best-memes-this-month/) also load the root files `charts.css` and `charts.js` through build.py's `chart_page()` hook, with a `?v=<content hash>` so browsers and Cloudflare never serve a stale copy. They are progressive enhancement only: the static HTML (lead, ranks, headlines, credits, links) is the no-JavaScript fallback, so archives and meme pages never load them. Keep both files committed at the repo root. The script folds the homepage lead into the #1 feature only when the lead is the daily #1; on days the no-repeat lead rule picks another meme, the lead block stays. Images use `object-fit: contain` everywhere (never cropped). Saves and "changes since your last visit" live only in the visitor's localStorage (disclosed on /privacy.html).

> **No layout shift:** every `<img>` must always have explicit `width`/`height` (build.py's `wh_attrs()` reads them from the file with PIL) and a CSS `aspect-ratio` (the wrapping `a.shot` also gets `--w`/`--h` and the same ratio). That reserved box must honor the `max-height` cap from the first paint, so a wide `width:100%` thumb cannot overshoot and then snap down when the file loads (CLS).

> **Theming (light/dark):** all colors in build.py's `CSS` are CSS custom properties (`--bg`, `--fg`, `--red`, `--link`...) defined in `:root`, with dark values via `prefers-color-scheme` and `[data-theme=dark|light]` overrides. Use the variables for any new color, never hex literals. The header toggle (`THEME_TOGGLE`, fixed 34px, absolutely positioned) saves the choice in localStorage; `THEME_HEAD` applies it before paint.

> **Keep the analytics snippet.** Every HTML page carries the Cloudflare Web Analytics beacon just before `</body>`
> (`CF_ANALYTICS` in build.py, added by `footer()`). It is cookieless, aggregate-only, and disclosed on /privacy.html.
> Don't remove it, don't duplicate it, and any new page template must end with `footer()` so it gets the snippet.
> Check after each build: every page `*.html` must contain it exactly once
> (`rg -c 'static.cloudflareinsights.com/beacon.min.js' --glob '*.html' --glob '!raw/**' --glob '!google327e53c932d0bf40.html'`). The token is a public beacon token.
> `google327e53c932d0bf40.html` is the Google Search Console URL-prefix file, not a page. Leave it as the exact one-line token. Do not add the beacon.
> If you change what analytics or scripts the site uses, update the privacy text in `build_privacy()` and `PRIVACY_UPDATED` first.

```
memestand/
  build.py                   data/memes.json -> the whole site (all HTML + feed/sitemap/robots/llms.txt)
  index.html                 generated homepage, don't hand-edit
  top-memes-today/ trending-memes-this-week/ best-memes-this-month/   generated single-list pages
    Homepage, footer, and the period switcher show Today and This Month only.
    /trending-memes-this-week/ is still generated every build. Do not delete it or redirect it.
    A real local or hotlinked image is the meme on the page. A post with no image stays a single text card of its own words, unless data/post_cards.json lists an owner-approved post card for that slug. Do not draw a fake screenshot. The headline is not repeated under the picture or the text card.
    Live list pages (the homepage, /top-memes-today/, /trending-memes-this-week/, and /best-memes-this-month/) are a short card only. The homepage lead, above the lists, is image-first and uncropped: a small "TODAY'S LEAD MEME" label, the headline, then one credit line "via <handle> on <Platform>" whose handle links to the credited post. The picture and the headline link to /meme/<slug>/. Do not put a description, source chips, a fair-use line, or rank notes on that lead. A ranked card keeps the hanging red rank and the title-case headline above the picture (a quotation that is already mixed case is not recased), then the picture, then that same one-line credit. The title and the picture link to /meme/<slug>/. Do not put the explainer sentence, the per-card "© its owner" line, a separate "View credited post" or "View original" button, the other source chips, or "Sources & details" on those lists. A text-only card and a removed row keep the rank and headline together and do not leave an empty image gap. The lead has no hanging rank. build.py renders this lead on every run from data/lead_history.json.
    Dated archive pages still render the full bands: the credit with the fair-use line, the other source links, and "Sources & details" with that day's counts. Daily rank-movement notes stay on that archive report, not on the live lists. "View original", "View credited post", and "Know Your Meme explainer" keep those exact labels on the explainer page and on archive pages. The explainer page keeps the description, the other source links, Sources & details, and the per-item fair-use note. The footer carries one short site-wide fair-use note. Do not move the AI-generated disclosure or the unconfirmed-creator note into that disclosure.
  archive/YYYY-MM-DD.html    generated "Daily Meme Report" for each day; archive/index.html lists them
  about.html                 generated about + ranking-method page
  feed.xml sitemap.xml robots.txt llms.txt   generated each build
  favicon.ico favicon.svg apple-touch-icon.png og-default.png   static icons (tools/make_icons.py, one-time)
  CNAME .nojekyll            GitHub Pages config, keep
  google327e53c932d0bf40.html   Google Search Console URL-prefix verification for memestand.com. build.py rewrites this exact one-line file on every run (no HTML wrapper, no analytics beacon, not in the sitemap). Do not delete it; Google re-checks the URL.
  data/candidates.json       research notes: every candidate meme + its evidence
  data/memes.json            generated by tools/rank.py: the three ranked Top-10 lists
  data/archive/YYYY-MM-DD.json   build.py's per-day snapshot of memes.json (source of the archive pages); COMMIT, never delete
  data/lead_history.json     date -> slug of each day's lead headline (see "Lead headline"); written by build.py; COMMIT, never delete
  images/                    local thumbnails (<= 400px everywhere, EXIF/metadata stripped), named <id>.jpg
  images/post-cards/         owner-approved attributed post cards (see "Post cards" below). Not shrunk to 400px.
  data/post_cards.json       slug -> images/post-cards/<slug>.jpg. The durable list hourly builds keep using.
  data/blocklist.json        takedown/DMCA blocklist (see "Legal rules"); never delete entries
  tools/legal.py             blocklist matching, content exclusions, headline-neutrality check, credit lines
  terms.html privacy.html dmca.html   generated legal pages (text + LEGAL settings live in build.py)
  tools/fetch_reddit.py      pulls Reddit top-of-period RSS feeds into raw/
  tools/fetch_youtube.py     YouTube search (sorted by views) + watch-page view counts into raw/youtube*.json
  tools/fetch_social.py      public TikTok / Instagram (/ YouTube) post counts into raw/social.json; --kym SLUG reads every post a KYM entry embeds
  tools/rank.py              scores candidates, picks the top 10 per period, downloads thumbnails
  tools/stamp.py             sets data/memes.json "updated" to the real America/Los_Angeles time (light hourly runs)
  tools/ensure_posted_meme_pages.py  after build.py: every current ranking id and every posted social slug must have a local /meme/<slug>/ page (canonical or alias). Optional --pool also checks every ready or posted daily-pool item. Does not change ranks.
  tools/rank_history.py      daily top-10 notes (New today, First time, movement, days at #1) from archive files + meme slug
  raw/                       scratch research data (Reddit RSS, KYM metadata); not deployed
  preview.png                screenshot of the current build
```

## Daily refresh (HOURLY 6 AM-9 PM PT since Nov 4, 2026; keep each run well under an hour)

> Cadence (hourly 6 AM–9 PM PT since Nov 4, 2026): the routine runs every hour on the hour. 6 AM is the full refresh, 9 PM locks the day's archive, and every other hour is a light intraday re-rank under the same intraday rules. Hourly runs always rebuild and push so the 'Updated' stamp stays fresh (the header shows 'Updated X ago'; the about page and llms.txt say hourly 6 AM-9 PM PT). Mind the X read budget: light re-checks hourly, deep discovery at 6 AM. This repository does not schedule that cadence and does not publish social posts. Social clips are a separate routine; see "Social posts" below.

Site content refreshes on a fixed Pacific-time cadence so the home page and rankings stay current
through the day. Agents (or a human) should run this checklist at about:

| PT clock | Role |
|----------|------|
| **6:00 AM** | **Main daily refresh.** Full evidence gather, rewrite `candidates.json` `as_of` for today, rank + build, fill new meme-page explainers, deploy. |
| **9:00 AM** | Intraday re-rank. Pull fresh evidence; update metrics / add anything that clearly took off since 6 AM; age out as needed. Deploy only if the ranked lists or lead meaningfully change (no no-op commits). |
| **12:00 PM (noon)** | Intraday re-rank. Same rules. |
| **3:00 PM** | Intraday re-rank. Same rules. |
| **6:00 PM** | Intraday re-rank. Same rules. |
| **9:00 PM** | **Final lock for the day.** Re-rank once more, then leave today's `data/archive/YYYY-MM-DD.json` and `archive/YYYY-MM-DD.html` as the official end-of-day top 10. Do not rewrite that day's archive snapshot after 9 PM. |

Each run should finish within ~15 minutes of the hour above when practical. The header "Updated … ago" stamp
comes from the build timestamp in the visitor's browser (see build.py).

### Light hourly stamp (`python3 tools/stamp.py`)

A light hour does not re-rank. It still moves `data/memes.json` `"updated"` so the header "Updated … ago" line and today's archive stay current, then rebuilds. Do not type that time by hand, and do not glue a hard-coded `-08:00` onto the UTC wall clock (`date` in a container with `TZ=UTC` does this). That records a Pacific offset on the UTC clock, so 3:13 AM PT is stored as `11:13-08:00`. The stamp is then hours in the future, and the 4 AM and 5 AM runs will not overwrite today's archive, because a newer real time looks older.

```bash
python3 tools/stamp.py    # sets "updated" to the current America/Los_Angeles time
python3 build.py          # rebuilds the site and today's archive snapshot
```

`tools/stamp.py` and `tools/rank.py` both take a timezone-aware UTC now and convert it with `America/Los_Angeles` (PST `-08:00` or PDT `-07:00`, whichever is in effect). `build.py` checks `"updated"` before it picks the archive day. If the value does not parse as a timezone-aware timestamp, or it is more than 10 minutes ahead of the real current time, the build replaces it with the real Pacific time, prints a `! WARNING`, and writes that value back to `data/memes.json`. Today's `data/archive/YYYY-MM-DD.json` keeps updating through that Pacific day whenever the corrected stamp is later (a future stamp already on today's file does not block this). The next Pacific day leaves the file locked. A full re-rank (`python3 tools/rank.py`) sets the same stamp itself; do not also hand-edit it.

### Social posts (not in this repo)

Do not add a scheduler, a posting client, or social-card rendering to this repository. Refreshing the site does not publish anything, and it does not wait on a countdown rank or a locked morning top 5.

Posting is a separate routine on the operator's machine (its templates are not part of this repo). It now does two things:

- **New-entry singles**, about hourly from 6:30 AM to 9:30 PM Pacific. Only a meme's first entry into the daily top 10, with cross-day dedupe so the same meme is not posted again. The picture is on screen at the first frame, with the static red-M label and site name. No logo intro, no white intro, no end card, and no sung or spoken sting: render that still with the no-jingle option so the mix is the quiet instrumental bed alone.
- **One nightly recap**, resumed around 8 PM Pacific, in addition to those singles. This is not the old countdown. There is no white frame and no logo intro; the first meme (the visual #5) is on screen at the first frame, with its rank badge. The original bed and the sung Meme-Stand jingle play over that first meme, and the voice starts after the jingle. The voice delivers the description and the joke only. It does not say "number five" or any other rank, because the number is already in the picture. The end card stays. Build it with the meme-first option, from the latest verified daily top 5 at recap time, not from a deprecated 6 AM locked list.

The noon and 6 PM countdown clips are not part of this routine. Leaving the no-jingle and meme-first options off keeps the older template defaults for anything still rendered that way.

**Intraday rules (9 AM / noon / 3 PM / 6 PM / 9 PM):**
- Re-check all six sources (X, TikTok, Instagram, Reddit, YouTube, KYM); refresh `ev` numbers; add only memes with **new verified evidence**.
- Keep `as_of` as today's date. Lead rotation still applies (`data/lead_history.json`); prefer not to churn the lead mid-day unless a clearly bigger new meme takes the daily #1 and passes the 7-day lead rule.
- Skip the git commit if nothing meaningful changed vs the currently published site.
- Never invent memes, numbers, or URLs. NSFW / legal rules still apply.

**Full checklist (every run; 6 AM is the heaviest):**
1. **Gather evidence** (all free and anonymous; no API keys, no logins):
   - **X**, via Grok Bot's built-in public X reads (`x` namespace):
     - `search_news` with "meme" / "viral meme" / "memes trend" (max_age_hours 24 / 168 / 720). These are the X trending stories about memes.
     - `search_posts_all` (sort_order=relevancy, last 24h) for each story's key phrase. Record the best post's `like_count` / `impression_count`.
     - Re-check the existing posts with `get_posts_by_ids` to confirm they still exist and to refresh their numbers.
   - **Reddit**: `python3 tools/fetch_reddit.py --force`
     - Pulls r/memes and r/dankmemes top-of-day, week, and month RSS into `raw/` and `raw/reddit.json`.
     - It auto-backs off on 429s, so a full run takes about 3 minutes.
   - **Know Your Meme**:
     - Fetch with curl and a browser User-Agent (WebFetch returns empty pages):
       - `https://knowyourmeme.com/` ("Popular right now", "Top Entries This Month")
       - the latest "Weekly Meme Roundup" editorial
       - the monthly "Meme of the Month" poll
     - From each entry page, take:
       - `og:image` (thumbnail)
       - `article:published_time` (first_seen)
       - page views: `<dd class='views' title='N Views'>`
       - the view and like counts the entry cites
   - **YouTube** (works directly; anonymous; verified on this box Nov 4, 2026):
     - `python3 tools/fetch_youtube.py` searches "meme", "memes", "meme trend", "viral meme", "#shorts meme" for uploads from
       today and this week, sorted by views, into `raw/youtube.json`. Look for a phrase that also shows up on KYM / X / Reddit.
     - `python3 tools/fetch_youtube.py --query "frutiger aero yams"` checks one candidate's phrase (this-week filter, by views).
     - `python3 tools/fetch_youtube.py --video VIDEO_ID` re-reads one video's exact views, title, channel and upload date
       (into `raw/youtube_lookup.json`). Only use a video that is clearly *about this meme* (title/description match), never a
       generic compilation. Under 10,000 views it doesn't score.
   - **TikTok** (individual posts only):
     - TikTok has no open trending list. The Creative Center (`ads.tiktok.com/business/creativecenter/...`) is a JS shell and its
       API answers `40101` (login required) from this box; don't spend time on it.
     - What works: `python3 tools/fetch_social.py --kym SLUG` reads every TikTok/Instagram/YouTube post a KYM entry embeds
       (views, likes, author, date from the page's `__UNIVERSAL_DATA_FOR_REHYDRATION__` JSON), or pass post URLs directly:
       `python3 tools/fetch_social.py https://www.tiktok.com/@user/video/ID`. "no itemStruct" = removed/private; skip it.
     - Check the KYM context of each embed: some are background (e.g. the aesthetic a meme riffs on), not the meme itself.
       Record the largest post that *is* the meme. If KYM cites a bigger count for a post we can't read, use it with
       `"via": "KYM-cited count"` and keep the biggest directly-read post as `largest_post_read`.
   - **Instagram** (indirect; likes only):
     - Logged-out Instagram pages hide plays. `fetch_social.py` fetches reels/posts with the `facebookexternalhit/1.1` User-Agent and
       parses `og:description` ("70K likes, 164 comments - user on November 2, 2026"). Likes are the signal (no plays).
     - Find posts the same way as TikTok: the KYM embeds (`--kym SLUG`), or a post URL cited on X/Reddit.
   - All three write raw files only; copy the numbers you use into `candidates.json` (see the `ev` schema below) with `checked` = today.
2. **Edit `data/candidates.json`**:
   - Add new memes and update the numbers on existing ones.
   - Set `periods` to the lists each meme qualifies for:
     - `daily`: trending on evidence from the last ~24-36h, ranked by that window's momentum (not leftover multi-day totals). A meme first posted yesterday that exploded today qualifies. Older hits without a new wave inside the window come off `daily` and stay `weekly`/`monthly`. If fewer than 10 qualify, publish the shorter list; never pad (Roger, Nov 9 2026).
     - `weekly`: active in the last 7 days
     - `monthly`: from the current calendar month, Pacific time (Roger, Dec 9 2026). `build.py` recomputes it on every build via `tools/monthly_window.py`: a meme qualifies if its `first_seen` or a day it was on a daily top 10 falls between the 1st of the month and today, and it was not taken off every list on purpose. Being on the weekly list alone does not qualify it. Top 10 by the unchanged score; shorter if fewer qualify, never padded.
   - Remove memes that have aged out of every window.
   - Every candidate must have a real, opened source URL. Never invent memes, numbers, or links.
   - Per-source evidence lives in `ev` (all optional; only what you actually read):
     - `ev.x`: `{url, views, likes, checked, via}` (legacy `peak_views` / `peak_likes` are still read as X)
     - `ev.tiktok`: `{url, views, likes, author, posted, checked, via}` (+ `largest_post_read` when `via` is a KYM-cited count)
     - `ev.instagram`: `{url, likes, author, posted, checked, via}`
     - `ev.youtube`: `{url, views, title, channel, checked, via}`
     - `ev.reddit`: `{sub: "memes"|"dankmemes", rank}`; `ev.kym`, `ev.kym_views`, `ev.kym_editorial`, `ev.x_news` as before;
       `ev.platforms` lists the sources with confirmed spread by full name ("X", "TikTok", "Instagram", "Reddit", "YouTube", "Know Your Meme").
     - Add the best TikTok/Instagram/YouTube post to `also` as e.g. `{"name": "TikTok / @user (10.4M views)", "url": ...}`.
   - Follow "Legal rules" below for every headline, image, and flag. Read rank.py's `EXCLUDED` / `BLOCKED` lines and fix or accept them.
3. **Rank, fetch thumbnails, build:**
   ```bash
   cd memestand
   python3 tools/rank.py          # prints the three lists with scores, writes data/memes.json, downloads images/
   python3 build.py               # writes the whole site + today's archive snapshot + today's lead (the "Updated" stamp is in PT)
   google-chrome --headless=new --no-sandbox --hide-scrollbars --window-size=1280,2600 \
       --screenshot=preview.png "file://$PWD/index.html"
   ```
   - A light hour that skips `rank.py` still runs `python3 tools/stamp.py` before `python3 build.py`. Do not edit `"updated"` by hand. `rank.py` already sets the same Pacific stamp, so a full re-rank does not also run `stamp.py`.
   - To refresh a changed thumbnail, delete `images/<id>.jpg` first. `rank.py` only downloads missing images.
   - Daily history notes (New today, First time, movement since yesterday, N days at #1) are written by this build from `data/archive/`. Do not type them into the HTML.
   - Never delete old `images/*.jpg`, `archive/*.html` or `data/archive/*.json`: past archive pages still use them.
     The one exception is a takedown, and the blocklist handles that automatically.
   - Validate before pushing (see "SEO checks" below).
4. **Verify links**:
   - curl every KYM and Reddit URL in `data/memes.json` and expect a 200 (use a browser User-Agent; KYM and Reddit block bare curl).
   - Also curl every `sources[].url` you add to `data/meme_pages.json`. Anything that isn't a 200 gets replaced or dropped.
     x.com returns 200 even for deleted posts, so check X sources with `get_posts_by_ids` as well.
   - Check X posts with `get_posts_by_ids`. A missing post means it was deleted, so drop it.
5. **Write the meaning & origin explainer for every new meme** (see "Meme pages" below; this is required, not optional):
   - `build.py` prints `! WARNING: meme pages still need explainer/origin text ...` for every new meme, and
     `! WARNING: meme page <slug> is missing <fields>` for any page with a gap. For each listed slug, fill in `explainer`, `origin`,
     `origin_confirmed`, `how_to_use`, `sources`, `status`, `checked` (and `kym_url` when one exists) in `data/meme_pages.json`,
     then run `python3 build.py` again. The run is done only when no `! WARNING` lines about meme pages are left.
   - Research the origin before writing: search KYM (`https://knowyourmeme.com/search?q=...`, curl with a browser User-Agent), then
     X (`search_posts_all` for the earliest post with the caption, `get_posts_by_ids` to follow `referenced_tweets` back to the root of
     a quote chain), then the Reddit post. If none of that documents a first post or creator, set `origin_confirmed: false` and say so.
   - Don't rewrite entries that already have text unless a fact was wrong. Text is written once and reused. If you correct one,
     update `checked` (this bumps the page's dateModified and sitemap lastmod).
6. **Deploy**:
   ```bash
   git add -A && git commit -m "Daily update $(TZ=America/Los_Angeles date +%F)" && git push origin main
   ```
   `git add -A` matters: each day adds a new `archive/<date>.html` and `data/archive/<date>.json`.
   GitHub Pages rebuilds in about a minute (`gh api repos/NotParagon/memestand/pages/builds/latest --jq .status` should say `built`).

### Ranking method (virality evidence score, in `tools/rank.py`)

| Signal | Points |
|---|---|
| X: best post's views (API impressions); if only likes are known, 10 × likes | 10 × log10(views); 1M = 60, 10M = 70 |
| TikTok: best post's views (read directly, or KYM-cited) | 10 × log10(views) − 5; 10M = 65 |
| Instagram: best post's likes (logged-out pages show no plays) | 10 × log10(likes × 10) − 5; 1M likes = 65 |
| YouTube: best video about the meme, only if ≥ 10,000 views | 10 × log10(views) + 5; 100K = 55, 1M = 65 |
| Reddit top-feed position (Reddit hides vote counts from anonymous feeds) | r/memes #1 = 62, r/dankmemes #1 = 60, −2 per rank |
| Combined reach (each platform capped at 75) | best + 0.10 × 2nd + 0.05 × 3rd |
| Each additional source with confirmed evidence (of the six, KYM included) | +3 (max +12) |
| Picked in a KYM editorial / Weekly Roundup / Meme-of-the-Month poll | +3 |
| X News trending story about it | +5 |
| KYM page views ≥ 50,000 | +5 |

- Each platform is normalized on its own scale (TikTok views are cheap, Instagram only shows likes, YouTube views are scarce),
  so one platform's raw counts can't dominate; the 75 cap stops a single giant post from swamping everything.
- Cross-platform presence is rewarded twice: a share of the 2nd/3rd platform's reach, and +3 per extra source.
- Ties keep candidate order.
- A meme may appear in more than one list. Big ones usually do.
- The lead headline is chosen by the "Lead headline" rule below, not always the daily #1. The homepage renders that lead above the lists. Each dated archive page does too.

### Lead headline (rotates daily; no repeats within 7 days)

The big top story on the homepage (and on each `archive/<date>.html`) must be a different meme every day. `build.py` picks it automatically (`choose_leads()` / `pick_lead()`) and stores it in `data/lead_history.json`. Every build renders that lead on the homepage: the picture, the headline, and one "via <handle> on <Platform>" credit. The daily, weekly and monthly top-10 lists stay ranked exactly as rank.py made them.

1. Candidates are today's daily top-10 in rank order, minus anything blocklisted, removed, or failing the legal rules
   (`tools/legal.py` `exclusion_reason`: flags, hard terms, minor check, unattributed allegations).
2. Drop every meme that was the lead on any of the previous 7 days (`data/lead_history.json`).
3. If a meme that is **new today** (in no earlier `data/archive/*.json` snapshot) is in the daily top 3, it leads.
4. Otherwise the highest-ranked remaining candidate leads.
5. If every candidate was a recent lead, fall back to the daily #1 (first one that passes the legal rules).

- `data/lead_history.json` maps date -> meme slug (the `data/meme_pages.json` slug). build.py writes today's entry, never changes
  past days, and seeds any day missing from it with that day's archived daily #1 (the old rule). **Commit it every day; never delete it.**
- The pick is deterministic for a given day: today's entry is recomputed only from earlier days, so a second `python3 build.py`
  gives no diff. build.py prints `lead <date>: <slug> (<reason>)`; check it before pushing.
- Don't hand-pick or hand-edit the lead. If the chosen lead needs a headline fix, fix the candidate in `data/candidates.json`
  and rerun rank.py + build.py. The homepage kicker reads "TODAY'S LEAD MEME" (archives: "LEAD MEME OF <date>"), since the lead may not be #1. Do not stop writing `data/lead_history.json`, and do not stop rendering the homepage lead.

### Daily rank labels (daily top 10 only)

`tools/rank_history.py`, called from `build.py`, adds a short note under each daily headline on each `archive/YYYY-MM-DD.html`, worded so it stays true later ("New that day", "from the day before"). The live homepage and `/top-memes-today/` omit the note so the card stays rank, picture, title, and credit. Weekly and monthly lists are unchanged. The lead-headline rule and the score in `tools/rank.py` are unchanged.

The note uses only `data/archive/YYYY-MM-DD.json` daily lists — one file per Pacific calendar day — and the stable meme-page slug (`data/meme_pages.json` `ids`). An hourly rebuild overwrites today's file and does not add a day. A candidate id that maps to an existing slug is the same meme.

| Note | When it is shown |
|---|---|
| **New today** | On this day's daily list, and not on the previous Pacific day's list. A return after a day off gets this note. It does not mean the meme has never ranked before. |
| **First time** | Shown with New today only when no earlier daily archive contains that slug, and every Pacific day from the first archive file through yesterday has a file. This is a first-ever daily identity. A gap in the archive blocks it. |
| **Up N / Down N / Unchanged since yesterday** | The slug was on yesterday's daily list. N is how many ranks it moved (rank 1 is best). |
| **N days at #1** | The slug was daily #1 on this day and on each previous Pacific day, walking backward one day at a time, and N is at least 2. A missing file or a day that was not #1 stops the walk and drops the old count. The first day of a run shows no streak note. |

If this is the first archived day, or yesterday's file is missing, the row gets no New / First time / movement note. A missing day is never filled in. Do not hand-write these notes. `python3 tools/test_rank_history.py` covers the first day, an unchanged #1, a broken #1 streak, a reentry, new-versus-first-time, up/down/unchanged, a missing archive, and the Pacific midnight / hourly boundary.

## Deploying with the GoDaddy domain

| Option | Cost | DNS work at GoDaddy | Daily-update path |
|---|---|---|---|
| **A. GitHub Pages** (recommended) | Free | Add 4 `A` records for `@` (185.199.108.153, .109.153, .110.153, .111.153) + `CNAME www → <user>.github.io` | `git commit && git push`; live in about 1 minute, free HTTPS |
| B. Cloudflare Pages | Free | Change the nameservers at GoDaddy to Cloudflare's (DNS then managed in Cloudflare) | `npx wrangler pages deploy . --project-name memestand` with an API token |
| C. Netlify | Free tier | Netlify DNS, or `A @ 75.2.60.5` + `CNAME www` | `netlify deploy --prod` with a token |
| D. GoDaddy cPanel / Web Hosting | About $6–12/mo extra | None (same account) | Upload by FTP/SFTP (`lftp mirror -R`) using hosting credentials |

**Recommendation: A, GitHub Pages.** It is free, gives automatic HTTPS, and handles static traffic spikes well.

- The domain stays at GoDaddy and only needs DNS records added. Nameservers don't move.
- The daily refresh becomes a single `git push`. That is the easiest thing for an automated job to do reliably.
- Cloudflare Pages is an equally good choice if you'd rather move DNS to Cloudflare, since it also adds CDN and analytics.
- Avoid paying GoDaddy for cPanel hosting just to serve a static page.

One-time setup (needs Roger's accounts, nothing has been changed yet):

1. Create a GitHub repo, e.g. `memestand`, and push this folder. `raw/` can be excluded.
2. Enable Pages: Settings → Pages → Deploy from branch `main`, root. Set the custom domain to `memestand.com` and tick Enforce HTTPS.
3. In GoDaddy:
   - Go to My Products → memestand.com → DNS.
   - Delete the default "Parked" `A @` record.
   - Add the four `A @` records above and `CNAME www → <github-user>.github.io`.
4. Wait for DNS (minutes up to about 1 hour), then the site is live at https://memestand.com.

Content note: thumbnails are small, attributed, and link back to the original post. See "Legal rules" below.

## SEO and AI-assistant discovery (all automatic in build.py)

Every `python3 build.py` regenerates all of this from `data/memes.json`, so no manual SEO step is needed each day:

- **Home links:** the logo, footer Home, and breadcrumb back to the site root use the directory URL (`./` or `../`), not `index.html`. Canonical remains `https://memestand.com/`. No redirect is added.
- **Evidence dates:** live "Why it ranks" text is built from `candidates.json` `ev` (each platform's count and its own `checked` date). The header Updated time is `memes.json` `updated`, the page build, always an America/Los_Angeles instant (`python3 tools/stamp.py` or `tools/rank.py`; never a hand-written offset). Archive HTML keeps the snapshot's link labels and does not reprint later counts. A rebuild does not overwrite today's `data/archive/YYYY-MM-DD.json` unless `memes.json` `updated` is newer than that file. If `updated` is not a timezone-aware timestamp, or it is more than 10 minutes in the future, `build.py` replaces it with the real Pacific time and warns; the archive day is that corrected Pacific date, and it keeps accepting updates until the next Pacific day.
- **Head tags** on every page: keyword title, meta description naming today's #1, canonical `https://memestand.com/...`,
  Open Graph + Twitter `summary_large_image` (og:image = today's #1 local thumbnail as an absolute URL, or `og-default.png`
  when #1 is a text card), favicon links, Atom feed link, `lang="en"`.
- **Headings**: one `<h1>` per page. On list pages the h1 is the headline only; the MEMESTAND logo sits outside it. Explainer pages keep their own h1. `<h2>` "Top 10 Memes Today / This Week / This Month", `<h3>` per meme.
- **Weekly list**: `/trending-memes-this-week/` is a supported ranking, linked from the header, the footer, the period pager, and one sentence in the homepage intro. Do not describe it as a legacy URL.
  Alt text on every image is "<Title-Case headline> meme - #N today on MemeStand".
- **JSON-LD** (`@graph`): Organization, WebSite, CollectionPage (dateModified = build time), and an ItemList per top-10 list
  (ListItem position / name / url / image). Archive pages add datePublished. BreadcrumbList is included on ranking, archive,
  A–Z, meme index, meme explainer, embed, about, and legal pages (Home plus the page). Never invent ratings, reviews, or counts.
- **Pages**: `/top-memes-today/`, `/trending-memes-this-week/`, `/best-memes-this-month/` (with the evidence notes),
  `/archive/YYYY-MM-DD.html` (one per day; same-day rebuilds overwrite only today's), `/archive/`, `/about.html`.
- **Crawl files**: `sitemap.xml` (lastmod per URL; a meme page uses its `checked` time when that field is set, not the hourly build time), `robots.txt` (allows everyone incl. GPTBot, OAI-SearchBot, PerplexityBot,
  Google-Extended, ClaudeBot, Applebot-Extended, CCBot...), `llms.txt` (site summary + today's three lists in Markdown),
  `feed.xml` (Atom, newest 60 daily #1s).
- The old 30-minute `<meta http-equiv="refresh">` was removed: content changes on the ~3-hour cadence above, and Bing and accessibility
  guidelines treat timed refreshes as a negative. Don't add it back.
- Headline title-casing for titles/descriptions uses `ACRONYMS` / `SPECIAL` in build.py; add a word there if one comes out wrong (e.g. "Gpu").

### SEO checks (run before each push; takes seconds)

```bash
python3 build.py && python3 build.py && git status --short   # 2nd run must change nothing beyond the 1st (idempotent)
python3 - <<'PY'
import json, pathlib
from lxml import etree, html
for p in pathlib.Path('.').rglob('*.html'):
    if 'raw' in p.parts or p.name == 'google327e53c932d0bf40.html': continue  # Search Console token, not a page
    d = html.fromstring(p.read_text())
    [json.loads(s.text) for s in d.xpath('//script[@type="application/ld+json"]')]   # raises if JSON-LD is broken
    assert len(d.xpath('//h1')) == 1 and all(i.get('alt') is not None for i in d.xpath('//img')), p
    if p.parts[0] == 'meme':   # every meme page: FAQPage whose questions are the first two H2s
        g = json.loads(d.xpath('//script[@type="application/ld+json"]')[0].text)['@graph']
        faq = [n for n in g if n.get('@type') == 'FAQPage']
        assert faq and all(q['@type'] == 'Question' and q['acceptedAnswer']['text'] for q in faq[0]['mainEntity']), p
        h2s = [h.text_content() for h in d.xpath('//h2')]
        names = [q['name'] for q in faq[0]['mainEntity']]
        assert h2s[:len(names)] == names, p
etree.parse('sitemap.xml'); etree.parse('feed.xml')
print('ok')
PY
```
After pushing: `curl -s https://memestand.com/ | grep -c 'application/ld+json'` should print 1.

## Meme pages (`/meme/<slug>/`, `/memes/`, store: `data/meme_pages.json`)

Every meme that has ever ranked gets a permanent page at `https://memestand.com/meme/<slug>/`. build.py adds the page the same run the meme first appears in a snapshot, which is how the hourly job publishes it the same day. A written explainer stays up after the meme leaves the lists, including when it is absent from every archive snapshot. An entry with a `written` date stays up too, even if the explainer is still empty, so dropping out of the top 10 does not 404 the URL. An entry with no text and no `written` date does not get a page. Do not invent a stub for an unranked meme. A short written explainer may be added for a pool item that was posted to socials but never ranked, so the caption link does not 404; do not add that item to the daily, weekly, or monthly rankings. The canonical slug stays the store key. When a candidate id or a posted pool slug differs from that key, put the extra slug in that entry's `ids` array; build.py writes a small alias page at `/meme/<id>/` that refresh-redirects to the canonical explainer (canonical URL unchanged, not listed in the A-Z index or the sitemap). After every `build.py`, run `python3 tools/ensure_posted_meme_pages.py --social-state /workspace/memestand-video/new-entry-social-state.json --pool /workspace/memestand-video/daily-pool.json` and fix any missing slug before publishing, including every pool item whose status is ready or posted. The H1 is
"<Meme name> meme: meaning and origin"; the `<title>` is "<Meme name> Meme: Meaning & Origin | MemeStand"
(names ending in "memes"/"trend" are used as-is) unless the entry sets `seo_title` to the full public title. The meta description starts "<Meme name> meme meaning: <first sentence>" unless the entry sets `meta_description`. Do not append `| MemeStand` again when `seo_title` already includes it.
The page shows the thumbnail and the existing credit, then only the sections the data can support. H2 "What it means" is the stored explainer, and it is omitted when `explainer` is empty (the build does not invent a meaning). H2 "Where it started" is the stored origin, plus the first source and credit already on file. When `origin_confirmed` is true and the link is that creator's post, the line says "First known source". Otherwise it says "Earliest source on file" and does not call the post the original. The note "The original creator of this meme hasn't been confirmed." is added when origin text exists and `origin_confirmed` is false. If there is no origin text and no safe source URL, the section is omitted. H2 "Why it's trending" uses only MemeStand's own archive: first seen on MemeStand, peak rank, daily reports (at most the 5 most recent, `REPORT_LINKS_MAX` in build.py; when there are more, the h3 shows the total and one link points to /archive/ for the earlier ones), the post's `first_seen` when that field exists, current status (Rising, Peaking, Fading, or New; see `/meme-index/#method`), and the latest momentum score. If none of those are on file, the section is omitted. Optional H2 "Source caption" is unchanged. Related memes are the slugs in `related` only. Ranking on the same day is not treated as related. If `related` is empty, the section is omitted.
`/meme-index/` is the lifecycle index (status, week risers and fallers, sparklines). Risers and fallers are only memes with a score on both the first and latest day of the 7-day window. A new entrant is New. A meme that has left the lists is Fading, not a faller. A sparkline is drawn only when at least two days have a score. `/embed/` explains the top-5 iframe; `/embed/top5.html` is the frame. Both are generated by build.py. They do not change ranking or the data files the hourly job writes.
`/memes/` is the A–Z index. Every headline on the home, period and archive pages links to the meme page. The thumbnail and the credit button use the creator's post when that post is documented; Know Your Meme is labeled "Know Your Meme explainer". The pages are also listed in `sitemap.xml` and `llms.txt` automatically.

**Store format** (`data/meme_pages.json`, keyed by slug, sorted; build.py rewrites it deterministically):
```json
"sam-altman-ram": {
  "name": "Sam Altman RAM",            // display name; the H1 adds " meme" unless the name ends in meme(s)/trend
  "ids": ["altman-ram"],                // candidate ids that map to this page
  "status": "full",                     // "full" = explanation + origin backed by sources; "short" = only what the source shows
  "source_url": "...", "kym_url": "..." or null,
  "explainer": "2-4 sentences, plain English: what the meme shows, what the joke means, how people use it",
  "origin": "1-2 short paragraphs: who posted it, where, when (only if verified) and how it spread",
  "origin_confirmed": true,             // true only if a source documents the first post/creator; false = unknown (page says so); null = not researched yet
  "original_url": "https://...",        // verified creator post. Optional. Hourly edits must not delete it. View original uses it. Know Your Meme stays kym_url and is an explainer.
  "how_to_use": ["exact post text"],  // 0-2 lines that equal card_text or a post-card quote, with a direct post URL. Explainer/origin quotes do not count. [] if none.
  "sources": [{"name": "The Verge: ...", "url": "..."}],   // every source the text relies on (the ranked post is added automatically)
  "related": ["other-slug"],            // optional, same meme family only. build.py does not add co-ranked memes.
  "written": "YYYY-MM-DD",
  "checked": "2026-11-03T23:50:00-08:00",  // when the text was written or last reviewed (Pacific, real time; offset from the zone, not a fixed -08:00); this is dateModified + sitemap lastmod when set
  "seo_title": "Optional full document title",  // omit to use the generated title. Do not add a second brand suffix.
  "meta_description": "Optional meta description"  // omit to use the generated description
}
```
- **Slugs are permanent.** build.py makes a slug from the meme's name (or id), dedupes it (`-2`, `-3`) and stores it. Never rename a slug or
  reuse one for a different meme. If a meme returns under a new candidate id, add that id to the existing entry's `ids` instead of making a new page.
- Optional candidate fields `name`, `explainer`, `origin` and `kym_url` in `data/candidates.json` pass through `rank.py` into `memes.json`,
  and build.py copies them into an empty store entry. They never overwrite text already in the store.
- **How to write them** (same rules as "Legal rules" below):
  - Use only facts in the data or in a source you actually opened: the ranked post, the KYM entry, or a primary source (transcript, the post itself).
    List each one in `sources` (KYM entry, the original post, the Reddit/X post). Link the original post or KYM. Never invent a fact, number,
    date or URL; view counts come from the X API or the cited source and are phrased "per X's public counts" / "per KYM".
  - Write everything in your own words. Never copy KYM (or any source) sentences. Concise, factual, friendly, no fluff.
  - "What it means" is your own short, original explanation (don't copy KYM text). Explain the joke format. Do not invent example punchlines. If a source calls the original clip AI-generated, say that; do not describe it as a filmed sketch with AI remakes unless the source says that.
  - `how_to_use` may repeat a caption only when that caption is the complete `card_text` or post-card `quote` of a direct post (TikTok, Instagram, X, Reddit, or YouTube). A sentence in the explainer or origin, a partial overlap, and a Know Your Meme URL do not count. `build.py` drops anything else. Prefer `[]`.
  - `original_url`, when set, is the creator's post. Do not point it at Know Your Meme, a news story, or a remix. "View original" requires `origin_confirmed: true`. `false`, `null`, or a missing value uses "View credited post" for a direct post, and "Know Your Meme explainer" when the only URL is KYM.
  - "Origin" is neutral and factual: who posted what, where, and when, per the source. **Never invent an origin.** If it isn't documented,
    say what the ranked post shows, say plainly that the original creator hasn't been confirmed, and set `"origin_confirmed": false`
    and `"status": "short"`. For a remix of an old template (Gru's Plan, Two Paths...), give the template's documented origin with its
    KYM link, and mark the specific caption unconfirmed unless its first post is documented.
  - `"status": "full"` only when `origin_confirmed` is true.
  - No unverified claims about real people. Frame allegations as allegations attributed to their source ("per KYM"). Don't name private
    people or people only connected to an allegation. Quote real people only from the primary source.
  - Don't publish Roger's full name or address, and don't use the Drudge name.
- `FAQPage` JSON-LD (inside the page's single `@graph`) is added when the page has at least one of those H2 sections. Its question names are the visible H2s, in the same order, and each answer is the section's text. A section that was omitted is not in the FAQ. Article JSON-LD is on every meme page. `datePublished` is the start of the Pacific day the meme was first ranked (`written`, or the earliest archive day). It does not follow the hourly build clock. `dateModified` is `checked` when that field is set. `datePublished` is never later than `dateModified`. Article.author is MemeStand (the explainer’s writer). Article.about is a CreativeWork for the meme; `creator` is set only when `origin_confirmed` is true and the credited original creator is known.
- Blocked memes (`data/blocklist.json`) get no page: build.py drops their store entry and deletes `meme/<slug>/`. Archive pages are never deleted.
- og:image on meme pages follows `OG_USE_MEME_THUMB` (currently off, so `og-default.png`).

## Legal rules (enforced in tools/legal.py, tools/rank.py and build.py; follow them on every refresh)

Not legal advice. These rules keep the site's copyright, defamation and content risk low. They live in code so they survive rebuilds.

**1. Takedowns / DMCA: `data/blocklist.json`**
- When a takedown request or DMCA notice arrives (GitHub issue or email), act within 1-2 days. Add an entry to `entries`:
  `{"id": "<candidate id>", "url": "<source or image URL>", "title_contains": "...", "reason": "DMCA notice from X", "date": "YYYY-MM-DD"}`
  Any one of `id`, `url` / `urls`, or `title_contains` is enough; use the most specific one.
- Then run `python3 tools/rank.py && python3 build.py` and push. rank.py drops the candidate from candidates.json and deletes its thumbnail.
  build.py replaces the item with "[REMOVED IN RESPONSE TO A TAKEDOWN REQUEST]" on every page, archives included, and scrubs it from `data/archive/*.json`.
- Never remove a blocklist entry unless a valid counter-notice restored the item (process on /dmca.html). Keep a private log of notices
  (date, sender, item, action) outside the public repo.
- The image stays in git history. For a serious claim, Roger can rewrite history or ask GitHub Support.
- Repeat-infringer rule: if one source account gets 2+ valid notices, stop featuring that account (add its posts and/or a note in candidates).

**2. Headlines must be neutral and attributed**
- Headlines describe the meme and the reaction, not facts about people. Don't write "X DID Y" about a real person unless it is a documented,
  verifiable fact, and even then attribute it ("PER KYM", "PER <outlet>").
- Allegations (affair, cheating, fraud, crime, abuse, racism...) must be framed as allegations, with the source:
  `H3'S ETHAN KLEIN CHEATING ALLEGATIONS SPAWN A MEME FACTORY, PER KYM`, not `ETHAN KLEIN AFFAIR SCANDAL`.
- Quote what people actually said, verified at the primary source (transcript, the post itself). Don't paraphrase it into something stronger.
- Label jokes as jokes: `X USERS JOKE THAT KEN PAXTON 'EATS SALSA...'`, `ELON MUSK JOKES ABOUT...`.
- rank.py **excludes** a candidate whose title or card text uses an allegation word without an attribution word (per / alleged / accused /
  memes about / jokes / reportedly...). Set `"headline_reviewed": true` only after you have checked the wording against these rules.
- Notes ("Why it ranks") follow the same rules. On live pages the visible line is generated from `ev`, so update `ev.checked` when you re-read a count. Do not put a newer number in `also[].name` or `notes` unless that same number and date are in `ev`. Do not hand-edit `memes.json` `updated` to look fresher. A light hourly run that needs a new stamp runs `python3 tools/stamp.py`, which writes the real Pacific time.

**3. Content exclusions** (also published on /about.html#policy)
- Add `"flags": [...]` to a candidate to exclude it: `nsfw`, `sexual`, `hate`, `demeaning` (mocks race, ethnicity, national origin,
  religion, sex, orientation, gender identity, disability), `minor`, `graphic`, `self-harm`, `harassment`, `doxxing`, `private-person`, `defamatory`.
  Add a `flag_note` explaining why.
- Automatic: hard terms (nsfw, porn, nude, gore, suicide, doxxing...) exclude a candidate. Words suggesting a child (kid, teen, baby,
  "12-year-old"...) exclude it until you confirm no minor is the subject and set `"minor_reviewed": true`.
- Never feature memes about a private individual who didn't choose publicity (random people filmed in public, leaked DMs) unless
  they have clearly embraced it. When in doubt, leave it out.

**4. Images and attribution**
- Thumbnails: max 400 px on the longest side, re-encoded JPEG with EXIF/GPS/ICC metadata stripped. rank.py enforces this on every run for
  all files in images/ (`normalize_images`), so never commit a larger or raw image.
- Every item shows a credit line ("posted by u/<user> on r/<sub>", "posted by @handle on X", "image via Know Your Meme").
  rank.py fills the credit in automatically (Reddit authors from raw/reddit.json). Set `"credit"` on a candidate to override it, e.g. with the real creator.
  Live list pages render that credit as one line, "via <handle> on <Platform>" (a subreddit reads as Reddit). The handle is the link to the credited post. The picture and the title link to the explainer. Do not also print a separate "View original" / "View credited post" button, the fair-use fine print, the other source chips, or "Sources & details" on those lists.
  The explainer page and each dated archive page still use the outbound button, chosen at build time and not stored in the archive snapshot:
  "View original" only when `origin_confirmed` is true and the URL is that creator's direct post (`original_url`, or the credited handle's TikTok, Instagram, X, Reddit, or YouTube URL). Missing or null confirmation is not a yes.
  "View credited post" for any other direct post.
  "Know Your Meme explainer" when the only URL is a KYM entry. Never label KYM, a news article, or an X News topic link as the original.
  On those pages the thumbnail uses the same URL as that button. Live source chips that match an `ev` URL reuse that record's count; archive pages keep the count written in that day's snapshot. The description, the other links, and the per-item fair-use note stay on the explainer. The footer has one short site-wide fair-use note.
- `"image_policy"` per candidate: `local` (default, small thumbnail), `hotlink` (show the platform's own image URL, nothing stored here; use it
  for professional or agency photos), `none` (no third-party photo; use it for paparazzi or stock photos, screenshots of private messages,
  or anything a rights holder is sensitive about). `none` does not block an owner-approved post card listed in `data/post_cards.json`.
  Do not change `image_policy` on other memes to force a card.

**Post cards** (`data/post_cards.json`, files in `images/post-cards/`)
- These are self-rendered cards of a public post: avatar, name, handle, and the full post text, with no MemeStand header. They are not screenshots of X and not a title-only substitute.
- The site shows one only when that meme has no local thumbnail and no hotlinked photo. The ranking headline stays the short clamped headline above the picture. On a live list the credit is the one via-line. The explainer credit says it is an attributed post card, not a screenshot, and that page keeps the source links.
- To add one: save the unlabeled square as `images/post-cards/<slug>.jpg` and add an entry in `data/post_cards.json` keyed by the canonical meme slug, with `ids`, `file`, `quote`, `kind`, and `native_screenshot: false`. The next `build.py` and the next hourly `rank.py` both read that file, so the card survives a refresh. Do not put the file in `images/<id>.jpg`. `normalize_images` shrinks only `images/*.jpg`, and a 400px copy makes the post text hard to read.
- Every text-only meme on the daily list (and any newly featured text post) must have a card (Roger, Nov 9 2026). Render it with `memestand-video/make_postcard.py` (outside this repo) from the post as read via the X API: avatar, name, handle, full text, "Posted on X". Never draw a fake screenshot or invent text. Affleck's "I Voted" card shows the post text only; its paparazzi photos are not reproduced.
- Social preview cards (og:image) use our own `og-default.png`, not someone else's meme (`OG_USE_MEME_THUMB = False` in build.py).
- Don't add other JavaScript embeds (X widgets.js etc.) without first updating /privacy.html: they set third-party cookies.
  The Cloudflare Web Analytics beacon is the only allowed script (cookieless, disclosed on /privacy.html).

**5. Names and trademarks**
- Use X, Reddit, Know Your Meme only to name sources. Never imply partnership, and never use their logos.
- Don't call the site "Drudge-style" or use the Drudge Report name.
- The footer non-affiliation line and the "memes (c) their respective owners" notice are generated. Keep them.

**6. Legal page settings** (`LEGAL` dict at the top of build.py)
- `contact_email` / `dmca_email`: both `hello@memestand.com`. Contact email everywhere is hello@memestand.com. Don't change it or add other addresses unless Roger asks.
- `dmca_agent_registered`: set True after Roger registers the DMCA designated agent at https://dmca.copyright.gov (renew every 3 years).
- `governing_law`: "California" is a placeholder until Roger confirms it.
- Never publish Roger's full name, home address or phone on the site.
