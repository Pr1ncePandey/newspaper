#!/usr/bin/env python3
"""Collect and rank candidate stories for the next issue of Tech Calorie.

Reads ~75 RSS/Atom feeds listed in scripts/sources.yaml, keeps items published since the
day before the last issue, merges the same story covered by several outlets, decides for each story
whether it's Indian or global and which section it belongs to, ranks everything, and
picks a suggested line-up that follows the editorial mix:

  * Startups, funding, policy: Indian stories only
  * AI: ~70% global, ~30% Indian (all global if there's no Indian AI news)

Writes:
  drafts/news-<date>.md    the digest: suggested line-up first, then more candidates
  drafts/news-<date>.json  every story with its scores, machine-readable

Usage:
  .venv/bin/python scripts/fetch_news.py                 # since the day before the latest published issue
  .venv/bin/python scripts/fetch_news.py --since 2026-12-08
  .venv/bin/python scripts/fetch_news.py --days 4
"""

import argparse
import json
import math
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

import yaml

from collectors import collect, load_env, load_watchlist, url_key

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "scripts" / "sources.yaml"
ISSUES_DIR = ROOT / "src" / "content" / "issues"
DRAFTS_DIR = ROOT / "drafts"
IST = timezone(timedelta(hours=5, minutes=30))

BUCKETS = [
    ("ai_global", "AI: Global"),
    ("ai_india", "AI: India"),
    ("startups", "Startup Pulse (India)"),
    ("funding", "Funding rounds (India)"),
    ("policy", "Policy Watch (India)"),
    ("reads", "One Thing to Read: candidates"),
    ("radar", "Builders' radar: trending models, papers, repos, launches"),
    ("roundups", "Weekly funding round-ups (for the total line)"),
]
RAISE = re.compile(r"\b(raises?|raised|raising|secures?|secured|bags|nets|funding|invests?|invested|backs|"
                   r"leads?|led|round|series [a-f]|seed|pre-seed|pre-series|first close|final close|corpus)\b", re.I)
NOT_A_ROUND = re.compile(r"\b(anchor|ipo|block deal|stake sale|sells?|offloads?|year in review|q[1-4]|h[12]|fy\d\d|"
                         r"revenue|profit|loss|market cap|shares?)\b", re.I)
VALUATION = re.compile(r"\b(?:at|valued at|valuation of|post-money of)\s+(?:a\s+)?(?:\$|us\$|₹|rs\.?)\s?[\d.,]+\s?"
                       r"(?:mn|million|bn|billion|cr|crore|b|m)?\s*(?:valuation)?", re.I)
# Headline words that many unrelated stories share, so they never identify one.
FILLER = set("""led lead leads raises raise raised secures closes invests invested launches becomes update ipo ipos
first day fund funds deal deals market markets trends investment investments investor investors group tech new-age
ipo-bound chief officer stake profit revenue silicon valley exclusive now data one can help big biggest year era
u.s china chinese san francisco""".split())
RAISED = re.compile(r"\b(raises?|raised|secures?|secured|bags|nets|gets|lands|closes)\b", re.I)
RARE_DF = 12  # an entity in at most this many headlines this period counts as distinctive
STOPWORDS = set("""a an the and or of to in on for with from by at as is are was were be been its it this that
new says said report reports after over into amid how why what who will can may could would india indian
startup startups ai mn bn cr crore million billion rs inr usd funding raises raised round series""".split())


# ───────────────────────── loading ─────────────────────────

def latest_issue_date():
    """Date in the frontmatter of the newest non-draft issue, or None."""
    latest = None
    for path in ISSUES_DIR.glob("*.md"):
        m = re.match(r"---\n(.*?)\n---", path.read_text(encoding="utf-8"), re.S)
        if not m:
            continue
        meta = yaml.safe_load(m.group(1)) or {}
        d = meta.get("date")
        if meta.get("draft") or d is None:
            continue
        if not isinstance(d, datetime):
            d = datetime.fromisoformat(str(d))
        if d.tzinfo is None:
            d = d.replace(tzinfo=IST)
        latest = d if latest is None or d > latest else latest
    return latest


# ───────────────────────── text helpers ─────────────────────────

