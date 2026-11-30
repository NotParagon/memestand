#!/usr/bin/env python3
"""Provenance, sourced captions, and evidence-timestamp checks. Run: python3 tools/test_editorial.py"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import build

ROOT = pathlib.Path(__file__).resolve().parent.parent
TIKTOK = "https://www.tiktok.com/@leehoustonx/video/7703227788160961806"
KYM = "https://knowyourmeme.com/memes/your-first-time-in-a-fancy-cafe"
XPOST = "https://x.com/vibeistani/status/2116644824703279122"


def test_fancy_cafe_original_is_the_creator_post_not_kym():
    page = {"origin_confirmed": True, "original_url": TIKTOK, "sources": []}
    meme = {"id": "fancy-cafe", "source_url": KYM, "source_name": "Know Your Meme",
            "credit": "posted by @leehoustonx on TikTok", "also": []}
    link = build.primary_link(meme, page=page, ev={})
    assert link["url"] == TIKTOK
    assert link["label"] == "View original"
    assert link["kind"] == "original"
    kym_only = build.primary_link(
        {"id": "x", "source_url": KYM, "credit": "image via Know Your Meme"},
        page={"origin_confirmed": False, "sources": []}, ev={})
    assert kym_only["label"] == "Know Your Meme explainer"
    assert "knowyourmeme.com" in kym_only["url"]


def test_unconfirmed_direct_post_is_not_called_the_original():
    meme = {"id": "pakistani-citizenship", "source_url": XPOST, "source_name": "X / @vibeistani",
            "credit": "posted by @vibeistani on X"}
    for page in (None, {}, {"origin_confirmed": None}, {"origin_confirmed": False}):
        link = build.primary_link(meme, page=page, ev={})
        assert link["url"] == XPOST, page
        assert link["label"] == "View credited post", page
        assert link["kind"] == "credited"
    confirmed = build.primary_link(meme, page={"origin_confirmed": True, "sources": []}, ev={})
    assert confirmed["label"] == "View original"
    assert confirmed["url"] == XPOST
    # A confirmed flag cannot turn a Know Your Meme page into the original.
    kym = build.primary_link(
        {"id": "only-kym", "source_url": KYM, "credit": "image via Know Your Meme"},
        page={"origin_confirmed": True, "sources": []}, ev={})
    assert kym["label"] == "Know Your Meme explainer"
    assert kym["kind"] == "explainer"


def test_secondary_coverage_is_not_the_original_when_the_creator_post_is_known():
    meme = {"id": "fancy-cafe", "source_url": KYM, "credit": "posted by @leehoustonx on TikTok",
            "also": [{"name": "X News (cafe mix-up)", "url": "https://x.com/i/trending/2117626647205875908"},
                     {"name": "TikTok / @leehoustonx (11.6M views)", "url": TIKTOK}]}
    link = build.primary_link(meme, page={"origin_confirmed": True, "sources": []}, ev={})
    assert link["url"] == TIKTOK
    assert "trending" not in link["url"]
    assert "knowyourmeme" not in link["url"]


NEWTON = "If Newton saw the way I be moving these days he'd add a fourth law of motion"
NEWTON_URL = "https://x.com/sbxloch/status/2118821023151706276"


def test_sourced_captions_drop_invented_variants_and_keep_real_quotes():
    dropped = build.sourced_captions(
        ["Me confidently sitting down somewhere I've never been",
         "She only wants me for my [your country] passport."],
        card_text="she only wants me for my pakistani citizenship",
        source_url=XPOST)
    assert dropped == []
    kept = build.sourced_captions(
        [NEWTON, "If Newton saw the way [player] is moving these days, he'd add a fourth law of motion"],
        card_text=NEWTON, source_url=NEWTON_URL)
    assert kept == [NEWTON]


def test_explainer_quotes_do_not_make_a_caption_sourced():
    invented = "Me confidently sitting down somewhere I've never been"
    # The old check treated this sentence, once pasted into the explainer, as evidence.
    assert build.sourced_captions([invented], card_text="", source_url=TIKTOK) == []
    assert build.sourced_captions(
        [invented],
        source_posts=[{"text": invented, "url": KYM, "kind": "explainer"}]) == []
    assert build.match_source_wording(invented, build.source_wordings(
        card_text=f'People say "{invented}" about the clip.', source_url=TIKTOK)) is None


def test_partial_source_text_is_not_a_caption():
    assert build.sourced_captions(
        ["If Newton saw the way I be moving"],
        card_text=NEWTON, source_url=NEWTON_URL) == []
    longer = NEWTON + " And then he danced."
    assert build.sourced_captions([longer], card_text=NEWTON, source_url=NEWTON_URL) == []
    assert build.sourced_captions([NEWTON], card_text=NEWTON, source_url=KYM) == []


def test_unsupported_caption_is_removed():
    assert build.sourced_captions(
        ["Gotta be one of my favorite genders"],
        card_text="she only wants me for my pakistani citizenship",
        source_url=XPOST) == []
    assert build.sourced_captions(["Woke 3 starts tonight"]) == []


def test_store_captions_match_a_direct_post_record():
    import json
    pages = json.loads((ROOT / "data" / "meme_pages.json").read_text())["memes"]
    cands = {c["id"]: c for c in json.loads((ROOT / "data" / "candidates.json").read_text())["candidates"]}
    kept = []
    banned = [
        "Me confidently sitting down somewhere I've never been",
        "She only wants me for my [your country] passport",
        "Frutiger Aero yams to your right",
        "Woke 3 starts tonight",
        NEWTON,
        "let the man rest",
    ]
    for sl, ent in pages.items():
        blob = " ".join(ent.get("how_to_use") or [])
        for bad in banned:
            assert bad not in blob, sl
        for cap in ent.get("how_to_use") or []:
            mid = ent["ids"][0]
            row = cands[mid]
            meme = {"id": mid, "source_url": row.get("source_url"), "card_text": row.get("card_text")}
            recs = build.caption_records_for(meme, {"slug": sl, "ids": ent["ids"]})
            hit = build.match_source_wording(cap, recs)
            assert hit, (sl, cap)
            assert hit["kind"] in ("card_text", "post_card")
            assert build.is_direct_post(hit["url"])
            assert build.sourced_captions([cap]) == []
            kept.append((sl, cap, hit["kind"], hit["url"]))
    assert kept == [
        (
            "bounce-baby-boy",
            "Boys go always bounce back na why dem dey call us bouncing baby boy",
            "post_card",
            "https://x.com/2THUQQ/status/2118617523708965188",
        ),
        (
            "dont-flirt-with-me",
            "Don't flirt with me I'll message you constantly and take up all your free time",
            "card_text",
            "https://x.com/o7Saya/status/2120228473864073713",
        ),
        (
            "needed-a-kiss-today",
            "needed a kiss today but it’s okay i’ll do drugs",
            "card_text",
            "https://x.com/ayovxid/status/2121181394680385735",
        ),
        (
            "spongebob-is-friend-with-patrick",
            "Love him or hate him, SpongeBob is friend with Patrick so if you wanna watch the show he’s gonna be there. sorry.",
            "card_text",
            "https://x.com/Dayscd/status/2119910679402418346",
        ),
    ]


def test_evidence_line_uses_the_checked_observation_not_the_page_build():
    ev = build.EVIDENCE["fancy-cafe"]
    sentence = build.evidence_sentence(ev)
    count = build.chip_count(ev, TIKTOK)
    assert count and count in sentence
    assert f"observed {ev['tiktok']['checked']}" in sentence
    assert "11.1M" not in sentence
    assert "21:09" not in sentence
    assert "6AM" not in sentence
    # The same TikTok URL contributes the same count to the chip and the sentence.
    assert count in sentence
    # Know Your Meme's page-view field has no checked clock, so it must not borrow the page build time.
    assert "no separate observation time on file" in sentence
    stale = {"id": "fancy-cafe", "notes": "TikTok @leehoustonx 11.1M views (Nov 6 6AM PT)."}
    assert count.split()[0] in build.why_text(stale, True)
    assert "11.1M" not in build.why_text(stale, True)
    assert build.why_text(stale, False).startswith("TikTok @leehoustonx 11.1M")


def test_archive_labels_are_not_rewritten_from_later_evidence():
    meme = {"id": "fancy-cafe", "also": [{"name": "TikTok / @leehoustonx (10.9M views)", "url": TIKTOK}]}
    assert build.synced_also_name(meme, meme["also"][0], False) == "TikTok / @leehoustonx (10.9M views)"
    live = build.chip_count(build.EVIDENCE["fancy-cafe"], TIKTOK)
    assert build.synced_also_name(meme, meme["also"][0], True) == f"TikTok / @leehoustonx ({live})"


def test_related_links_are_only_the_curated_list():
    saved = dict(build.PAGES)
    build.PAGES.clear()
    build.PAGES.update({
        "she-only-wants-me-for-my-pakistani-citizenship": {
            "related": [], "rows": [("2026-11-01", "daily", {"rank": 4})], "best": {"daily": (4, "2026-11-01")}},
        "snow-leopard-paws-at-you": {
            "related": [], "rows": [("2026-11-01", "daily", {"rank": 2})], "best": {"daily": (2, "2026-11-01")}},
        "heidi-32gb-ram": {
            "related": ["sam-altman-ram"], "rows": [], "best": {"daily": (3, "2026-11-01")}},
        "sam-altman-ram": {
            "related": ["heidi-32gb-ram"], "rows": [], "best": {"daily": (1, "2026-11-01")}},
    })
    try:
        assert build.related_for("she-only-wants-me-for-my-pakistani-citizenship") == []
        assert "snow-leopard-paws-at-you" not in build.related_for("she-only-wants-me-for-my-pakistani-citizenship")
        assert build.related_for("heidi-32gb-ram") == ["sam-altman-ram"]
    finally:
        build.PAGES.clear()
        build.PAGES.update(saved)


def test_equal_timestamp_does_not_replace_a_frozen_archive():
    old = {"updated": "2026-11-07T21:09:00-08:00", "daily": [{"id": "a", "notes": "11.1M"}]}
    same = {"updated": "2026-11-07T21:09:00-08:00", "daily": [{"id": "a", "notes": "11.6M"}]}
    newer = {"updated": "2026-11-07T22:00:00-08:00", "daily": same["daily"]}
    assert build.snapshot_replaces(old, same) is False
    assert build.snapshot_replaces(old, newer) is True


def test_blocklist_scrub_keeps_neighbor_evidence_without_a_new_stamp():
    rows = [
        {"rank": 1, "id": "keep", "notes": "11.1M views (Nov 6 6AM PT).", "title": "KEEP", "score": 70.0},
        {"rank": 2, "id": "drop", "title": "DROP ME", "source_url": XPOST, "notes": "gone", "score": 10},
    ]
    blocked = build.blocked_by(rows[1], [{"id": "drop", "reason": "takedown"}])
    assert blocked
    out = []
    for m in rows:
        if not m.get("removed") and build.blocked_by(m, [{"id": "drop"}]):
            out.append({"rank": m["rank"], "removed": True, "title": build.REMOVED})
        else:
            out.append(m)
    assert out[0]["notes"] == rows[0]["notes"] and out[0]["score"] == 70.0
    assert out[1] == {"rank": 2, "removed": True, "title": build.REMOVED}
    # The stamp is not consulted. A frozen updated time does not block this row edit.
    assert build.snapshot_replaces(
        {"updated": "2026-11-07T21:09:00-08:00"},
        {"updated": "2026-11-07T21:09:00-08:00"}) is False


def test_list_h1_is_the_headline_and_weekly_is_in_the_nav():
    head = build.mast("", "THE TOP MEMES TODAY")
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", head).group(1)
    assert h1 == "THE TOP MEMES TODAY"
    assert "MEMESTAND" not in h1
    assert head.index('<span class="logo">') < head.index("<h1")
    assert 'href="trending-memes-this-week/"' in head
    assert 'href="top-memes-today/"' in head
    assert 'href="best-memes-this-month/"' in head
    assert 'href="meme-index/"' in head
    assert 'class="mark"' in head and 'src="favicon.svg"' in head
    assert '<span class="word">MEMESTAND</span>' in head
    assert head.index('class="mark"') < head.index('class="word"')
    plain = build.mast("../../", "MEME EXPLAINED", h1=False)
    assert "<h1" not in plain
    assert "MEMESTAND" in plain
    foot = build.footer("")
    assert 'href="trending-memes-this-week/">Trending This Week</a>' in foot
    switch = build.period_switch("daily", "../")
    assert "trending-memes-this-week/" in switch
    assert "best-memes-this-month/" in switch


def test_custom_public_title_is_not_suffixed_again():
    custom = "Crack a Monster Meme ('It's Not That Deep'): Meaning & Origin | MemeStand"
    info = {"name": "It's Not That Deep. Crack a Monster.", "seo_title": custom, "explainer": "A cope line."}
    assert build.public_title(info) == custom
    assert info["seo_title"].count("MemeStand") == 1
    plain = {"name": "Seatbelt Dog", "explainer": "A dog."}
    assert build.public_title(plain) == "Seatbelt Dog Meme: Meaning & Origin | MemeStand"
    cousins = "What My Little Cousins Do When They See Me Meme (Hippo & Alligator) | MemeStand"
    assert build.public_title({"name": "Little Cousins (Hippo and Alligator)", "seo_title": cousins}) == cousins


def test_content_stamp_prefers_the_review_time():
    import datetime
    fallback = datetime.datetime.fromisoformat("2026-11-09T14:04:00-08:00")
    got = build.content_stamp("2026-11-07T23:13:29-08:00", fallback)
    assert got.isoformat(timespec="seconds") == "2026-11-07T23:13:29-08:00"
    assert build.content_stamp(None, fallback) == fallback
    assert build.content_stamp("not-a-date", fallback) == fallback


def test_written_explainer_stays_when_it_is_off_the_lists():
    saved = dict(build.PAGES)
    blobs = {}
    real_write = build.write
    build.PAGES.clear()

    def capture(rel, text):
        blobs[rel] = text

    build.write = capture
    try:
        build.retain_written_pages({
            "kept-off-list": {
                "name": "Kept Off List",
                "ids": ["kept-off-list"],
                "explainer": "A real explanation of the joke.",
                "origin": "The first post has not been confirmed.",
                "origin_confirmed": False,
                "status": "short",
                "sources": [{"name": "Example", "url": "https://example.com/post"}],
                "written": "2026-11-04",
                "checked": "2026-11-04T12:00:00-08:00",
                "source_url": "https://x.com/someone/status/1",
            },
            "empty-stub": {"name": "Empty Stub", "ids": ["empty-stub"], "explainer": None, "origin": None},
        })
        assert "kept-off-list" in build.PAGES
        assert "empty-stub" not in build.PAGES
        build.retain_written_pages({
            "ranked-then-gone": {
                "name": "Ranked Then Gone",
                "ids": ["ranked-then-gone"],
                "explainer": None,
                "origin": None,
                "status": "short",
                "written": "2026-11-02",
                "source_url": "https://x.com/someone/status/99",
            },
        })
        assert "ranked-then-gone" in build.PAGES
        assert build.PAGES["kept-off-list"]["days"] == []
        assert build.PAGES["kept-off-list"]["modified"].startswith("2026-11-04T12:00:00")
        build.build_meme_page("kept-off-list")
        build.build_meme_page("ranked-then-gone")
    finally:
        build.write = real_write
        build.PAGES.clear()
        build.PAGES.update(saved)
    html = blobs["meme/kept-off-list/index.html"]
    assert "A real explanation of the joke." in html
    assert "<h2>What it means</h2>" in html
    assert "<h2>Where it started</h2>" in html
    assert "MemeStand hasn't written an explanation" not in html
    assert "has not confirmed where this meme started" not in html
    assert "archive/2026-11-04.html" not in html
    stub = blobs["meme/ranked-then-gone/index.html"]
    assert "<h1>Ranked Then Gone meme: meaning and origin</h1>" in stub
    assert "<h2>What it means</h2>" not in stub
    assert "MemeStand hasn't written an explanation" not in stub
    assert "has not confirmed where this meme started" not in stub
    assert "https://x.com/someone/status/99" in stub
    assert "<h2>Where it started</h2>" in stub


def test_home_links_do_not_use_index_html():
    assert build.home_href("") == "./"
    assert build.home_href("../../") == "../../"
    assert "index.html" not in build.mast("../../", "TAG", h1=False)
    assert "index.html" not in build.footer("../../")
    assert 'href="./"' in build.footer("")


def _hrefs(html, label):
    return re.findall(rf'<a href="([^"]+)"[^>]*>{label}</a>', html)


def test_display_title_and_source_labels():
    shout = "'POV: YOUR FIRST TIME IN A FANCY CAFE': AI-GENERATED CAFE SEATING MIX-UP"
    assert build.display_title(shout) == "'POV: Your First Time in a Fancy Cafe': AI-Generated Cafe Seating Mix-up"
    yams = "'FRUTIGER AERO YAMS': BRAINROT CATCHPHRASE TEASING FANS OF THE GLOSSY 2000s AESTHETIC GETS A KYM ENTRY"
    cased = build.display_title(yams)
    assert cased.startswith("'Frutiger Aero Yams':")
    assert "2000s" in cased
    assert "AESTHETIC" not in cased
    quoted = "X users joke that Ken Paxton 'eats salsa made in New York City'"
    assert build.display_title(quoted) == quoted
    assert build.display_title(build.REMOVED) == build.REMOVED
    assert build.short_source_label("TikTok / @leehoustonx (11.7M views)") == "TikTok / @leehoustonx"
    assert build.short_source_label("Instagram / @kevinwinnik (11M likes)") == "Instagram / @kevinwinnik"
    assert build.short_source_label("X News (cafe mix-up)") == "X News (cafe mix-up)"
    assert build.short_source_label("Credited post (original creator not confirmed)") == \
        "Credited post (original creator not confirmed)"


def test_details_keep_snapshot_counts_and_live_observation_dates():
    live = {
        "id": "fancy-cafe",
        "source_url": KYM,
        "source_name": "Know Your Meme",
        "credit": "posted by @leehoustonx on TikTok",
        "first_seen": "2026-11-01",
        "sources": ["X", "TikTok", "Instagram", "Know Your Meme"],
        "also": [{"name": "TikTok / @leehoustonx (10.9M views)", "url": TIKTOK}],
        "notes": "TikTok @leehoustonx 11.1M views",
    }
    opened = build.details_block(live, True)
    sentence = build.evidence_sentence(build.EVIDENCE["fancy-cafe"])
    assert opened.startswith("<details")
    assert "Sources &amp; details" in opened
    assert sentence in opened
    assert "11.1M" not in opened
    assert "November 1, 2026" in opened
    assert "Know Your Meme explainer" in opened
    frozen = build.details_block(live, False)
    assert "10.9M views" in frozen
    assert "11.1M" not in frozen
    assert sentence not in frozen
    build.SLUG["fancy-cafe"] = "fancy-cafe"
    build.PAGES["fancy-cafe"] = {"origin_confirmed": True, "original_url": TIKTOK, "sources": []}
    try:
        credit = build.credit(live)
    finally:
        build.SLUG.pop("fancy-cafe", None)
        build.PAGES.pop("fancy-cafe", None)
    assert "Posted by @leehoustonx on TikTok." in credit
    assert "View original" in credit
    assert TIKTOK in credit
    assert "knowyourmeme.com" not in credit
    others = build.other_source_entries(live, True)
    assert all(build._url_key(url) != TIKTOK.rstrip("/") for url, _name in others)
    assert any("knowyourmeme.com" in url for url, _name in others)
    zones = build.caption_zones("<h3>Title</h3>", "<p class=\"dek\">AI-generated video.</p>",
                                "<div class=\"mv\">note</div>", credit, "links", "<details>x</details>")
    assert zones.index("zone-lead") < zones.index("zone-hist") < zones.index("zone-by")
    assert zones.index("zone-by") < zones.index("zone-src") < zones.index("zone-more")


def test_reading_css_wraps_and_keeps_a_keyboard_focus_ring():
    css = build.CSS
    assert "overflow-wrap:anywhere" in css
    assert ".fold summary:focus-visible" in css
    assert "text-transform:none" in css or ".hl{" in css
    for rule in re.findall(r"\.hl\{[^}]+\}", css):
        assert "uppercase" not in rule, rule
    for rule in re.findall(r"\.top \.hl a\{[^}]+\}", css):
        assert "uppercase" not in rule, rule
    assert "text-transform:uppercase" in css  # section bars keep the masthead voice
    assert "--hair:" in css
    assert ".copy .zone+.zone" in css
    assert "border-top:1px solid var(--hair)" in css


def test_built_pages_match_the_rules():
    today = (ROOT / "top-memes-today" / "index.html").read_text()
    home = (ROOT / "index.html").read_text()
    fancy = (ROOT / "meme" / "fancy-cafe" / "index.html").read_text()
    cite = (ROOT / "meme" / "she-only-wants-me-for-my-pakistani-citizenship" / "index.html").read_text()
    nov5 = (ROOT / "archive" / "2026-11-05.html").read_text()
    nov6 = (ROOT / "archive" / "2026-11-06.html").read_text()
    nov7 = (ROOT / "archive" / "2026-11-07.html").read_text()
    snap = (ROOT / "data" / "archive" / "2026-11-07.json").read_text()

    # Live lists fold the outbound button into the via-line. The labeled button stays on explainers and archives.
    assert "View original" not in today
    assert "View credited post" not in today
    assert 'class="rights"' not in today
    assert "<summary>Sources &amp; details</summary>" not in today
    assert 'class="dek"' not in today
    assert 'class="zone zone-src"' not in today
    assert 'class="zone zone-more"' not in today
    assert 'class="zone zone-lead"' in today and 'class="zone zone-by"' in today
    assert today.count("shown in small form for ranking and commentary") == 1
    # Fancy Cafe left the daily list and stays on the weekly list. Do not put it back on daily.
    week = (ROOT / "trending-memes-this-week" / "index.html").read_text()
    assert TIKTOK in week
    assert ">@leehoustonx</a> on TikTok" in week
    assert "View original" not in week
    sentence = build.evidence_sentence(build.EVIDENCE["fancy-cafe"])
    assert "Know Your Meme explainer" not in week
    assert sentence not in week and "11.1M" not in week
    assert "AI-generated video" not in week
    assert "AI-generated video" not in today
    # The page stamp is the memes.json build time, not an evidence observation.
    assert f'datetime="{build.ISO}"' in today
    assert "21:09" not in today

    assert TIKTOK in _hrefs(fancy, "View original")
    assert KYM not in _hrefs(fancy, "View original")
    assert "Know Your Meme explainer" in fancy
    assert "AI-generated" in fancy
    assert "comedy skit (and its AI remakes)" not in fancy
    assert "SKIT SPAWNS" not in today and "Skit Spawns" not in today
    assert "SKIT SPAWNS" not in fancy and "SKIT SPAWNS" not in home
    assert "AI-Generated Cafe Seating Mix-up" in week
    assert "POV: Your First Time in a Fancy Cafe" in week
    assert "AI-Generated Cafe Seating Mix-up" not in today
    assert "Sitting-on-the-table Skit Spawns" in nov7
    assert "AI-Generated Cafe Seating Mix-up" not in nov7
    assert "Me confidently sitting down" not in fancy
    assert "11.1M" not in fancy
    assert sentence in fancy
    assert "21:09" not in fancy
    assert "index.html" not in fancy
    assert "<summary>Sources &amp; details</summary>" in fancy
    # The AI-generated disclosure stays in the reading text, not only inside the disclosure.
    before, _, _rest = fancy.partition("<details")
    assert "AI-generated" in before

    assert "your country" not in cite
    assert "How to use it" not in cite
    assert XPOST in _hrefs(cite, "View credited post")
    assert "View original" not in cite
    assert "hasn’t been confirmed" in cite or "hasn't been confirmed" in cite
    assert "snow-leopard-paws-at-you" not in cite
    assert "heidi-32gb-ram" not in cite
    assert "sam-altman-ram" not in cite

    # Frozen archive observations stay on the counts recorded that day.
    assert "10.9M" in nov5 and "11.6M" not in nov5
    assert "11.4M" in nov6 and "11.6M" not in nov6
    assert "11.1M views" in snap
    assert "11.1M" not in nov7
    assert "11.6M" in nov7
    live_count = build.chip_count(build.EVIDENCE["fancy-cafe"], TIKTOK).split()[0]
    if live_count != "11.6M":
        assert live_count not in nov7
    assert TIKTOK in _hrefs(nov5, "View original")

    assert "index.html" not in home
    assert 'href="./"' in home
    # Curated RAM family links remain.
    heidi = (ROOT / "meme" / "heidi-32gb-ram" / "index.html").read_text()
    assert "meme/sam-altman-ram/" in heidi

    import html as html_lib
    def title_text(page):
        return html_lib.unescape(re.search(r"<title>(.*?)</title>", page).group(1))
    def h1_text(page):
        return html_lib.unescape(re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S).group(1))
    def desc_text(page):
        return html_lib.unescape(re.search(r'<meta name="description" content="(.*?)"', page).group(1))

    assert "MEMESTAND" not in h1_text(home)
    assert "THE TOP MEMES TODAY" in h1_text(home)
    assert title_text(home) == "MemeStand — Daily Meme Report: Today's Top Memes, Ranked by Virality"
    assert not title_text(home).startswith("Top 10 Memes Today")
    assert title_text(today).startswith("Top 10 Memes Today (")
    assert "Trending Memes Right Now | MemeStand" in title_text(today)
    month = (ROOT / "best-memes-this-month" / "index.html").read_text()
    assert title_text(month).startswith("Best Memes of ")
    assert "Top 10 Memes This Month | MemeStand" in title_text(month)
    assert "November 2026" in title_text(month) or build.NOW.strftime("%B %Y") in title_text(month)
    assert 'href="trending-memes-this-week/"' in home
    # The intro states the ranking sources only. Header nav already links the three lists.
    for page in (home, today, week, month):
        intro = re.search(r'<p class="intro">(.*?)</p>', page).group(1)
        assert intro == build.INTRO
        assert "See the full" not in intro
    assert 'class="upd">UPDATED' in home
    about = (ROOT / "about.html").read_text()
    assert "older links keep working" not in about
    assert "trending-memes-this-week/" in about
    crack = title_text((ROOT / "meme" / "crack-a-monster" / "index.html").read_text())
    assert crack == "Crack a Monster Meme ('It's Not That Deep'): Meaning & Origin | MemeStand"
    telegram = title_text((ROOT / "meme" / "telegram-microsoft" / "index.html").read_text())
    assert telegram == "Telegram Bill Gates Microsoft Joke Meme: Meaning & Origin | MemeStand"
    assert "/" not in telegram.split("|")[0]
    newton = (ROOT / "meme" / "newton-fourth-law" / "index.html").read_text()
    assert title_text(newton) == "Newton's Fourth Law of Motion Meme: Meaning & Origin | MemeStand"
    assert desc_text(newton).lower().startswith('"if newton saw the way i be moving')
    assert title_text((ROOT / "meme" / "seatbelt-dog" / "index.html").read_text()) == "Seatbelt Dog Meme: Meaning & Origin | MemeStand"
    assert title_text((ROOT / "meme" / "me-instructing" / "index.html").read_text()) == "Me Instructing Meme (Bakery Pointing Clip): Meaning & Origin | MemeStand"
    assert title_text((ROOT / "meme" / "affleck-i-voted-smoking" / "index.html").read_text()) == "Ben Affleck 'I Voted' Smoking Update Meme: Meaning & Origin | MemeStand"
    assert title_text((ROOT / "meme" / "bounce-baby-boy" / "index.html").read_text()) == "Boys Go Always Bounce Back Meme (Bouncing Baby Boy): Meaning & Origin | MemeStand"
    assert title_text((ROOT / "meme" / "why-is-my-sister-named-lily" / "index.html").read_text()) == "Why Is My Sister Named Lily Meme: Meaning & Origin | MemeStand"
    cousins = (ROOT / "meme" / "little-cousins-hippo-and-alligator" / "index.html").read_text()
    assert title_text(cousins) == "What My Little Cousins Do When They See Me Meme (Hippo & Alligator) | MemeStand"
    assert desc_text(cousins).lower().startswith('"what my little cousins do when they see me')
    assert title_text((ROOT / "meme" / "people-my-age-pregnancy-tests" / "index.html").read_text()) == "People My Age Buying Pregnancy Tests Meme: Meaning & Origin | MemeStand"
    regret = (ROOT / "meme" / "regretamine" / "index.html").read_text()
    assert "March 1, 2021" in regret
    assert "November 1, 2026" in regret
    assert "brought the joke back" in regret
    assert "The Independent" in regret and "Newsweek" in regret and "News18" in regret
    assert "origin_confirmed" not in regret
    assert "hasn’t been confirmed" in regret or "hasn't been confirmed" in regret
    assert "View original" not in regret
    kept = ROOT / "meme" / "little-void-creatures" / "index.html"
    assert kept.exists()
    kept_html = kept.read_text()
    assert "<h2>What it means</h2>" in kept_html
    assert "No saved daily report includes this meme right now." not in kept_html
    assert "MemeStand hasn't written an explanation" not in kept_html
    fancy_h1 = h1_text(fancy)
    assert fancy_h1.endswith("meme: meaning and origin")
    assert "<h2>What it means</h2>" in fancy
    assert "<h2>Where it started</h2>" in fancy
    assert "<h2>Why it&#x27;s trending</h2>" in fancy
    assert "has not confirmed where this meme started" not in fancy
    assert 'href="../../meme-index/"' in fancy
    assert 'class="mark"' in fancy and "favicon.svg" in fancy
    index = (ROOT / "meme-index" / "index.html").read_text()
    assert "Which memes are rising, peaking, and fading" in index
    assert "Status comes from each meme's momentum score over the last 7 daily snapshots" in index
    assert '<details class="fold" id="method"><summary>How this works</summary>' in index
    assert "Missing at the start means the meme entered" not in index
    assert index.index("<h1") < index.index("last 7 daily snapshots") < index.index('id="risers"')
    assert index.index('id="fallers"') < index.index('id="method"') < index.index('id="tracked"')
    assert "Biggest risers this week" in index and "Biggest fallers this week" in index
    assert "<svg" in index and "frame-ancestors" not in index
    assert "<script" not in index.split('id="method"', 1)[1].split("</details>", 1)[0]
    assert 'href="../meme/' in index
    widget = (ROOT / "embed" / "top5.html").read_text()
    guide = (ROOT / "embed" / "index.html").read_text()
    assert "frame-ancestors" not in widget and "frame-ancestors" not in guide
    assert 'name="referrer"' in widget and "Content-Security-Policy" in widget
    assert "https://memestand.com/meme/" in widget
    assert 'target="_blank"' in widget and 'rel="noopener"' in widget
    assert "<h1>Top memes today</h1>" in widget
    assert "embed/top5.html" in guide and "<iframe" in guide
    assert not (ROOT / "meme" / "fortnite-pirate-shop-token").exists()
    sm = (ROOT / "sitemap.xml").read_text()
    assert "https://memestand.com/meme-index/" in sm
    assert "https://memestand.com/embed/" in sm
    assert "https://memestand.com/embed/top5.html" in sm
    assert "<loc>https://memestand.com/meme/newton-fourth-law/</loc><lastmod>2026-11-09T14:17:26-08:00</lastmod>" in sm
    assert "<loc>https://memestand.com/meme/little-void-creatures/</loc><lastmod>2026-11-07T23:13:29-08:00</lastmod>" in sm
    assert "<loc>https://memestand.com/meme/seatbelt-dog/</loc><lastmod>2026-11-08T06:16:07-08:00</lastmod>" in sm


def _assert_ranked_cards(text, path):
    """Picture cards put the rank and headline above the image and the blurb under it.
    Text-only and removed rows keep the rank with the headline and leave no image slot."""
    for li in re.findall(r"<li\b[^>]*>(.*?)</li>", text, re.S):
        if 'class="rk"' not in li:
            continue
        if "<img" in li:
            assert li.index('class="rk"') < li.index('class="hl') < li.index("<img"), path
            lead_copy = li.split('class="lead-copy"', 1)[1].split("</div>", 1)[0]
            assert "<img" not in lead_copy and 'class="dek"' not in lead_copy, path
            if 'class="dek"' in li:
                assert li.index("<img") < li.index('class="dek"'), path
            for band in ("zone-hist", "zone-by", "zone-src", "zone-more"):
                if band in li:
                    assert li.index("<img") < li.index(band), path
        else:
            assert 'class="thumb"' not in li, path
            assert li.index('class="rk"') < li.index('class="lead-copy"'), path


def test_hanging_rank_replaces_the_filled_badge():
    """Ranked cards hang a bare red number. The filled badge and the trailing period must not come back."""
    css = build.CSS
    assert "li .hl .rk" not in css
    assert "min-width:2.1em" not in css
    grid = re.search(r"li \.zone-lead\{([^}]+)\}", css)
    assert grid and "grid-template-columns:3.15rem minmax(0,1fr)" in grid.group(1)
    assert "text-align:right" in css
    shot = re.search(r"li \.zone-lead>a\{([^}]+)\}", css)
    assert shot and "grid-column:1 / -1" in shot.group(1) and "margin:12px 0 0" in shot.group(1)
    assert "li .zone-lead>a .thumb{margin:0}" in css
    dek_row = re.search(r"li \.zone-lead>\.dek\{([^}]+)\}", css)
    assert dek_row and "grid-column:1 / -1" in dek_row.group(1) and "margin-top:10px" in dek_row.group(1)
    rk = re.search(r"li \.zone-lead>\.rk\{([^}]+)\}", css)
    assert rk, css
    body = rk.group(1)
    assert "background:none" in body
    assert "color:var(--red)" in body
    assert "font-family:var(--read)" in body
    assert "font-size:2.55rem" in body
    assert "font-weight:650" in body
    assert "letter-spacing:-.03em" in body
    assert "tabular-nums" in body
    assert "line-height:.82" in body
    # Dark mode keeps its own red; the number follows the variable instead of a hardcoded badge.
    assert "--red:#c00" in css and "--red:#ff5c5c" in css
    assert "background:var(--redbg);color:#fff" not in css

    saved_slug, saved_pages = dict(build.SLUG), dict(build.PAGES)
    try:
        build.SLUG["seatbelt-dog"] = "seatbelt-dog"
        build.PAGES["seatbelt-dog"] = {
            "explainer": "A short video of a small Jack Russell.",
            "blurb": "A short video of a small Jack Russell Terrier sitting buckled into a car seat.",
            "origin_confirmed": True,
            "original_url": "https://x.com/acervodoguinhos/status/1",
            "sources": [],
        }
        photo = {
            "rank": 6, "id": "seatbelt-dog",
            "title": "Seatbelt Dog: Buckled-in Pup Becomes X's Reply-video Reaction Meme",
            "image": "images/seatbelt-dog.jpg",
            "source_url": "https://x.com/acervodoguinhos/status/1",
            "source_name": "X / @acervodoguinhos",
            "credit": "Posted by @acervodoguinhos on X",
        }
        hist = '\n  <div class="mv"><span class="mv-up">Up 3 since yesterday</span></div>'
        html = build.item(photo, "", "today", hist=hist, live_evidence=True)
        assert re.fullmatch(r'<span class="rk" aria-hidden="true">\d+</span>',
                            re.search(r'<span class="rk"[^>]*>.*?</span>', html).group(0))
        assert not re.search(r'<span class="rk"[^>]*>\d+\.', html)
        assert '<h3 class="hl clip"><span class="sr-only">Rank 6. </span>' in html
        # Rank and headline sit above the picture. The blurb and later bands stay under it.
        assert html.index('class="copy"') < html.index('class="rk"') < html.index('class="hl')
        assert html.index('class="hl') < html.index("<img") < html.index('class="dek"')
        i_copy = html.index('class="lead-copy"')
        i_img = html.index("<img")
        i_dek = html.index('class="dek"')
        i_hist = html.index("zone-hist")
        i_by = html.index("zone-by")
        assert i_copy < i_img < i_dek < i_hist < i_by
        lead_copy = html.split('class="lead-copy"', 1)[1].split("</div>", 1)[0]
        assert 'class="hl' in lead_copy and "<img" not in lead_copy and 'class="dek"' not in lead_copy
        assert html.index("Up 3 since yesterday") > i_hist
        assert "Posted by @acervodoguinhos" in html[i_by:]
        # The rank hangs beside the headline. It is not painted onto the picture.
        assert "rk" not in html.split("<img", 1)[1].split(">", 1)[0]

        card = {
            "rank": 1, "id": "telegram-microsoft",
            "title": "Telegram joke",
            "image": "images/post-cards/telegram-microsoft.jpg",
            "image_kind": "post_card",
            "source_url": "https://x.com/telegram/status/2117998301564043360",
            "source_name": "X",
            "credit": "Posted by @telegram on X",
        }
        posted = build.item(card, "../", "today", live_evidence=False)
        assert 'class="thumb postcard"' in posted
        assert '<span class="rk" aria-hidden="true">1</span>' in posted
        assert posted.index('class="rk"') < posted.index('class="hl') < posted.index("<img")
        assert 'class="dek"' not in posted

        text = {
            "rank": 10, "id": "not-a-real-meme-for-rank-test",
            "title": "Mom, why is my sister named Lily?",
            "card_text": "Mom, why is my sister named Lily?",
            "source_url": "https://x.com/websofmj/status/1",
            "source_name": "X",
            "credit": "Posted by @websofmj on X",
        }
        words = build.item(text, "../", "week", live_evidence=False)
        assert "<img" not in words
        assert 'class="thumb"' not in words
        assert 'class="hl textmeme"' in words
        assert '<span class="rk" aria-hidden="true">10</span>' in words
        assert '<span class="sr-only">Rank 10. </span>' in words
        assert 'class="card"' in words
        assert words.index('class="rk"') < words.index('class="lead-copy"') < words.index('class="hl textmeme"')

        gone = build.item({"rank": 10, "removed": True}, "../", "today")
        assert '<span class="rk" aria-hidden="true">10</span>' in gone
        assert "10." not in gone.replace("Rank 10. ", "")
        assert gone.index("zone-lead") < gone.index("lead-copy") < gone.index("Takedown policy")
        assert build.REMOVED in gone
    finally:
        build.SLUG.clear()
        build.SLUG.update(saved_slug)
        build.PAGES.clear()
        build.PAGES.update(saved_pages)

    badge = re.compile(r'<span class="rk">\d+\.')
    naked = re.compile(r'<span class="rk" aria-hidden="true">(\d+)</span>')
    pages = [
        ROOT / "index.html",
        ROOT / "top-memes-today" / "index.html",
        ROOT / "trending-memes-this-week" / "index.html",
        ROOT / "best-memes-this-month" / "index.html",
        ROOT / "archive" / "2026-11-09.html",
    ]
    for path in pages:
        text = path.read_text()
        assert "li .hl .rk" not in text, path
        assert "min-width:2.1em" not in text, path
        assert not badge.search(text), path
        marks = naked.findall(text)
        assert marks, path
        assert "10" in marks, path
        assert text.count('class="sr-only">Rank ') == len(marks)
        assert "grid-template-columns:3.15rem" in text
        assert "font-size:2.55rem" in text
        if 'class="top' in text:
            top = text.split('class="top', 1)[1].split("<main", 1)[0]
            assert 'class="rk"' not in top, path
            if "<img" in top and 'class="hl' in top:
                assert top.index("<img") < top.index('class="hl'), path
    home = (ROOT / "index.html").read_text()
    lead, _, _lists = home.partition("<main")
    assert 'class="rk"' not in lead
    # Image, then the small label and headline, then one credit line. No blurb or source chips.
    top = lead.split('class="top', 1)[1]
    assert 'class="rk"' not in top
    assert top.index("<img") < top.index('class="hl') < top.index("TODAY'S LEAD MEME")
    assert top.index("TODAY'S LEAD MEME") < top.index('class="credit"')
    assert 'class="dek"' not in top
    assert "Sources &amp; details" not in top
    assert 'class="rights"' not in top
    assert 'class="zone zone-src"' not in top
    assert "View credited post" not in top and "View original" not in top
    import json as _json
    lead_slug = _json.loads((ROOT / "data" / "lead_history.json").read_text())["leads"][build.TODAY]
    img_href = re.search(r'<a href="([^"]+)"[^>]*>\s*<img', top)
    title_href = re.search(r'<h2 class="hl[^"]*">.*?<a href="([^"]+)"', top, re.S)
    assert img_href and title_href and img_href.group(1) == title_href.group(1)
    assert img_href.group(1) == f"meme/{lead_slug}/"
    credit = re.search(r'<p class="credit">(.*?)</p>', top, re.S)
    assert credit and credit.group(1).startswith("via ") and credit.group(1).count("<a ") == 1
    assert " on " in credit.group(1)
    assert "Today&#x27;s #1" in home or "Today's #1" in home
    # Archive reports still render that day's lead.
    archived = (ROOT / "archive" / "2026-11-09.html").read_text().split("<body", 1)[1]
    assert "LEAD MEME OF" in archived and 'class="top' in archived
    for path in pages:
        _assert_ranked_cards(path.read_text(), path)
    week = (ROOT / "trending-memes-this-week" / "index.html").read_text()
    assert 'aria-hidden="true">10</span>' in week
    # The live weekly list has no text-only card right now. The Nov 5 report still does.
    nov5_text = (ROOT / "archive" / "2026-11-05.html").read_text()
    assert 'class="hl textmeme"' in nov5_text and 'aria-hidden="true">10</span>' in nov5_text
    _assert_ranked_cards(nov5_text, ROOT / "archive" / "2026-11-05.html")
    today = (ROOT / "top-memes-today" / "index.html").read_text()
    assert "postcard" in today and 'aria-hidden="true">6</span>' in today


def test_via_credit_is_one_linked_line():
    reddit = "https://www.reddit.com/r/dankmemes/comments/1xxx32i/imagine_campaigning_for_half_a_decade_just_to/"
    line = build.via_credit({
        "id": "robert-pattinson-james-bond",
        "credit": "posted by u/RealHarambae on r/dankmemes",
        "source_url": reddit,
        "source_name": "Reddit",
    })
    assert line.startswith('<p class="credit">via ')
    assert f'<a href="{reddit}" target="_blank" rel="noopener">u/RealHarambae</a> on Reddit' in line
    assert "View credited post" not in line
    assert " on Reddit" in line
    assert "on r/" not in line
    assert "©" not in line
    xline = build.via_credit({
        "id": "x",
        "credit": "posted by @coddevz on X",
        "source_url": XPOST,
    })
    assert f'<a href="{XPOST}" target="_blank" rel="noopener">@coddevz</a> on X' in xline
    bare = build.via_credit({
        "id": "trend",
        "credit": "trend first posted by elisha67865 on TikTok, per KYM (post no longer available)",
        "source_url": KYM,
    })
    assert ">elisha67865</a> on TikTok" in bare
    assert KYM in bare
    kym = build.via_credit({
        "id": "kym",
        "credit": "image via Know Your Meme; original creators as documented there",
        "source_url": KYM,
    })
    assert ">Know Your Meme</a>" in kym
    assert "via via" not in kym
    anon = build.via_credit({
        "id": "anon",
        "credit": "posted by a Reddit user on r/memes",
        "source_url": "https://www.reddit.com/r/memes/comments/abc/title/",
    })
    assert ">Reddit</a>" in anon
    assert ">a</a>" not in anon


def test_plain_lists_keep_sources_on_the_explainer():
    """Every live list card is rank, image, title, and one credit. The removed bands stay on /meme/<slug>/."""
    import json
    pages = [
        ROOT / "index.html",
        ROOT / "top-memes-today" / "index.html",
        ROOT / "trending-memes-this-week" / "index.html",
        ROOT / "best-memes-this-month" / "index.html",
    ]
    doc = json.loads((ROOT / "data" / "memes.json").read_text())
    store = json.loads((ROOT / "data" / "meme_pages.json").read_text())["memes"]
    id_to_slug = {i: sl for sl, ent in store.items() for i in ent.get("ids") or []}
    seen = set()
    for path in pages:
        text = path.read_text()
        assert 'class="plain"' in text, path
        assert "View original" not in text, path
        assert "View credited post" not in text, path
        assert 'class="rights"' not in text, path
        assert 'class="dek"' not in text, path
        assert "Sources &amp; details" not in text, path
        assert 'class="zone zone-src"' not in text, path
        assert text.count("shown in small form for ranking and commentary") == 1, path
        assert 'href="top-memes-today/"' in text or 'href="../top-memes-today/"' in text
        assert "Trending This Week" in text and "Best of the Month" in text and "Meme Index" in text
        assert 'class="intro"' in text and 'class="upd"' in text
        for li in re.findall(r"<li\b[^>]*>(.*?)</li>", text, re.S):
            if 'class="rk"' not in li:
                continue
            assert 'class="credit"' in li, path
            assert "via " in li, path
            assert 'class="rights"' not in li
            if "<img" in li:
                assert li.index('class="rk"') < li.index('class="hl') < li.index("<img"), path
                img_href = re.search(r'<a href="([^"]+)"[^>]*>\s*<img', li)
                title_href = re.search(r'<h3 class="hl[^"]*">.*?<a href="([^"]+)"', li, re.S)
                assert img_href and title_href and img_href.group(1) == title_href.group(1), path
                assert "meme/" in img_href.group(1) and not img_href.group(1).startswith("http"), path
            credit = re.search(r'<p class="credit">(.*?)</p>', li, re.S)
            assert credit and "<a " in credit.group(1), path
    for period in ("daily", "weekly", "monthly"):
        for m in doc[period]:
            if m.get("removed") or not m.get("id"):
                continue
            sl = id_to_slug[m["id"]]
            if sl in seen:
                continue
            seen.add(sl)
            page = (ROOT / "meme" / sl / "index.html").read_text()
            assert 'class="rights"' in page, sl
            assert "shown in small form for ranking and commentary" in page, sl
            assert "<summary>Sources &amp; details</summary>" in page, sl
            explainer = (store[sl].get("explainer") or "").strip()
            if explainer:
                assert "<h2>What it means</h2>" in page, sl
                first = build.first_sentence(explainer, 80)
                assert build.e(first[:40]) in page, (sl, first[:40])
    # Dated reports keep the bands the live lists dropped.
    nov5 = (ROOT / "archive" / "2026-11-05.html").read_text()
    assert "<summary>Sources &amp; details</summary>" in nov5
    assert 'class="rights"' in nov5
    assert TIKTOK in _hrefs(nov5, "View original")


def test_daily_top10_pages_are_permanent():
    """A meme that has been on a daily top 10 keeps a page after it leaves today's list."""
    import json
    pages = json.loads((ROOT / "data" / "meme_pages.json").read_text())["memes"]
    id_to_slug = {i: sl for sl, ent in pages.items() for i in ent.get("ids") or []}
    today = {m.get("id") for m in json.loads((ROOT / "data" / "memes.json").read_text())["daily"] if m.get("id")}
    seen = set()
    for path in sorted((ROOT / "data" / "archive").glob("????-??-??.json")):
        snap = json.loads(path.read_text())
        for m in snap.get("daily") or []:
            if m.get("removed") or not m.get("id"):
                continue
            seen.add(m["id"])
            sl = id_to_slug[m["id"]]
            assert (ROOT / "meme" / sl / "index.html").exists(), sl
    left = seen - today
    assert left, "expected at least one meme to have left the daily top 10"
    for mid in left:
        page = (ROOT / "meme" / id_to_slug[mid] / "index.html").read_text()
        assert "meaning and origin" in page


