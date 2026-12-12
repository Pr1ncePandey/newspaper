#!/usr/bin/env python3
"""Fill in and verify the channels of every entity in scripts/watchlist.yaml.

For each entity with a website it:
  * checks the website loads
  * reads the X, LinkedIn and Bluesky links on the organisation's own homepage
  * confirms the X handle exists and gets its exact spelling, via X's public oEmbed endpoint
    (no login, API key or scraping of x.com)
  * checks for a Bluesky account at the website's domain (e.g. @peakxv.com)
  * finds blog/news RSS feeds that have been updated in the last ~6 months

Values you've set by hand are kept; only empty fields are filled. Re-run any time:
  .venv/bin/python scripts/watchlist_check.py          (or: npm run watchlist)
  .venv/bin/python scripts/watchlist_check.py --only "Peak XV"
"""

import argparse
import html
import json
import re
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from difflib import SequenceMatcher
from pathlib import Path

import feedparser
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collectors import BSKY_PUBLIC, download, get_json  # noqa: E402

WATCHLIST = Path(__file__).resolve().parent / "watchlist.yaml"
BROWSER = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                         "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
FIELD_ORDER = ["name", "aliases", "website", "type", "status", "x", "x_candidates", "linkedin", "bluesky", "feeds", "checked"]
NOT_HANDLES = {"share", "intent", "home", "i", "search", "hashtag", "login", "signup", "explore", "widgets"}
FEED_PATHS = ["/feed", "/blog/feed", "/feed.xml", "/rss.xml", "/blog/rss.xml", "/news/feed", "/insights/feed"]
FRESH_DAYS = 180


def socials(page, base):
    """X, LinkedIn and Bluesky profile links and RSS <link> tags on a homepage."""
    out = {"x": [], "linkedin": [], "bluesky": [], "feeds": []}
    for m in re.finditer(r'https?://(?:www\.|mobile\.)?(?:twitter|x)\.com/(?:#!/)?([A-Za-z0-9_]{1,15})(?=[/?"\'#\s]|$)', page):
        h = m.group(1)
        if h.lower() not in NOT_HANDLES and h not in out["x"]:
            out["x"].append(h)
    for m in re.finditer(r'https?://(?:[a-z]{2,3}\.)?linkedin\.com/(company|school|in)/([A-Za-z0-9_\-%.]+)', page):
        url = "https://www.linkedin.com/%s/%s" % (m.group(1), m.group(2).rstrip("/"))
        if url not in out["linkedin"]:
            out["linkedin"].append(url)
    for m in re.finditer(r'https?://bsky\.app/profile/([A-Za-z0-9.\-:]+)', page):
        if m.group(1) not in out["bluesky"]:
            out["bluesky"].append(m.group(1))
    for tag in re.findall(r"<link[^>]+>", page, re.I):
        if re.search(r'type=["\']application/(rss|atom)\+xml', tag, re.I):
            href = re.search(r'href=["\']([^"\']+)', tag)
            if href and "comments" not in href.group(1):
                out["feeds"].append(urllib.parse.urljoin(base, html.unescape(href.group(1))))
    return out


def fresh_feed(url):
    """True if the URL is a feed with at least one item from the last FRESH_DAYS days."""
    try:
        f = feedparser.parse(download(url, headers=BROWSER, timeout=15))
    except Exception:
        return False
    cutoff = datetime.now(timezone.utc) - timedelta(days=FRESH_DAYS)
    for e in f.entries:
        t = e.get("published_parsed") or e.get("updated_parsed")
        if t and datetime(*t[:6], tzinfo=timezone.utc) >= cutoff:
            return True
    return False


def resemblance(handle, entity):
    """0–1: how much a handle looks like the organisation's name or domain."""
    h = re.sub(r"[^a-z0-9]", "", handle.lower())
    names = [entity["name"]] + list(entity.get("aliases") or [])
    if entity.get("website"):
        names.append(urllib.parse.urlsplit(entity["website"]).netloc.lower().replace("www.", "").split(".")[0])
    best = 0.0
    for n in names:
        n = re.sub(r"[^a-z0-9]", "", n.lower())
        for stop in ("ventures", "venture", "partners", "capital", "fund", "vc", "invest", "india", "global"):
            if n.endswith(stop) and len(n) > len(stop) + 2:
                n = n[: -len(stop)]
        core = n[:6]
        if core and core in h:
            best = max(best, 0.8)
        best = max(best, SequenceMatcher(None, h, n).ratio())
    return best


