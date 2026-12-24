# Tech Calorie

A twice-weekly online newspaper about **Indian startups and AI**, open to everyone: no subscription, no accounts, no database. Readers are the wider Indian tech community (engineers, builders, founders, investors, students and the curious), with Bookshelf aimed at book lovers too. Static Astro site, one Markdown file per issue, hosted on Cloudflare Pages.

**Before any design or UI change, read `DESIGN.md` in full and follow it. After an approved design change, update it in the same commit.**

## Layout
- `src/content/issues/YYYY-MM-DD.md`: one file per issue. Frontmatter schema lives in `src/content.config.ts`.
- `src/site.config.ts`: paper name, tagline, schedule. Rename the paper here (also update `site` in `astro.config.mjs` when there is a domain).
- `scripts/sources.yaml`: the ~108 sources (news feeds, Hacker News, Bluesky, Hugging Face, GitHub, Product Hunt, watchlist), keywords, India markers, noise words and the editorial `mix`.
- `scripts/fetch_news.py`: fetches all sources, merges duplicate stories, classifies them (Indian or global, and by section), ranks them, and writes `drafts/news-<date>.md` (suggested line-up, then more candidates) plus `.json`.
- `scripts/collectors.py`: one collector per source type (RSS, Hacker News, Bluesky, Hugging Face, GitHub, watchlist). Official public feeds and APIs only.
- `scripts/watchlist.yaml`: ~100 Indian VCs and other investors, with each one's website, X handle (verified, saved for a future X API connection, not read today), LinkedIn and blog feeds. `npm run watchlist` (`scripts/watchlist_check.py`) fills in and checks those channels. The pipeline searches news for the names, reads the blogs, and tags and boosts stories that mention them ("watch:" lines in the digest). `x_candidates` are other handles found on a firm's homepage (often partners); review them by hand.
- `inbox/x.md`: X post links the editor collects while browsing ("Spotted on X" and "News tips").
- `scripts/fetch_x.py`: reads `inbox/x.md` and pulls each post's text through X's public oEmbed endpoint into `drafts/x-<date>.md`. No login or API key needed. Never scrape x.com pages.
- `inbox/books.md`: the editor's queue of book recommendations.
- `inbox/art-briefs.md`: the illustrations each issue still needs, written by `/new-issue` for the editor to make in Muse.
- `.claude/skills/new-issue/`: the `/new-issue` workflow.
- Front end: `src/lib/parse-issue.ts` splits an issue into the Lead, `##` sections and `###` stories. `src/components/IssueView.astro` lays them out (60-second panel, Lead, The Week in Numbers, story cards, dark reading panel), `src/components/ChequeBook.astro` draws the funding section, and `src/layouts/Base.astro` holds the masthead, sticky section nav and footer. Section labels and intros come from `SECTIONS` in `src/site.config.ts`, keyed by the exact `##` heading text, so keep the headings exactly as written below. Styles: `src/styles/global.css`.
- `src/pages/funding.astro` + `src/lib/funding.ts`: the funding tracker at `/funding/`, built from every published issue's Funding Roundup table (search, round filter, most active investors). It reads the table's five columns, so keep them in order. ₹ is converted at `INR_PER_USD` in `src/site.config.ts` for totals and sorting only.
- `src/pages/bookshelf.astro` + `src/pages/bookshelf/[book].astro` + `src/lib/bookshelf.ts`: the Bookshelf at `/bookshelf/` and a permanent page per book, built from every published issue's `## Bookshelf` section plus the "Featured" list in `inbox/books.md`.
- Pictures (see "Pictures" below). Lead: `image:` plus `imageAlt` and `imageCredit` in the frontmatter, either `./images/<file>` (file in `src/content/issues/images/`) or an https URL. Story: a line right under the `###` headline, `![Alt text](https://url "Image: Credit")` or `![Alt text](./images/<file>.webp "Illustration: Tech Calorie")`, followed by a blank line; it renders as a credited figure, and an https one removes itself if the link breaks. End the credit with `| contain` to show a picture whole or `| cover` to fill the frame; GitHub and Hugging Face cards and our illustrations already show whole.
- Metrics: Cloudflare Web Analytics, switched on in the Pages project (no code, no cookies). The RSS feed is mentioned only on the About page.
- Sharing and discovery: each issue gets a social preview card at `/og/<date>.png` (`src/lib/og.ts`, drawn at build time from the Lead headline), schema.org NewsArticle data, share buttons (issue and per story) and app icons (`/icon-*.png`, `public/site.webmanifest`).
- Search: `/search/` uses Pagefind. `npm run build` runs `astro build` then indexes `dist/`, so search works on the built site and `npm run preview`, not in `npm run dev`. Only the permanent issue pages are indexed.
- Dark mode follows the reader's system setting: colours are CSS variables in `src/styles/global.css` (use `--panel`, `--card`, `--on-accent` rather than hard-coded colours).
- Write funding amounts as reported; never type a $ conversion yourself. `/funding/` shows "≈ $X Mn" under ₹ amounts, converted at `INR_PER_USD`. The Cheque Book uses the rate only for ordering.