def test_image_boxes_reserve_aspect_ratio():
    """Lead, list, and explainer pictures reserve their real ratio, including the max-height cap."""
    css = build.CSS
    assert "a.shot{" in css
    assert "aspect-ratio:var(--w)/var(--h)" in css
    assert ".one a.shot,.one .thumb{max-height:420px}" in css
    assert "li .zone-lead>a .thumb{margin:0}" in css
    attrs = build.wh_attrs("images/seatbelt-dog.jpg")
    assert 'width="' in attrs and 'height="' in attrs
    assert "aspect-ratio:" in attrs
    w, h = build.img_dims("images/seatbelt-dog.jpg")
    assert f'width="{w}"' in attrs and f'height="{h}"' in attrs
    assert f"aspect-ratio:{w}/{h}" in attrs
    html = build.thumb({
        "rank": 1, "id": "seatbelt-dog", "title": "Seatbelt Dog",
        "image": "images/seatbelt-dog.jpg",
        "source_url": "https://x.com/acervodoguinhos/status/1",
        "source_name": "X",
    }, "../", "today", dest="meme/seatbelt-dog/")
    assert 'class="shot"' in html
    assert f"--w:{w}" in html and f"--h:{h}" in html
    assert 'class="thumb"' in html
    hot = build.wh_attrs("https://cdn.example/a.jpg")
    assert 'width="400"' in hot and 'height="300"' in hot
    assert "aspect-ratio:400/300" in hot


