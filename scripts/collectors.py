"""Collectors: one per kind of source. Each turns a source from sources.yaml into a list of
normalised items:

  {title, link, summary, published (aware datetime), publisher (optional),
   engagement (int, optional), engagement_label (str, optional), discussion (url, optional),
   buzz (float, optional: engagement on a log scale, used in ranking),
   image (url, optional: only from official sources, see `official` in sources.yaml)}

`link` is the thing the story is about (the article a post links to, when there is one),
so items from different platforms that share a link can be merged into one story.

Only official, public APIs and feeds are used. Collectors that need credentials read them
from the environment (or a git-ignored .env file) and are skipped when they're missing.
"""

import gzip
import html
import json
import math
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import feedparser

USER_AGENT = "Mozilla/5.0 (compatible; TechCalorieReader/0.3; RSS reader)"
MAX_ITEMS_PER_FEED = 60
GOOGLE_NEWS_LOCK = threading.Lock()
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Skip(Exception):
    """A source that can't run right now for an expected reason (e.g. no credentials)."""


# ───────────────────────── helpers ─────────────────────────

def load_env():
    """Read KEY=value lines from .env into os.environ (without overriding real env vars)."""
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


class _Redirect308(urllib.request.HTTPRedirectHandler):
    """Python 3.9's urllib doesn't follow 308 Permanent Redirect (3.11+ does)."""

    def http_error_308(self, req, fp, code, msg, headers):
        return self.http_error_301(req, fp, 301, msg, headers)


_opener = urllib.request.build_opener(_Redirect308)


def _curl(url, headers, timeout):
    """Fallback for sites the system Python can't talk to (old TLS library, slow servers)."""
    cmd = ["curl", "-sSL", "--compressed", "--max-time", str(timeout * 2), "--fail"]
    for k, v in headers.items():
        cmd += ["-H", "%s: %s" % (k, v)]
    return subprocess.run(cmd + [url], capture_output=True, check=True, timeout=timeout * 2 + 5).stdout


def download(url, headers=None, data=None, timeout=20):
    h = {"User-Agent": USER_AGENT}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h, data=data)
    try:
        with _opener.open(req, timeout=timeout) as resp:
            body = resp.read()
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
        retryable = "SSL" in str(exc) or "timed out" in str(exc) or "closed connection" in str(exc)
        if data is not None or not retryable or isinstance(exc, urllib.error.HTTPError):
            raise
        try:
            body = _curl(url, h, timeout)
        except subprocess.CalledProcessError as cexc:
            raise ValueError("curl: %s" % cexc.stderr.decode("utf-8", "replace").strip()[:100]) from exc
    if body[:2] == b"\x1f\x8b":  # some servers gzip without being asked
        body = gzip.decompress(body)
    return body


def get_json(url, headers=None, data=None):
    return json.loads(download(url, headers=headers, data=data))


def clean(text, limit=400):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(re.sub(r"\s+", " ", text)).strip()
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


def parse_time(value):
    if not value:
        return None
    try:
        d = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def buzz(points, scale):
    """Engagement on a log scale: 10 → 1x scale, 100 → 2x, 1000 → 3x."""
    return round(scale * math.log10(1 + max(points or 0, 0)), 2)


def headline(text, limit=180):
    """A headline for a social post: its first sentence or line, trimmed."""
    text = re.sub(r"https?://\S+", "", text or "").strip()
    first = re.split(r"(?<=[.!?])\s|\n", text, maxsplit=1)[0].strip() or text
    return first if len(first) <= limit else first[: limit - 1].rsplit(" ", 1)[0] + "…"


# ───────────────────────── RSS / Atom ─────────────────────────

def _is_image(url):
    return bool(url) and url.startswith(("http://", "https://")) and not re.search(r"\.(mp4|webm|mov|gif)(\?|$)", url, re.I)


def feed_image(entry):
    """The picture a feed attaches to an entry: media:content / media:thumbnail, an image
    enclosure, or the first <img> in its content. Read from the feed only, never the page."""
    for m in entry.get("media_content") or []:
        if m.get("medium") == "image" or (m.get("type") or "").startswith("image/") or \
                (not m.get("type") and not m.get("medium")):
            if _is_image(m.get("url")):
                return m["url"]
    for m in entry.get("media_thumbnail") or []:
        if _is_image(m.get("url")):
            return m["url"]
    for link in entry.get("links") or []:
        if (link.get("type") or "").startswith("image/") and _is_image(link.get("href")):
            return link["href"]
    body = " ".join(c.get("value", "") for c in entry.get("content") or []) + (entry.get("summary") or "")
    m = re.search(r"<img[^>]+src=[\"']([^\"']+)", body)
    if m:
        url = urllib.parse.urljoin(entry.get("link") or "", html.unescape(m.group(1)))
        if _is_image(url):
            return url
    return None


