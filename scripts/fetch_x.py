#!/usr/bin/env python3
"""Fetch the text of X posts listed in inbox/x.md, using X's public oEmbed endpoint.

No login, API key or scraping: publish.x.com/oembed is X's official embed service and
returns a public post's author, text and date. Writes drafts/x-<date>.md and .json.

Usage: .venv/bin/python scripts/fetch_x.py
"""

import html
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "inbox" / "x.md"
DRAFTS = ROOT / "drafts"
IST = timezone(timedelta(hours=5, minutes=30))
POST_URL = re.compile(r"https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/(\w+)/status/(\d+)[^\s|]*")
HEADINGS = {"spotted on x": "spotted", "news tips": "tips", "used": "used"}


def parse_inbox():
    items, section = [], None
    for raw in INBOX.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("## "):
            section = HEADINGS.get(line[3:].strip().lower())
            continue
        m = POST_URL.search(line)
        if not m or section not in ("spotted", "tips"):
            continue
        note = line.split("|", 1)[1].strip() if "|" in line else ""
        items.append({"section": section, "handle": m.group(1), "id": m.group(2),
                      "url": "https://x.com/%s/status/%s" % (m.group(1), m.group(2)), "note": note})
    return items


def oembed(url):
    q = urllib.parse.urlencode({"url": url, "omit_script": 1, "dnt": "true"})
    req = urllib.request.Request("https://publish.x.com/oembed?" + q, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def text_from_embed(embed_html):
    p = re.search(r"<p[^>]*>(.*?)</p>", embed_html, re.S)
    text = p.group(1) if p else ""
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"<a [^>]*>(pic\.(?:twitter|x)\.com/\w+)</a>", r"[media: \1]", text)
    text = re.sub(r"<[^>]+>", "", text)
    date = re.findall(r"<a [^>]*>([A-Z][a-z]+ \d{1,2}, \d{4})</a>", embed_html)
    return html.unescape(text).strip(), (date[-1] if date else "")


def main():
    items = parse_inbox()
    for it in items:
        try:
            data = oembed(it["url"])
            it["author"] = data.get("author_name", "")
            it["text"], it["date"] = text_from_embed(data.get("html", ""))
            it["error"] = None
        except Exception as exc:  # deleted/protected posts return 404/403
            it.update(author="", text="", date="", error=str(exc))

    DRAFTS.mkdir(exist_ok=True)
    stem = "x-%s" % datetime.now(IST).strftime("%Y-%m-%d")
    (DRAFTS / (stem + ".json")).write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Posts from the X inbox", ""]
    for section, title in (("spotted", "Spotted on X"), ("tips", "News tips")):
        lines += ["## %s" % title, ""]
        for it in [i for i in items if i["section"] == section]:
            if it["error"]:
                lines += ["- %s: **could not fetch** (%s). Deleted, protected, or a bad link?" % (it["url"], it["error"]), ""]
                continue
            lines += ["- **%s (@%s)**, %s: %s" % (it["author"], it["handle"], it["date"], it["url"])]
            lines += ["  > " + l for l in it["text"].splitlines() if l.strip()]
            if it["note"]:
                lines.append("  Editor's note: %s" % it["note"])
            lines.append("")
    (DRAFTS / (stem + ".md")).write_text("\n".join(lines) + "\n", encoding="utf-8")
    ok = sum(1 for i in items if not i["error"])
    print("Wrote drafts/%s.md: %d/%d posts fetched (%d spotted, %d tips)" % (
        stem, ok, len(items), sum(i["section"] == "spotted" for i in items), sum(i["section"] == "tips" for i in items)))


if __name__ == "__main__":
    main()