@lru_cache(maxsize=None)
def keyword_re(word):
    """Matches from the start of a word: "regulat" finds "regulation", but "agi" doesn't find "magic".
    Short keywords and ones with a trailing space must be the whole word (a plural is fine)."""
    stem = word.strip()
    whole = len(stem) <= 4 or word.endswith(" ")
    return re.compile(r"(?<!\w)%s%s" % (re.escape(stem), r"(?:e?s)?(?!\w)" if whole else ""), re.I)


def matches(text, words):
    return [w for w in words if keyword_re(w).search(text)]


def normalise_title(title):
    title = title.lower()
    title = re.sub(r"\s+[-|–]\s+[^-|–]+$", "", title)  # drop " - Publisher" suffix
    return re.sub(r"[^a-z0-9₹$ ]+", " ", title).strip()


def entities(title, ignore=frozenset()):
    """Distinctive words: capitalised names and money-like numbers (not years), minus filler and `ignore`."""
    words = re.findall(r"[A-Z][\w&.-]+|\d[\d.,]*", title)
    out = set()
    for w in words:
        w = w.lower().strip(".,")
        if w in STOPWORDS or w in FILLER or w in ignore or re.fullmatch(r"(19|20)\d\d|fy\d+|[hq]\d", w) or len(w) < 2:
            continue
        out.add(w)
    return out


def raiser(title, ignore=frozenset()):
    """Names before the verb in "Fintech startup Foo raises $5 Mn", in order: who raised the money."""
    verb = RAISED.search(title)
    names = entities(title[:verb.start()], ignore) if verb else ()
    return sorted((n for n in names if n[0].isalpha()), key=title.lower().rfind)


def same_story(a, b, df):
    x, y = a["amount_usd_mn"], b["amount_usd_mn"]
    ra, rb = a["_raiser"], b["_raiser"]
    if x and y and ra and rb:  # two funding rounds: the company and the sum decide
        if ra[-1] not in rb and rb[-1] not in ra:
            return False
        if abs(x - y) <= 0.1 * max(x, y):  # ₹ and $ figures for one round differ a little
            return True
    if SequenceMatcher(None, a["_key"], b["_key"]).ratio() > 0.78:
        return True
    ta, tb = set(a["_key"].split()) - STOPWORDS, set(b["_key"].split()) - STOPWORDS
    if ta and tb and len(ta & tb) / len(ta | tb) > 0.55:
        return True
    if not ta or not tb or len(ta & tb) / min(len(ta), len(tb)) < 0.4:
        return False  # sharing a name or two isn't enough when the rest of the headline differs
    if x and y and abs(x - y) > 0.5 * max(x, y):
        return False  # same people, very different sums: a different deal
    shared = a["_ent"] & b["_ent"]
    names = [s for s in shared if s[0].isalpha()]
    numbers = [s for s in shared if s[0].isdigit()]
    # A shared amount plus two shared names ("Oolka", "Bessemer", "45") is the same deal.
    if len(names) >= 2 and numbers:
        return True
    # Names this period's news rarely mentions ("GPT-6.3", "Astra") identify a story; common ones
    # ("Nvidia", "OpenAI") don't, because many different stories share them.
    # Names with a version number ("gpt-6.3", "qwen4") pin down a story however often they appear.
    rare = [n for n in names if df.get(n, 0) <= df.get("__rare__", RARE_DF) or re.search(r"[a-z]-?\d", n)]
    return len(rare) >= 2 or (len(rare) >= 1 and len(names) >= 3)


AMOUNT = re.compile(
    r"(?:(\$|us\$|usd|₹|rs\.?|inr)\s?([\d][\d,]*(?:\.\d+)?)\s?(mn|million|m\b|bn|billion|b\b|cr|crore|lakh|k\b)?)",
    re.I,
)


def round_usd_mn(title, summary, inr_per_usd):
    """Size of a funding round named in the headline, in USD millions, or None if this isn't a round.

    Uses the first amount in the title after removing "at $X valuation" phrases, so a
    $100 Mn round at a $570 Mn valuation counts as $100 Mn.
    """
    if not RAISE.search(title) or NOT_A_ROUND.search(title):
        return None
    amount = money_usd_mn(VALUATION.sub(" ", title), inr_per_usd, first=True)
    if amount is None and not re.search(r"\d", title):
        amount = money_usd_mn(VALUATION.sub(" ", summary[:200]), inr_per_usd, first=True)
    return amount