def _ld_graph(page):
    import json
    raw = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1)
    return json.loads(raw)["@graph"]


def test_known_creator_only_when_origin_is_confirmed():
    meme = {"id": "fancy-cafe", "source_url": KYM, "source_name": "Know Your Meme",
            "credit": "posted by @leehoustonx on TikTok", "also": []}
    confirmed = {"origin_confirmed": True, "original_url": TIKTOK, "sources": []}
    assert build.known_creator(meme, confirmed) == {
        "@type": "Person", "name": "@leehoustonx", "url": TIKTOK}
    assert build.known_creator(meme, {"origin_confirmed": False, "original_url": TIKTOK, "sources": []}) is None
    orphan = {"id": "not-a-real-id", "source_url": KYM, "credit": "posted by @leehoustonx on TikTok", "also": []}
    assert build.known_creator(orphan, {"origin_confirmed": True, "sources": []}) is None
    assert build.known_creator(dict(meme, credit="image via TikTok"), confirmed) is None


def test_jsonld_credits_confirmed_creators_and_about_has_breadcrumbs():
    fancy = _ld_graph((ROOT / "meme" / "fancy-cafe" / "index.html").read_text())
    art = next(n for n in fancy if n.get("@type") == "Article")
    work = art["about"]
    assert work["@type"] == "CreativeWork"
    assert work["creator"] == {"@type": "Person", "name": "@leehoustonx", "url": TIKTOK}
    assert art["author"] == {"@id": "https://memestand.com/#org"}
    assert art["image"].startswith("https://memestand.com/")
    assert art["datePublished"]
    assert art["dateModified"]

    cite = _ld_graph((ROOT / "meme" / "she-only-wants-me-for-my-pakistani-citizenship" / "index.html").read_text())
    work2 = next(n for n in cite if n.get("@type") == "Article")["about"]
    assert work2["@type"] == "CreativeWork"
    assert "creator" not in work2

    about = next(n for n in _ld_graph((ROOT / "about.html").read_text()) if n.get("@type") == "AboutPage")
    crumbs = [x["name"] for x in about["breadcrumb"]["itemListElement"]]
    assert crumbs == ["MemeStand", "About"]