def collect_rss(source, since):
    url = source["url"]
    if "news.google.com" in url:
        # Google News rate-limits bursts: one request at a time, spaced out, one retry on 429.
        with GOOGLE_NEWS_LOCK:
            time.sleep(1.5)
            try:
                body = download(url)
            except urllib.error.HTTPError as exc:
                if exc.code != 429:
                    raise
                time.sleep(10)
                body = download(url)
    else:
        body = download(url)
    feed = feedparser.parse(body)
    if not feed.entries and feed.bozo:
        raise ValueError("unparseable feed: %s" % feed.bozo_exception)
    items = []
    for e in feed.entries[:MAX_ITEMS_PER_FEED]:
        t = e.get("published_parsed") or e.get("updated_parsed")
        title = clean(e.get("title"), 300)
        src = e.get("source")
        if src:  # Google News appends " - Publisher" to titles
            title = re.sub(r"\s+-\s+[^-]+$", "", title)
        summary = clean(e.get("summary") or e.get("description"))
        if summary.lower().startswith(title.lower()[:40]):
            summary = ""  # Google News "summaries" just repeat the headline
        items.append({
            "title": title,
            "link": e.get("link"),
            "summary": summary,
            "published": datetime(*t[:6], tzinfo=timezone.utc) if t else None,
            "publisher": src.get("title") if src else None,
            # Pictures only from a company's, lab's or government's own feed, never news outlets'.
            "image": feed_image(e) if source.get("official") else None,
        })
    return items


# ───────────────────────── Hacker News (Algolia API) ─────────────────────────

