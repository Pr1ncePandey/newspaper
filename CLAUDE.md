# Tech Calorie

A free, twice-weekly online newspaper about **Indian startups and AI**. Static Astro site, one Markdown file per issue, hosted on Cloudflare Pages. No accounts, no database.

## Layout
- `src/content/issues/YYYY-MM-DD.md`: one file per issue. Frontmatter schema lives in `src/content.config.ts`.
- `src/site.config.ts`: paper name, tagline, schedule. Rename the paper here (also update `site` in `astro.config.mjs` when there is a domain).
- `scripts/sources.yaml`: the ~107 sources (news feeds, Hacker News, Bluesky, Hugging Face, GitHub, Product Hunt, watchlist), keywords, India markers, noise words and the editorial `mix`.
- `scripts/fetch_news.py`: fetches all sources, merges duplicate stories, classifies them (Indian or global, and by section), ranks them, and writes `drafts/news-<date>.md` (suggested line-up, then more candidates) plus `.json`.
- `scripts/collectors.py`: one collector per source type (RSS, Hacker News, Bluesky, Hugging Face, GitHub, watchlist). Official public feeds and APIs only.
- `scripts/watchlist.yaml`: ~100 Indian VCs and other investors, with each one's website, X handle (verified, saved for a future X API connection, not read today), LinkedIn and blog feeds. `npm run watchlist` (`scripts/watchlist_check.py`) fills in and checks those channels. The pipeline searches news for the names, reads the blogs, and tags and boosts stories that mention them ("watch:" lines in the digest). `x_candidates` are other handles found on a firm's homepage (often partners); review them by hand.
- `inbox/x.md`: X post links the editor collects while browsing ("Spotted on X" and "News tips").
- `scripts/fetch_x.py`: reads `inbox/x.md` and pulls each post's text through X's public oEmbed endpoint into `drafts/x-<date>.md`. No login or API key needed. Never scrape x.com pages.
- `inbox/books.md`: the editor's queue of book recommendations.
- `.claude/skills/new-issue/`: the `/new-issue` workflow.
- Front end: `src/lib/parse-issue.ts` splits an issue into the Lead, `##` sections and `###` stories. `src/components/IssueView.astro` lays them out (front page with the "Also in this issue" index, then sections), and `src/layouts/Base.astro` holds the masthead, funding ticker (built from the Funding Roundup table) and sticky section nav. Section labels and intros come from `SECTIONS` in `src/site.config.ts`, keyed by the exact `##` heading text, so keep the headings exactly as written below. Styles: `src/styles/global.css`.
- Lead picture (optional): set `image: ./images/<file>` plus `imageAlt` and `imageCredit` in the frontmatter, with the file in `src/content/issues/images/`. Only the editor's own or free-licence photos (Unsplash or Pexels, credited). Never use news-agency or publisher photos.

## Commands
- `npm run news` collects stories since the last published issue (`-- --days 4` or `-- --since 2026-12-08` to override)
- `npm run x` fetches the posts listed in `inbox/x.md`
- `npm run watchlist` re-checks the watchlist's websites, handles and feeds (run it after editing `scripts/watchlist.yaml`)
- `npm run dev` previews at localhost:4321 (drafts are visible here only)
- `npm run build` builds into `dist/` (run before every publish to catch frontmatter errors)

## Schedule
Issues go out **Tuesday and Friday, 08:00 IST**. Tuesday covers Fri→Mon, Friday covers Tue→Thu. Issue numbers increase by 1 and never repeat.

## Editorial mix
- **Startups, funding, policy: Indian only.** Global startup news is out of scope.
- **AI: about 70% global, 30% Indian.** With the usual 10 AI stories, that's about 7 global and 3 Indian. If there's no worthwhile Indian AI news, the AI section is fully global and the `AI: India` section is left out. Don't pad it with weak Indian stories.
- The digest's "Suggested line-up" already applies this mix. Treat it as a strong starting point, not a final answer.

## Issue format (sections in this order)
1. **The Lead**: the `#` heading plus body, *before* any `##`. One original story, 300–600 words: analysis connecting several of the period's stories, with a clear "why founders should care" and a takeaway. The topic can be Indian or global, but the angle is always what it means for founders building in India. The editor writes or approves it. Never invent facts, quotes or numbers.
2. `## AI: Global`: about 7 items. Each is `### [Headline](link)`, then a 1–2 sentence summary, then `*Source: Publisher*` (add `; also [Outlet](link)` for big stories). Add a short line on what it means for Indian builders only when there's a real connection.
3. `## AI: India`: about 3 items, same format. Leave the section out if there's nothing worth including.
4. `## Funding Roundup`: one line with the period's total if a round-up source reports it (the digest lists these under "Weekly funding round-ups"), then a table: Startup (linked) | Amount | Round | Investors | Sector. Largest round first. Use "—" for unknowns, never guess. Fund closes and new funds go in a paragraph under the table.
5. `## Startup Pulse`: 4–6 items in the same `###` format (IPOs, acquisitions, layoffs, results, big launches), then an optional `**Also:**` line for one-liners.
6. `## Policy Watch`: bullets, `**Label:** sentence with [link](url) (Publisher).` Leave the section out if there's nothing.
7. `## Spotted on X`: 1–3 extraordinary, exciting or delightful tech things the editor found on X (from `inbox/x.md` → "Spotted on X"). Each is `### [Short headline we write](post link)`, then a quote block with the post text (trimmed if long) and `— Name (@handle)`, then 1–2 sentences on why it's cool. Leave the section out if the inbox is empty. Never fill it with posts the editor didn't choose.
8. `## One Thing to Read`: one long read (often from the digest's "One Thing to Read: candidates"): bold linked title, publication in italics, 2–3 sentences on why it's worth reading.
9. `## Bookshelf`: one book, the top entry under "Up next" in `inbox/books.md`. Format: `**Title** by Author`, then 2–4 sentences on what it is and why founders should read it. Use the editor's note as the core. Facts about the book must be well established, so check anything you're unsure of. Link to the book's page on the publisher's site or Goodreads, never an affiliate link. Leave the section out if the queue is empty.

## Editorial rules (important)
- **Summarise in our own words.** Never copy an article's sentences, and quote at most a short phrase. Always link and credit the original publisher. X posts may be quoted, because they're short and attributed with a link.
- **Prefer original publisher links** over `news.google.com` redirects. The script already swaps them when a direct link exists. Techmeme items credit the original outlet ("*Source: WSJ, via Techmeme*").
- **Only state what the source states.** Mark unconfirmed items "reportedly" or "in talks". No figures that aren't in the feed data or the linked article. Read the linked article when the feed summary is too thin.
- **X news tips are leads, not sources.** Confirm each one with a news article and cite that. Cite the post itself only when it's an official announcement from the company or founder.
- Indian number formats: ₹50 Cr, ₹25 lakh, $45 Mn, $2.25 Bn. Dates in IST.
- Tone: clear, direct, a little opinionated in The Lead and neutral elsewhere. No hype words ("game-changer", "revolutionary").
- Leave out noise: gadget launches, generic listicles, PR-only announcements, social media reposts.

## Frontmatter
```yaml
---
issue: 2
date: 2026-12-15T08:00:00+05:30
title: "Headline of The Lead"
summary: "1–2 sentences for archive, RSS and link previews: the Lead plus the biggest other story."
draft: true   # set false to publish
---
```