def test_search_console_file_is_exact_and_restored_by_build():
    path = ROOT / "google327e53c932d0bf40.html"
    path.write_bytes(b"<html>wrapped</html>\n")
    build.build_search_console()
    assert path.read_bytes() == b"google-site-verification: google327e53c932d0bf40.html"
    assert b"cloudflareinsights" not in path.read_bytes()
    assert b"<" not in path.read_bytes()
    path.unlink()
    build.build_search_console()
    assert path.read_bytes() == b"google-site-verification: google327e53c932d0bf40.html"


def test_candidate_id_alias_pages_redirect_to_the_canonical_slug():
    """Social captions often link /meme/<candidate-id>/; that must resolve when id != slug."""
    alias = (ROOT / "meme" / "orange-kitchen-cat-flip-flop" / "index.html").read_text()
    dest = "https://memestand.com/meme/orange-cat-with-a-flip-flop-gif/"
    assert dest in alias
    assert 'rel="canonical" href="%s"' % dest in alias or f'href="{dest}"' in alias
    assert 'http-equiv="refresh"' in alias
    assert "static.cloudflareinsights.com/beacon.min.js" in alias
    canon = (ROOT / "meme" / "orange-cat-with-a-flip-flop-gif" / "index.html").read_text()
    assert "What it means" in canon
    assert 'http-equiv="refresh"' not in canon
    sm = (ROOT / "sitemap.xml").read_text()
    assert dest in sm
    assert "https://memestand.com/meme/orange-kitchen-cat-flip-flop/" not in sm
    az = (ROOT / "memes" / "index.html").read_text()
    assert "orange-cat-with-a-flip-flop-gif" in az
    assert "href=\"../meme/orange-kitchen-cat-flip-flop/\"" not in az