def collect_hn(source, since):
    """Stories above a points threshold since the last issue, optionally matching a query."""
    params = {
        "tags": "story",
        "numericFilters": "points>=%d,created_at_i>%d" % (source.get("min_points", 100), since.timestamp()),
        "hitsPerPage": source.get("limit", 100),
    }
    if source.get("query"):
        params["query"] = source["query"]
    data = get_json("https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode(params))
    items = []
    for h in data.get("hits", []):
        thread = "https://news.ycombinator.com/item?id=%s" % h["objectID"]
        points, comments = h.get("points") or 0, h.get("num_comments") or 0
        items.append({
            "title": clean(h.get("title"), 300),
            "link": h.get("url") or thread,
            "summary": "",
            "published": parse_time(h.get("created_at")),
            "publisher": "Hacker News",
            "engagement": points,
            "engagement_label": "HN %d points, %d comments" % (points, comments),
            "discussion": thread,
            "buzz": buzz(points, 2.0),
        })
    return items


# ───────────────────────── Bluesky ─────────────────────────

BSKY_PUBLIC = "https://public.api.bsky.app/xrpc/"


def _bsky_post_item(post, min_likes):
    record = post.get("record") or {}
    text = record.get("text") or ""
    likes, reposts = post.get("likeCount") or 0, post.get("repostCount") or 0
    author = post.get("author") or {}
    handle = author.get("handle", "")
    rkey = post.get("uri", "").rsplit("/", 1)[-1]
    post_url = "https://bsky.app/profile/%s/post/%s" % (handle, rkey)
    embed = post.get("embed") or {}
    external = embed.get("external") or (embed.get("media") or {}).get("external") or {}
    link = external.get("uri")
    if not link and likes < min_likes:
        return None  # chatter without a link needs real traction to count
    title = external.get("title") if link and external.get("title") else headline(text)
    return {
        "title": clean(title, 300),
        "link": link or post_url,
        "summary": clean(text if link else external.get("description") or text),
        "published": parse_time(record.get("createdAt") or post.get("indexedAt")),
        "publisher": "%s (Bluesky)" % (author.get("displayName") or handle),
        "engagement": likes + 2 * reposts,
        "engagement_label": "Bluesky %d likes, %d reposts" % (likes, reposts),
        "discussion": post_url,
        "buzz": buzz(likes + 2 * reposts, 1.5),
    }


def _bsky_author(handle, since, min_likes):
    params = urllib.parse.urlencode({"actor": handle, "limit": 40, "filter": "posts_no_replies"})
    data = get_json(BSKY_PUBLIC + "app.bsky.feed.getAuthorFeed?" + params)
    items = []
    for f in data.get("feed", []):
        if f.get("reason"):  # a repost of someone else
            continue
        item = _bsky_post_item(f.get("post") or {}, min_likes)
        if item and item["published"] and item["published"] >= since:
            items.append(item)
    return items


def collect_bluesky(source, since):
    """Recent posts from a list of accounts (public API, no login needed)."""
    items, errors = [], []
    for handle in source.get("accounts", []):
        try:
            items += _bsky_author(handle, since, source.get("min_likes", 25))
        except Exception as exc:  # one bad handle shouldn't sink the rest
            errors.append("%s: %s" % (handle, exc))
    if errors and not items:
        raise ValueError("; ".join(errors)[:200])
    return items


_bsky_session = {}


def collect_bluesky_search(source, since):
    """Top posts matching search queries. Bluesky search needs a (free) account: set
    BSKY_HANDLE and BSKY_APP_PASSWORD (an app password from Settings → App passwords)."""
    handle, password = os.environ.get("BSKY_HANDLE"), os.environ.get("BSKY_APP_PASSWORD")
    if not handle or not password:
        raise Skip("needs BSKY_HANDLE and BSKY_APP_PASSWORD in .env")
    if "jwt" not in _bsky_session:
        session = get_json(
            "https://bsky.social/xrpc/com.atproto.server.createSession",
            headers={"Content-Type": "application/json"},
            data=json.dumps({"identifier": handle, "password": password}).encode(),
        )
        _bsky_session["jwt"] = session["accessJwt"]
    auth = {"Authorization": "Bearer %s" % _bsky_session["jwt"]}
    items = []
    for q in source.get("queries", []):
        params = urllib.parse.urlencode({
            "q": q, "sort": "top", "limit": 50, "lang": "en",
            "since": since.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        })
        data = get_json("https://bsky.social/xrpc/app.bsky.feed.searchPosts?" + params, headers=auth)
        for post in data.get("posts", []):
            item = _bsky_post_item(post, source.get("min_likes", 25))
            if item:
                items.append(item)
    return items


# ───────────────────────── Builders' radar ─────────────────────────

def collect_hf_models(source, since):
    """Trending models on Hugging Face (what builders are downloading right now)."""
    data = get_json("https://huggingface.co/api/models?sort=trendingScore&limit=%d" % source.get("limit", 20))
    now = datetime.now(timezone.utc)
    items = []
    for m in data:
        score, likes = m.get("trendingScore") or 0, m.get("likes") or 0
        task = (m.get("pipeline_tag") or "model").replace("-", " ")
        items.append({
            "title": "Trending on Hugging Face: %s" % m["id"],
            "link": "https://huggingface.co/%s" % m["id"],
            "summary": "%s · %d likes · trending score %d" % (task, likes, score),
            "published": parse_time(m.get("createdAt")) if parse_time(m.get("createdAt")) and parse_time(m.get("createdAt")) >= since else now,
            "publisher": "Hugging Face",
            "engagement": score,
            "engagement_label": "HF trending score %d" % score,
            "buzz": buzz(score, 1.5),
        })
    return items


def collect_hf_papers(source, since):
    """Hugging Face Daily Papers: the research the community upvoted."""
    data = get_json("https://huggingface.co/api/daily_papers?limit=%d" % source.get("limit", 50))
    items = []
    for p in data:
        paper = p.get("paper") or {}
        upvotes = paper.get("upvotes") or 0
        if upvotes < source.get("min_upvotes", 10):
            continue
        items.append({
            "title": clean(paper.get("title"), 300),
            "link": "https://huggingface.co/papers/%s" % paper.get("id"),
            "summary": clean(paper.get("summary") or paper.get("ai_summary"), 300),
            "published": parse_time(p.get("publishedAt") or paper.get("publishedAt")),
            "publisher": "Hugging Face Papers",
            "engagement": upvotes,
            "engagement_label": "HF %d upvotes" % upvotes,
            "buzz": buzz(upvotes, 1.5),
            "image": p.get("thumbnail") if _is_image(p.get("thumbnail")) else None,  # HF's own card
        })
    return items


SPAM_REPO = re.compile(r"uncensored|nsfw|crack|keygen|free-?download|hack-?tool|cheat|onlyfans|telegram-?bot", re.I)


def collect_github(source, since):
    """New repositories gaining stars fast (GitHub search API, no login needed: 10 calls/minute)."""
    items = []
    for q in source.get("queries", ["topic:llm"]):
        query = "%s created:>%s stars:>=%d" % (q, since.strftime("%Y-%m-%d"), source.get("min_stars", 200))
        params = urllib.parse.urlencode({"q": query, "sort": "stars", "order": "desc", "per_page": 20})
        data = get_json("https://api.github.com/search/repositories?" + params,
                        headers={"Accept": "application/vnd.github+json"})
        for r in data.get("items", []):
            owner = r["full_name"].split("/")[0].lower()
            if not r.get("description") or SPAM_REPO.search(r["full_name"] + " " + r["description"]):
                continue
            if owner in {o.lower() for o in source.get("exclude_owners", [])} or r["name"].lower().startswith("awesome"):
                continue  # link lists and accounts known for star farming
            stars = r.get("stargazers_count") or 0
            items.append({
                "title": "%s: %s" % (r["full_name"], clean(r["description"], 200)),
                "link": r["html_url"],
                "summary": "%s · %d stars since %s" % (r.get("language") or "code", stars, r["created_at"][:10]),
                "published": parse_time(r.get("created_at")),
                "publisher": "GitHub",
                "engagement": stars,
                "engagement_label": "GitHub %d stars" % stars,
                "buzz": buzz(stars, 1.0),
                "image": "https://opengraph.githubassets.com/1/%s" % r["full_name"],  # GitHub's own card
            })
    return items


# ───────────────────────── Watchlist ─────────────────────────

WATCHLIST = Path(__file__).resolve().parent / "watchlist.yaml"


def load_watchlist():
    import yaml  # local import: collectors otherwise only needs feedparser
    if not WATCHLIST.exists():
        return []
    return (yaml.safe_load(WATCHLIST.read_text(encoding="utf-8")) or {}).get("entities", [])


def collect_watchlist_news(source, since):
    """Google News searches for watched names, a few names per query."""
    names = [e["name"] for e in load_watchlist() if source.get("types") is None or e.get("type") in source["types"]]
    context = source.get("context", "startup OR funding OR invests OR raises OR fund")
    days = max(1, min(30, (datetime.now(timezone.utc) - since).days + 1))
    size = source.get("batch", 8)
    items, errors = [], []
    for i in range(0, len(names), size):
        q = "(%s) (%s) when:%dd" % (" OR ".join('"%s"' % n for n in names[i:i + size]), context, days)
        url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
            {"q": q, "hl": "en-IN", "gl": "IN", "ceid": "IN:en"})
        try:
            items += collect_rss({"url": url}, since)
        except Exception as exc:
            errors.append(str(exc))
    if errors and not items:
        raise ValueError("; ".join(errors)[:200])
    return items