def money_usd_mn(text, inr_per_usd, first=False):
    """Largest (or first) money amount mentioned in the text, in USD millions (None if no amount)."""
    best = None
    for cur, num, unit in AMOUNT.findall(text):
        try:
            value = float(num.replace(",", ""))
        except ValueError:
            continue
        unit = (unit or "").lower()
        inr = cur.lower() in ("₹", "rs", "rs.", "inr")
        if unit in ("bn", "billion", "b"):
            usd = value * 1000
        elif unit in ("mn", "million", "m"):
            usd = value
        elif unit in ("cr", "crore"):
            usd = value * 1e7 / inr_per_usd / 1e6
        elif unit == "lakh":
            usd = value * 1e5 / inr_per_usd / 1e6
        elif unit == "k":
            usd = value / 1000
        else:
            usd = value / inr_per_usd / 1e6 if inr else value / 1e6
        if inr and unit in ("bn", "billion", "b", "mn", "million", "m"):
            usd /= inr_per_usd
        if usd > 20000:  # >$20 Bn is a market figure, not a round
            continue
        if first:
            return usd
        best = usd if best is None or usd > best else best
    return best


# ───────────────────────── classification & ranking ─────────────────────────

def classify(story, source, cfg):
    """Return (bucket, is_india) or (None, _) to drop the story."""
    text = story["_text"]
    hits = story["hits"]
    is_india = story["india_text"] = bool(cfg["_india_re"].search(text))
    category = source.get("category", "ai")
    is_ai = bool(hits["ai"])
    story["is_ai"], story["is_startup"] = is_ai, bool(hits["startups"] or hits["startup_core"])
    if source.get("assume_india") and not (is_ai and not hits["startups"] and not hits["funding"]):
        is_india = True  # dedicated Indian startup outlets: their startup stories are Indian
    if category == "analysis":
        return "reads", is_india
    if category == "radar":
        return "radar", is_india
    if is_india and re.search(cfg["_roundup_re"], story["title"], re.I) and (hits["funding"] or hits["startups"]):
        return "roundups", True

    is_funding = story["amount_usd_mn"] is not None
    is_startup = bool(hits["startups"]) or is_funding
    is_policy = bool(hits["policy"])

    if is_india and is_funding:
        return "funding", True
    if category == "policy" or (is_policy and not is_ai and not is_startup):
        return ("policy", True) if is_india else (None, False)
    if is_ai and (category == "ai" or not is_startup):
        return ("ai_india" if is_india else "ai_global"), is_india
    if is_india and (is_startup or category in ("startups", "funding")):
        return "startups", True
    if is_ai:
        return ("ai_india" if is_india else "ai_global"), is_india
    return None, is_india  # global non-AI startup news is out of scope


def rank(story, now):
    publishers = 1 + len(story["also"])
    r = 4.0 * (publishers - 1)                      # covered by several outlets → important
    r += 2.0 * story["weight"]                      # best source that carried it
    r += min(story["relevance"], 5)                 # keyword relevance, capped
    if "Techmeme" in story["feeds"]:
        r += 5                                       # human-curated top tech story
    if story["amount_usd_mn"] and story["bucket"] in ("funding", "startups"):
        r += 2.0 * math.log10(1 + story["amount_usd_mn"])  # bigger rounds rank higher
    age_h = (now - datetime.fromisoformat(story["published"])).total_seconds() / 3600
    r += max(0.0, 2.0 - age_h / 48)                 # small freshness bonus
    if story["bucket"] == "policy" and (story["is_ai"] or story["is_startup"]):
        r += 4                                       # policy that touches AI or startups matters most
    r += min(story["buzz"], 8.0)                  # attention on HN, Bluesky, Hugging Face, GitHub
    if story["watch"]:
        r += 3                                       # mentions someone on the watchlist
    r -= 8.0 * len(story["noise"])
    return round(r, 1)


# ───────────────────────── main ─────────────────────────

def load_config():
    cfg = yaml.safe_load(SOURCES.read_text(encoding="utf-8"))
    words = sorted((re.escape(m) for m in cfg["india_markers"] if m != "₹"), key=len, reverse=True)
    cfg["_india_re"] = re.compile(r"₹|(?<![\w])(?:%s)(?![\w])" % "|".join(words), re.I)
    cfg["_roundup_re"] = "|".join(re.escape(x) for x in cfg.get("roundup_patterns", []))
    return cfg