## Commands
- `npm run news` collects stories since the day before the last published issue, so a few may repeat (`-- --days 4` or `-- --since 2026-12-08` to override)
- `npm run x` fetches the posts listed in `inbox/x.md`
- `npm run watchlist` re-checks the watchlist's websites, handles and feeds (run it after editing `scripts/watchlist.yaml`)
- `npm run dev` previews at localhost:4321 (drafts are visible here only)
- `npm test` checks story merging, sorting and issue parsing (run it after editing `scripts/` or `src/lib/parse-issue.ts`)
- `npm run build` builds into `dist/` (run before every publish to catch frontmatter errors)

## Schedule
Issues go out **Tuesday and Friday, 08:00 IST**. Tuesday covers Fri→Mon, Friday covers Tue→Thu. Issue numbers increase by 1 and never repeat.

## Editorial mix
- **Startups, funding, policy: Indian only.** Global startup news is out of scope.
- **AI: about 70% global, 30% Indian.** With the usual 10 AI stories, that's about 7 global and 3 Indian. If there's no worthwhile Indian AI news, the AI section is fully global and the `AI: India` section is left out. Don't pad it with weak Indian stories.
- The digest's "Suggested line-up" already applies this mix. Treat it as a strong starting point, not a final answer.

## Issue format (sections in this order)
1. **The Lead**: the `#` heading plus body, *before* any `##`. One original story, 300–600 words: analysis connecting several of the period's stories, with a clear "why this matters" and a takeaway. The topic can be Indian or global, but the angle is always what it means for people in Indian tech: builders, engineers, founders and investors. Write so a curious non-specialist can follow. For a pull quote, add one `> strong line` taken word for word from the story; the first `>` block is pulled out and shown large. The editor writes or approves it. Never invent facts, quotes or numbers.
2. `## AI: Global`: about 7 items. Each is `### [Headline](link)`, then a 1–2 sentence summary, then `*Source: Publisher*` (add `; also [Outlet](link)` for big stories). Add a short line on what it means for Indian builders only when there's a real connection.
3. `## AI: India`: about 3 items, same format. Leave the section out if there's nothing worth including.
4. `## Funding Roundup` (shown on the page as "The Cheque Book"; keep this heading): one line with the period's total if a round-up source reports it (the digest lists these under "Weekly funding round-ups"), each total in bold like `**$410 Mn**` and nothing else in that line bold, because the page builds its total or range from the bold `$` figures. Then a table: Startup (linked) | Amount | Round | Investors | Sector. Largest round first. Use "—" for unknowns, never guess. Fund closes and new funds go in a paragraph under the table.
5. `## Startup Pulse`: 4–6 items in the same `###` format (IPOs, acquisitions, layoffs, results, big launches), then an optional `**Also:**` line for one-liners.
6. `## Policy Watch`: bullets, `**Label:** sentence with [link](url) (Publisher).` Leave the section out if there's nothing.
7. `## Spotted on X`: 1–3 extraordinary, exciting or delightful tech things the editor found on X (from `inbox/x.md` → "Spotted on X"). Each is `### [Short headline we write](post link)`, then a quote block with the post text (trimmed if long) and `— Name (@handle)`, then 1–2 sentences on why it's cool. Leave the section out if the inbox is empty. Never fill it with posts the editor didn't choose.
8. `## One Thing to Read`: one long read (often from the digest's "One Thing to Read: candidates"): bold linked title, publication in italics, 2–3 sentences on why it's worth reading.
9. `## Bookshelf`: one book, the top entry under "Up next" in `inbox/books.md`. Format: `**Title** by Author` on its own line, then, when there is a photo of the book (the editors' own, or a free-licence one), `![Alt](./images/<date>-<book>.webp)` as its own paragraph, with no name under it (add `"Photo: Name / Source"` only when the photo's licence asks for credit; ask the editor for a photo; without it the page draws a typographic cover, and a publisher's, shop's or Goodreads cover image is never used), then a new paragraph of 2–4 sentences on what it is and why it's worth reading. The issue shows only the first of these sentences and links to the book's page on the Bookshelf, which shows everything, so make the first one a hook that stands alone. Then one line of its own, `What critics say: "a few words" ([Publication](review link))`: one exact quote of under 12 words from a professional review (Kirkus, Publishers Weekly, a newspaper) that you have opened and read. Leave it out if there isn't one. Never copy reviews or ratings from Goodreads, whose terms forbid it, and always link the title to the book's page, because the page uses the first link as the book's. Then `Why I loved it: … — [@handle](post link)`, one line in the exact words of whoever picked the book (from their X post or the note in `inbox/books.md`; ask for two or three lines if there are none, and never write them yourself). Optional last lines, only when known: `Pages: 224`, `For: founders who…`, `Remember: "one line"`. The pick doesn't have to be a business book: good books for curious, technical readers belong here too. Use the editor's note as the core. Facts about the book must be well established, so check anything you're unsure of. Link to the book's page on the publisher's site or Goodreads, never an affiliate link. Leave the section out if the queue is empty.

## Pictures
- **Allowed:** images from the official source of the news (the company's, lab's or government body's own announcement, blog, press kit or feed), GitHub's and Hugging Face's own preview cards, the editor's own photos, and free-licence photos (Unsplash, Pexels, Wikimedia Commons under a licence that allows reuse). The digest's `image:` lines are already limited to official sources (`official: true` in `sources.yaml`, watchlist blogs, GitHub, Hugging Face). A firm's own post about a story ("Why we backed AtomCrest") lends that story its picture. For other stories, `scripts/og_image.py <official url>` prints the share image a company's own announcement page declares.
- **Never:** photos from news outlets or agencies (Reuters, PTI, ANI, Getty, AP, Bloomberg and so on), even if they appear in an official post, and never images found by searching.
- **Every story gets a picture.** Look for an official one first (the company's blog or press page share image, a GitHub or Hugging Face card). Whatever has none gets a generated illustration, the Lead included.
- **Illustrations** are made outside the build: add an entry to `inbox/art-briefs.md` (Lead first, then section order) with the file name `images/<date>-<story>.webp`, the headline, the exact size of its space on the page (measured in the preview, see the `/new-issue` skill), the literal scene (the objects and setting that show the topic), the background and how it differs from its neighbours, and the style block from `DESIGN.md` §5.2 word for word. A metaphor, a robot or a scene full of people is rewritten before it goes in the file. The editor makes them in Muse and approves each one. Never draw or generate them yourself, and never fall back on letters, flat drawings or stock photos.
- **Add a story's picture line only once its file is in `src/content/issues/images/`**: a missing file stops the build. Until then the story is text only. Never hold an issue for art.
- Always credit (`Image: OpenAI`, `Photo: Name / Unsplash`), except the editors' own book photos, and write real alt text. If an owner asks, take it down.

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
tldr:        # "The 60-second issue": 5 one-line bullets covering the whole issue
  - "..."
numbers:     # "The Week in Numbers": up to 5 figures from this issue
  - value: "20"
    label: "Rounds tracked"
    note: "Every Indian round we could confirm this issue."
covers: "Fri 11 – Mon 14 Dec"   # optional: the dateline works this out from the previous issue
draft: true   # set false to publish
---
```
- `tldr`: five bullets, each one sentence (two at most), covering the Lead and the biggest stories. Only facts already in the issue, same rules as everywhere else. Write them last.
- `numbers`: five figures, each with a short `value` (up to about 9 characters, like `₹3,000 Cr`), a 2–3 word `label` and a one-line `note`. Take every value from this issue's own reporting. If there aren't five good ones, give fewer. Left out, the page shows only the round count and the largest round.