def collect_watchlist_feeds(source, since):
    """Blog/news feeds found on watched organisations' websites (see watchlist_check.py)."""
    items, errors = [], []
    for e in load_watchlist():
        for url in e.get("feeds") or []:
            try:
                for it in collect_rss({"url": url, "official": True}, since):  # the firm's own blog
                    it["publisher"] = it.get("publisher") or e["name"]
                    items.append(it)
            except Exception as exc:
                errors.append("%s: %s" % (e["name"], exc))
    if errors and not items:
        raise ValueError("; ".join(errors)[:200])
    return items


COLLECTORS = {
    "watchlist_news": collect_watchlist_news,
    "watchlist_feeds": collect_watchlist_feeds,
    "rss": collect_rss,
    "hn": collect_hn,
    "bluesky": collect_bluesky,
    "bluesky_search": collect_bluesky_search,
    "hf_models": collect_hf_models,
    "hf_papers": collect_hf_papers,
    "github": collect_github,
}


def collect(source, since):
    """Run a source's collector. Returns (source, items, error, skipped)."""
    try:
        return source, COLLECTORS[source.get("type", "rss")](source, since), None, False
    except Skip as exc:
        return source, [], str(exc), True
    except Exception as exc:  # network errors, HTTP 403/404/429, timeouts, bad data
        return source, [], str(exc), False


def url_key(url):
    """A link normalised for matching: no scheme, www, tracking query or trailing slash."""
    if not url:
        return ""
    p = urllib.parse.urlsplit(url.strip())
    host = p.netloc.lower().removeprefix("www.") if hasattr(str, "removeprefix") else re.sub(r"^www\.", "", p.netloc.lower())
    query = "&".join(q for q in p.query.split("&") if q and not re.match(r"(utm_|ref=|ref_src|src=|fbclid|gclid|mc_)", q))
    path = re.sub(r"/(amp/?)?$", "", p.path)
    return host + path + ("?" + query if query else "")