def generic_names(cfg, watch_names):
    """Investors, places and sector words: they appear in headlines about many different companies."""
    phrases = list(watch_names) + cfg["india_markers"] + cfg["keywords"]["funding"] + cfg["keywords"]["startups"]
    words = {w.lower().strip(".,") for p in phrases for w in p.split()}
    return words | {w + "-based" for w in words}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", help="YYYY-MM-DD (IST). Default: the day before the latest published issue.")
    ap.add_argument("--days", type=int, help="Look back this many days instead of --since.")
    ap.add_argument("--more", type=int, default=15, help="Extra candidates listed per section after the picks.")
    args = ap.parse_args()

    cfg = load_config()
    mix = cfg["mix"]
    keywords = cfg["keywords"]
    excluded = {x.lower() for x in cfg.get("exclude_publishers", [])}
    # Watchlist names (and aliases) to tag and boost stories that mention them. Case-sensitive,
    # whole words, so "Accel" doesn't match "accelerate".
    watch_names = {}
    for e in load_watchlist():
        for n in [e["name"]] + list(e.get("aliases") or []):
            watch_names[n] = e["name"]
    watch_re = re.compile(r"(?<![\w])(%s)(?![\w])" % "|".join(
        re.escape(n) for n in sorted(watch_names, key=len, reverse=True))) if watch_names else None
    ignore = generic_names(cfg, watch_names)
    sources = [s for s in cfg["sources"] if not s.get("disabled")]

    now = datetime.now(IST)
    if args.days:
        since = now - timedelta(days=args.days)
    elif args.since:
        since = datetime.fromisoformat(args.since).replace(tzinfo=IST)
    else:
        # A day of overlap, because an issue is usually written the day before its date.
        latest = latest_issue_date()
        since = latest - timedelta(days=1) if latest else now - timedelta(days=4)

    load_env()
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(lambda src: collect(src, since), sources))

    health, stories = [], []
    for source, items, error, skipped in results:
        kept = 0
        for it in items:
            title, link, published = it.get("title"), it.get("link"), it.get("published")
            if not title or not link or published is None:
                continue
            if published < since or published > now + timedelta(hours=1):
                continue
            publisher = it.get("publisher") or source["name"]
            if publisher.lower() in excluded:
                continue
            summary = it.get("summary") or ""
            text = title + " " + summary
            hits = {g: matches(text, words) for g, words in keywords.items()}
            f = source.get("filter")
            if f:
                groups = list(keywords) if f is True else f
                if not any(hits[g] for g in groups):
                    continue
            social = []
            if it.get("engagement_label"):
                social.append({"label": it["engagement_label"], "link": it.get("discussion") or link})
            story = {
                "title": title, "link": link, "publisher": publisher, "feeds": [source["name"]],
                "published": published.astimezone(IST).isoformat(timespec="minutes"),
                "summary": summary, "weight": source.get("weight", 2), "hits": hits,
                "relevance": sum(len(v) for v in hits.values()),
                "noise": matches(title, cfg.get("noise", [])),
                "amount_usd_mn": round_usd_mn(title, summary, mix["inr_per_usd"]),
                "buzz": it.get("buzz") or 0.0, "social": social,
                "is_social": bool(it.get("engagement_label")),
                "watch": sorted({watch_names[m] for m in watch_re.findall(title + " " + summary)}) if watch_re else [],
                "image": it.get("image"), "image_credit": publisher if it.get("image") else None,
                "_text": text,
            }
            story["bucket"], story["india"] = classify(story, source, cfg)
            if story["bucket"] is None:
                continue
            stories.append(story)
            kept += 1
        health.append((source["name"], len(items), kept, "skipped: " + error if skipped else error))

    # Merge duplicates. The copy from the highest-weight source becomes primary;
    # the others become "also covered by". The primary copy decides an AI story's section.
    df = {"__rare__": max(RARE_DF, len(stories) // 60)}  # "rare" scales with how much news there is
    for s in stories:
        for e in entities(s["title"], ignore):
            df[e] = df.get(e, 0) + 1
    merged = []
    for s in sorted(stories, key=lambda s: (-s["weight"], s["published"])):
        s["_key"], s["_ent"] = normalise_title(s["title"]), entities(s["title"], ignore)
        s["_raiser"] = raiser(s["title"], ignore)
        s["_tok"] = (set(s["_key"].split()) - STOPWORDS) | s["_ent"]
        s["_url"] = url_key(s["link"])
        for m in merged:
            same_link = s["_url"] and s["_url"] in m["_urls"]
            if not same_link:
                if not (s["_tok"] & m["_tok"]):  # nothing in common: skip the slow comparison
                    continue
                if "reads" in (m["bucket"], s["bucket"]) or "radar" in (m["bucket"], s["bucket"]):
                    continue
                if not same_story(s, m, df):
                    continue
            m["_urls"].add(s["_url"])
            m["social"] += [x for x in s["social"] if x not in m["social"]]
            m["buzz"] = round(m["buzz"] + s["buzz"], 2)
            if m["is_social"] and not s["is_social"]:
                # a news article beats a social post as the primary copy
                for k in ("title", "link", "publisher", "summary", "weight", "bucket", "published"):
                    m[k] = s[k]
                m["is_social"] = False
            elif not s["is_social"] and s["publisher"] != m["publisher"] and \
                    s["publisher"] not in [c["publisher"] for c in m["also"]]:
                m["also"].append({"publisher": s["publisher"], "link": s["link"]})
            if s["feeds"][0] not in m["feeds"]:
                m["feeds"].append(s["feeds"][0])
            m["india"] = m["india"] or (s["india"] and not m["bucket"].startswith("ai"))
            m["relevance"] = max(m["relevance"], s["relevance"])
            m["watch"] = sorted(set(m["watch"]) | set(s["watch"]))
            m["amount_usd_mn"] = m["amount_usd_mn"] or s["amount_usd_mn"]
            if not m["summary"] and s["summary"]:
                m["summary"] = s["summary"]
            if not m["image"] and s["image"]:  # e.g. the lab's own post about a story outlets covered
                m["image"], m["image_credit"] = s["image"], s["image_credit"]
            break
        else:
            merged.append(dict(s, also=[], _urls={s["_url"]}))
    # A firm's or lab's own post about a story the news covered (e.g. "Why we backed AtomCrest" next to
    # "AtomCrest raises ₹10 Cr") lends the story its picture. Long reads and radar items never merge with
    # news, so match them separately: the story's subject (the first name in its headline, e.g. "AtomCrest"
    # in "AtomCrest raises…") must appear in the official post's headline and be rare in this period's news.
    # Radar items (papers, repos) never lend: their cards only fit themselves.
    rare_df = df.get("__rare__", RARE_DF)
    lenders = [o for o in merged if o["image"] and o["bucket"] == "reads"]
    # Words that ever appear in lowercase in a headline are ordinary words ("we", "back"), not names.
    lowercase = {w for s in stories for w in re.findall(r"(?<![\w])[a-z][\w-]*", s["title"])}
    for m in merged:
        if m["image"] or m["bucket"] in ("reads", "radar", "roundups"):
            continue
        first = re.search(r"[A-Z][\w&.-]+", m["title"])
        subject = first.group(0).lower().strip(".,") if first else ""
        if subject in lowercase or not 0 < df.get(subject, 0) <= rare_df:  # 0: filler, a place or an investor
            continue
        for o in lenders:
            if re.search(r"(?<![\w])%s(?![\w])" % re.escape(subject), o["title"].lower()):
                m["image"], m["image_credit"] = o["image"], o["image_credit"]
                break

    for m in merged:
        # Prefer a direct publisher link over a news.google.com redirect when another outlet has one.
        if "news.google.com" in m["link"]:
            direct = next((c for c in m["also"] if "news.google.com" not in c["link"]), None)
            if direct:
                m["also"].remove(direct)
                m["also"].insert(0, {"publisher": m["publisher"], "link": m["link"]})
                m["publisher"], m["link"] = direct["publisher"], direct["link"]
        for k in ("_key", "_ent", "_raiser", "_tok", "_url", "_urls", "_text", "hits", "is_social"):
            m.pop(k, None)
        m["rank"] = rank(m, now)
    merged.sort(key=lambda m: -m["rank"])

    # Suggested line-up following the editorial mix.
    by = {b: [m for m in merged if m["bucket"] == b and not m["noise"]] for b, _ in BUCKETS}

    def top(items, n, per_source=2):
        """Best n items, at most per_source from any one outlet, so no single feed dominates."""
        out, seen = [], {}
        for m in items:
            if seen.get(m["publisher"], 0) < per_source:
                out.append(m)
                seen[m["publisher"]] = seen.get(m["publisher"], 0) + 1
            if len(out) == n:
                break
        return out

    n_india = min(len(by["ai_india"]), round(mix["ai_total"] * mix["ai_india_share"]))
    picks = {
        "ai_india": top(by["ai_india"], n_india),
        "ai_global": top(by["ai_global"], mix["ai_total"] - n_india),  # global fills any Indian shortfall
        "startups": top(by["startups"], mix["startups"]),
        "funding": sorted(by["funding"][: mix["funding"]], key=lambda m: -(m["amount_usd_mn"] or 0)),
        "policy": top(by["policy"], mix["policy"]),
        "reads": top(by["reads"], mix["reads"], per_source=1),
        "radar": top(by["radar"], mix.get("radar", 8)),
        "roundups": by["roundups"][:4],
    }
    picked = {id(m) for v in picks.values() for m in v}
    for m in merged:
        m["picked"] = id(m) in picked

    DRAFTS_DIR.mkdir(exist_ok=True)
    stem = "news-%s" % now.strftime("%Y-%m-%d")
    (DRAFTS_DIR / (stem + ".json")).write_text(json.dumps(
        {"since": since.isoformat(), "until": now.isoformat(), "mix": mix, "stories": merged},
        ensure_ascii=False, indent=2), encoding="utf-8")

    def line(m):
        also = ", ".join("[%s](%s)" % (c["publisher"], c["link"]) for c in m["also"][:6])
        amt = " · ~$%s Mn" % ("%.1f" % m["amount_usd_mn"] if m["amount_usd_mn"] < 10 else "%.0f" % m["amount_usd_mn"]) \
            if m["amount_usd_mn"] and m["bucket"] in ("funding", "startups") else ""
        out = ["- **%s**: [%s](%s)  " % (m["publisher"], m["title"], m["link"]),
               "  rank %s · %s%s · %d outlet%s%s  " % (
                   m["rank"], m["published"][:16].replace("T", " "), amt, 1 + len(m["also"]),
                   "" if not m["also"] else "s", " · also: " + also if also else "")]
        if m["watch"]:
            out.append("  watch: %s  " % ", ".join(m["watch"]))
        if m["image"]:
            out.append("  image: %s (credit: %s)  " % (m["image"], m["image_credit"]))
        if m["social"]:
            out.append("  buzz: %s  " % " · ".join("[%s](%s)" % (x["label"], x["link"]) for x in m["social"][:4]))
        if m["summary"]:
            out.append("  > %s" % m["summary"])
        return out + [""]

    lines = [
        "# Candidate stories",
        "",
        "Window: %s → %s (IST) · %d stories from %d feeds after merging duplicates" % (
            since.astimezone(IST).strftime("%a %d %b %H:%M"), now.strftime("%a %d %b %H:%M"), len(merged),
            sum(1 for h in health if not h[3])),
        "",
        "AI mix this issue: %d global + %d Indian%s." % (
            len(picks["ai_global"]), len(picks["ai_india"]),
            " (no Indian AI stories, so all global)" if not picks["ai_india"] else ""),
        "",
        "---",
        "",
        "# Part 1: Suggested line-up",
        "",
    ]
    for bucket, title in BUCKETS:
        if picks[bucket]:
            lines += ["## %s" % title, ""]
            for m in picks[bucket]:
                lines += line(m)
    lines += ["---", "", "# Part 2: More candidates (ranked)", ""]
    for bucket, title in BUCKETS:
        rest = [m for m in merged if m["bucket"] == bucket and not m["picked"]][: args.more]
        if rest:
            lines += ["## %s" % title, ""]
            for m in rest:
                lines += line(m)
    lines += ["---", "", "## Source health", "", "| Feed | Items read | Kept | Error |", "|---|---|---|---|"]
    for name, total, kept, error in sorted(health, key=lambda h: (not h[3], h[0])):
        lines.append("| %s | %d | %d | %s |" % (name, total, kept, (error or "")[:80].replace("|", "/")))
    (DRAFTS_DIR / (stem + ".md")).write_text("\n".join(lines) + "\n", encoding="utf-8")

    failed = [h for h in health if h[3]]
    counts = ", ".join("%s %d" % (b, len(by[b])) for b, _ in BUCKETS)
    print("Wrote drafts/%s.md and .json: %d stories from %d/%d feeds (%s)"
          % (stem, len(merged), len(health) - len(failed), len(health), counts))
    for name, _, _, error in failed:
        print("  ! %s: %s" % (name, error[:120]), file=sys.stderr)


if __name__ == "__main__":
    main()