def test_posted_pool_explainer_credits_posted_by_and_does_not_claim_a_creator():
    page = (ROOT / "meme" / "character-development-against-my-will-months-list" / "index.html").read_text()
    assert "Posted by @Henry404gd on X" in page
    assert "character development against my will" in page
    assert "What it means" in page
    assert "does not call that account the creator" in page
    assert "created by @Henry404gd" not in page.lower()
    assert "https://x.com/Henry404gd/status/2126559130630365617" in page
    snow = (ROOT / "meme" / "snow-leopard-paws-at-you-deadlock-redraw" / "index.html").read_text()
    assert "https://memestand.com/meme/snow-leopard-paws-at-you/" in snow
    assert 'http-equiv="refresh"' in snow


def test_daily_report_links_are_capped_with_a_count():
    days = [f"2026-11-{d:02d}" for d in range(1, 31)]
    html, plain = build.trending_block({"slug": "zz-cap-test", "days": days, "best": {}}, "../../")
    assert html.count(">Daily Meme Report,") == build.REPORT_LINKS_MAX
    assert "Daily meme reports featuring it (30)" in html
    assert "Daily Meme Report, November 30, 2026" in html
    assert "Daily Meme Report, November 2, 2026" not in html
    assert f"{30 - build.REPORT_LINKS_MAX} earlier daily reports in the archive" in html
    assert 'href="../../archive/2026-11-01.html"' in html   # first-seen link is kept
    assert "Featured in 30 daily meme reports" in plain and "November 2, 2026" not in plain
    short_html, _ = build.trending_block({"slug": "zz-cap-test", "days": days[:3], "best": {}}, "../../")
    assert short_html.count(">Daily Meme Report,") == 3 and "earlier daily report" not in short_html


def main():
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print("ok", fn.__name__)
    print(f"{len(fns)} tests passed")


if __name__ == "__main__":
    main()