def x_exists(handle):
    """The handle's exact spelling if it exists (X oEmbed returns 404 for unknown accounts)."""
    q = urllib.parse.urlencode({"url": "https://x.com/%s" % handle, "omit_script": 1})
    try:
        data = json.loads(download("https://publish.x.com/oembed?" + q, headers=BROWSER, timeout=15))
    except Exception:
        return None
    m = re.search(r"x\.com/([A-Za-z0-9_]{1,15})", data.get("url", ""))
    return m.group(1) if m else handle


def bluesky_exists(handle):
    try:
        get_json(BSKY_PUBLIC + "app.bsky.actor.getProfile?" + urllib.parse.urlencode({"actor": handle}))
        return True
    except Exception:
        return False


def check(entity):
    e = dict(entity)
    site = e.get("website")
    if not site:
        return e
    try:
        page = download(site, headers=BROWSER, timeout=20).decode("utf-8", "replace")
        e["status"] = "ok"
    except Exception as exc:
        e["status"] = "website error: %s" % str(exc)[:80]
        e["checked"] = date.today().isoformat()
        return e
    found = socials(page, site)
    domain = re.sub(r"^www\.", "", urllib.parse.urlsplit(site).netloc.lower())

    if not e.get("x") and found["x"]:
        # Homepages also link partners and portfolio companies, so take the handle that looks
        # most like the organisation; anything else goes to x_candidates for a human to check.
        ranked = sorted(found["x"][:6], key=lambda h: -resemblance(h, e))
        for h in ranked:
            real = x_exists(h)
            time.sleep(0.3)
            if real and resemblance(real, e) >= 0.5:
                e["x"] = real
                break
            if real:
                e.setdefault("x_candidates", [])
                if real not in e["x_candidates"]:
                    e["x_candidates"].append(real)
    if not e.get("linkedin") and found["linkedin"]:
        company = [u for u in found["linkedin"] if "/company/" in u]
        e["linkedin"] = (company or found["linkedin"])[0]
    if not e.get("bluesky"):
        for h in found["bluesky"] + [domain]:
            if bluesky_exists(h):
                e["bluesky"] = h
                break
    if not e.get("feeds"):
        candidates = found["feeds"] + [site.rstrip("/") + p for p in FEED_PATHS]
        feeds = []
        for url in dict.fromkeys(candidates):
            if fresh_feed(url):
                feeds.append(url)
                break  # one good feed per site is enough
        if feeds:
            e["feeds"] = feeds
    e["checked"] = date.today().isoformat()
    return e


def ordered(e):
    out = {k: e[k] for k in FIELD_ORDER if e.get(k) not in (None, [], "")}
    out.update({k: v for k, v in e.items() if k not in out and v not in (None, [], "")})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="check only entities whose name contains this text")
    args = ap.parse_args()

    text = WATCHLIST.read_text(encoding="utf-8")
    header = text[: text.index("entities:")]
    entities = yaml.safe_load(text)["entities"]
    todo = [i for i, e in enumerate(entities) if not args.only or args.only.lower() in e["name"].lower()]
    with ThreadPoolExecutor(max_workers=8) as pool:
        for i, result in zip(todo, pool.map(check, [entities[i] for i in todo])):
            entities[i] = result

    lines = [header + "entities:"]
    for e in entities:
        dumped = yaml.safe_dump([ordered(e)], sort_keys=False, allow_unicode=True, width=200)
        lines.append("  " + dumped.rstrip("\n").replace("\n", "\n  "))
    WATCHLIST.write_text("\n".join(lines) + "\n", encoding="utf-8")

    ok = [e for e in entities if e.get("status") == "ok"]
    print("Checked %d entities: %d websites ok, %d X handles, %d LinkedIn, %d Bluesky, %d with feeds" % (
        len(todo), len(ok), sum(bool(e.get("x")) for e in entities), sum(bool(e.get("linkedin")) for e in entities),
        sum(bool(e.get("bluesky")) for e in entities), sum(bool(e.get("feeds")) for e in entities)))
    for e in entities:
        if e.get("status", "ok") != "ok":
            print("  ! %s: %s" % (e["name"], e["status"]), file=sys.stderr)


if __name__ == "__main__":
    main()
