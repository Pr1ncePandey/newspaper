# Tech Calorie

AI & startup news from India, twice a week. A static site built with [Astro](https://astro.build), hosted free on Cloudflare Pages.

## Setup (once)
```sh
npm run setup        # installs Node packages + Python venv for the news script
npm run dev          # preview at http://localhost:4321
```
These work the same on Windows, Mac and Linux. You need Node 22 or newer and Python 3 (on Ubuntu or Debian, also `sudo apt install python3-venv`). `scripts/py.mjs` finds the right Python for the other commands.

## Making an issue (with Claude Code)
During the week:
- **X:** paste links to posts you like into `inbox/x.md`, under "Spotted on X" (amazing tech) or "News tips" (possible news).
- **Books:** add books you'd recommend to `inbox/books.md` under "Up next".

On issue day, open Claude Code in this folder and type **`/new-issue`**. Claude will:
1. fetch and rank news from ~108 sources (`npm run news`) and pull your X posts (`npm run x`)
2. pick the line-up: Indian startups, plus AI that's ~70% global and ~30% Indian
3. suggest angles for The Lead and ask which you want
4. write `src/content/issues/<date>.md` as a draft
5. publish it (commit + push) when you say "publish it"

By hand: `npm run news`, read `drafts/news-<date>.md`, write the issue file, set `draft: false`, push.

## Deploying (first time)
1. Create a free GitHub account, then a **new private or public repo** called `tech-calorie`.
2. Push this folder:
   ```sh
   git init
   git add -A && git commit -m "Initial site"
   git branch -M main
   git remote add origin https://github.com/<you>/tech-calorie.git
   git push -u origin main
   ```
3. Create a free Cloudflare account → **Workers & Pages → Create → Pages → Connect to Git** → pick the repo.
   - Framework preset: **Astro**
   - Build command: `npm run build`
   - Output directory: `dist`
   - Environment variable: `NODE_VERSION` = `22` (or newer)
4. Deploy. The site goes live at `https://<project>.pages.dev`. After that, every `git push` redeploys it.
5. In `astro.config.mjs`, set `site` to the real URL (it's used for the RSS feed and sitemap).
6. Optional: Cloudflare Pages → Custom domains, to add a domain you buy.
7. **Metrics:** Cloudflare dashboard → Workers & Pages → your project → **Metrics** → **Web Analytics** → Enable. It injects a small cookie-free script on the next deploy (no consent banner needed), and you'll see visits, page views, top pages, referrers (X, Reddit, Hacker News…) and countries under Analytics & Logs → Web Analytics.

## Design system

Read this before changing anything visual. Styles live in `src/styles/global.css`, labels in `src/site.config.ts`.

### Concept
A printed newspaper, on screen: cream paper, forest ink, marigold highlights, and a masthead that fills the page width. It comes out twice a week, Tuesday and Friday, and every page should feel like an issue you can finish. It is not a feed, a dashboard or a newsletter sign-up. The slash from the TECH/CALORIE wordmark is the one recurring motif: it separates ticker items and fills every picture-less tile.

### Colours
Set as CSS variables, with a second set for dark mode, which follows the reader's system setting. Never hard-code a colour in a component.

| Token | Light | Dark | Role |
|---|---|---|---|
| `--paper` | `#f4efe3` | `#121a14` | page background |
| `--paper-2` | `#ebe4d3` | `#1b261d` | tinted section (AI · India), quote blocks |
| `--ink` | `#14361f` | `#ece5d3` | headlines, rules, labels |
| `--text` | `#1f2a22` | `#d5d0c2` | body copy |
| `--muted` | `#5f6b61` | `#98a394` | captions, secondary details |
| `--rule-soft` | `#d8cfba` | `#2e3c31` | hairlines |
| `--accent` | `#e2a72e` | same | marigold: stamps, ticker, big numerals, hover, the 60-second panel |
| `--accent-soft` | `#f3d27c` | `#5c4a1c` | search highlights, chip hover |
| `--on-accent` | `#14361f` | same | text on marigold |
| `--panel` | `#14361f` | `#1c3424` | forest bands and tiles |
| `--dark-text`, `--dark-muted` | `#efe9da`, `#b9c2b3` | same | text on forest bands |
| `--card` | `#fbf8f1` | `#182219` | card surface |
| `--brick` | `#9c3d26` | `#e58e72` | debt flags, Policy Watch stamps and corrections only |

Marigold is never used for small text on paper: the contrast is too low. On forest it is fine.

### Fonts
| Font | Used for |
|---|---|
| Archivo (900 masthead, labels, numerals; 800 headlines; 700 links and names) | everything that shouts or points |
| Source Serif 4 | body copy, summaries, intros |
| IBM Plex Mono | dateline, navigation, ticker, chips, stamps, ledger amounts, the 60-second bullets |

### Layout, top to bottom
- **Page frame:** issue pages use `.sheet`. Each `.band` runs edge to edge and its children sit in a 76rem middle column. Other pages use a plain `.wrap`.
- **Masthead:** navigation, full-width wordmark, dateline. Other pages use the compact version.
- **Ticker:** forest strip under every masthead. Scrolls slowly, pauses on hover, and stands still with reduced motion.
- **60-second issue:** full-width marigold panel with numbered mono bullets.
- **The Lead:** full width, no side rail. Picture band, headline, dek, byline, two-column text, pull quote, then "Read more". The text starts folded on the front page and open on the issue's own page.
- **The Week in Numbers:** forest band. Every item spans the same three grid rows (value, label, note) through `subgrid`, so each row starts at the same height in every column. The numerals are sized from the longest value, so none wraps. Two columns on phones, with an odd last item spanning both.
- **Sections:** short marigold rule, big Archivo label, count chip, intro, hairline. Backgrounds go paper, tint (AI · India), paper.
- **Cards:** two columns, `--card` surface, 2px rule on top, equal heights in a row. A first story with a picture takes a full row, and so does an odd last one, so there is never an empty cell.
- **Tiles:** a card or Lead without a picture gets a forest or marigold tile with the headline's first letter over slashes. If a picture fails to load it removes itself and the tile shows instead.
- **Dark panel:** One Thing to Read on the left, Bookshelf on the right.
- **Footer:** wordmark, navigation, credits line, sources line.

### What owns what
| Part | File | Data | When empty |
|---|---|---|---|
| Masthead, section links, footer | `src/layouts/Base.astro`, `src/components/Wordmark.astro` | `SITE`, `SOURCES_SCANNED` | section links only on issue pages |
| Ticker | `src/components/Ticker.astro` | latest issue: number, round count, two largest rounds, next day named in `SITE.schedule` | left out before the first issue; funding items left out without rounds |
| 60-second issue | `src/components/IssueView.astro` | `tldr` in the frontmatter | left out |
| The Lead | `src/components/IssueView.astro` | `#` heading and the text under it; `image`, `imageAlt`, `imageCredit`; first `>` block is the pull quote | tile instead of a picture; no pull quote |
| The Week in Numbers | `src/components/IssueView.astro` | `numbers` in the frontmatter | shows the round count and largest round; left out without rounds |
| Story cards | `src/components/IssueView.astro`, `src/components/Tile.astro` | `###` stories; the source line becomes "Read at …" | section left out |
| Policy Watch | `src/components/IssueView.astro` | bullets; the bold label becomes a brick stamp | section left out |
| Spotted on X | `src/components/IssueView.astro` | `###` stories, on a dark band (`dark: true` in `site.config.ts`) | section left out |
| The Cheque Book | `src/components/ChequeBook.astro` | funding table and the text around it | section left out |
| Dark panel | `src/components/IssueView.astro` | `## One Thing to Read`, `## Bookshelf` | left out if the issue has neither; with only one, the Bookshelf side shows the latest earlier pick or says where the first one lands |
| Bookshelf page | `src/pages/bookshelf.astro`, `src/components/Cover.astro`, `src/lib/bookshelf.ts` | every issue's `## Bookshelf`, plus "Featured" in `inbox/books.md` | blank cover and "The first pick lands with Issue No. …" |
| Funding tracker | `src/pages/funding.astro`, `src/lib/funding.ts` | every issue's funding table | zeros |

### The Cheque Book
- "The Cheque Book" is only the label on the page. The heading in the Markdown stays `## Funding Roundup`.
- The table keeps exactly five columns in this order: Startup | Amount | Round | Investors | Sector. The Cheque Book and `/funding/` both read them by position.
- The three largest rounds go on the podium and the rest into a ledger grouped by stage. ₹ is converted at `INR_PER_USD` only to decide the order. Amounts print exactly as reported.
- Debt and working-capital rounds carry a brick `DEBT` stamp, because they aren't equity.
- The total comes from the **bold** `$` figures above the table. Two or more different ones print as a range, "depending on tracker". Never pick one quietly.

### Bookshelf
- Each issue's `## Bookshelf` section is the source. "Featured" in `inbox/books.md` fills in for a published issue without that section.
- The newest pick is the current one, and earlier ones form the shelf. Each links to its issue.
- Optional last lines of the section, each shown only if present: `Pages: 224`, `For: founders who…`, `Remember: "one line"`. Put them on separate lines, or on one line split by ` · `.
- Covers are type only. Never use a publisher's cover image or an affiliate link.

### Hard rules
1. The word "free" appears nowhere in the interface, page descriptions or preview cards.
2. No subscribe box, email field, WhatsApp sign-up or "in your inbox".
3. No "Also in this issue" rail and no "In this issue" list.
4. No "NEW" stamps.
5. Nothing invented: no sample books, reader counts, quotes or figures. Say honestly when something is empty.
6. Pictures follow "Pictures" in `CLAUDE.md`: official sources only, never news outlets.
7. Square corners, hairline rules. No gradients, drop shadows or glass.
8. Motion is slow: 500–850ms eases, and still under `prefers-reduced-motion`.
9. Layout changes at 900px, 700px and 640px. Nothing scrolls sideways at 360px except the section links. Navigation, share and "Read at" links are at least 44px tall.

### Changing things safely
- **Change a label or intro:** edit `SECTIONS` in `src/site.config.ts`. The keys are the exact `##` headings, so change the `label`, not the key.
- **Add a section:** add its heading as a key in `SECTIONS`, document it in `CLAUDE.md`, and write it in the issue. `###` stories become cards and bullets become a ruled list, with no other code.
- **Change the number of sources:** update `SOURCES_SCANNED` in `src/site.config.ts` with `scripts/sources.yaml`.
- **Check your work:** run `npm run build` and `npm test`, then `npm run dev` and look at 1440px, 390px and 360px in light and dark.

## Funding tracker
`/funding/` collects every round from every published issue's Funding Roundup table into one searchable table, with the most active investors. Nothing to maintain: keep the table's five columns in order and it updates on each build.

## Sharing, search and dark mode
Each issue gets a social preview card (`/og/<date>.png`) that X, WhatsApp, LinkedIn and Reddit show when the link is shared, plus share buttons on the issue and every story. `/search/` searches every issue (Pagefind; built by `npm run build`, so use `npm run build && npm run preview` to try it locally). The site follows the reader's light or dark setting.

## Pictures
Stories can carry a picture from the official source of the news (the company's or lab's own post, GitHub and Hugging Face cards), never news-outlet or agency photos. The digest shows an `image:` line where one is available. See "Pictures" in CLAUDE.md.

## Renaming the paper
Edit `src/site.config.ts` (name, tagline), `public/favicon.svg` and `CLAUDE.md`.

## Sources and ranking
`scripts/sources.yaml` lists ~108 sources, mostly RSS feeds: Indian startup and business outlets, Indian AI and policy sources, global AI outlets (TechCrunch, The Verge, Bloomberg, FT, The Information, Techmeme, MIT Tech Review…), AI labs' own blogs, and newsletters for long reads. It's RSS only, with no page scraping. Each source has a scope, a category and a weight. The script merges the same story from different outlets, works out whether each story is Indian or global, and ranks stories by how many outlets covered them, how strong those outlets are, relevance, round size and freshness. It penalises noise such as gadget launches and listicles. The `mix` block sets how many stories each section gets.

**Watchlist:** `scripts/watchlist.yaml` lists ~100 Indian VCs and other investors. `npm run watchlist` checks each website and finds the X, LinkedIn and Bluesky links and blog feeds on its homepage, confirming X handles through X's public embed endpoint. The pipeline searches news for every name, reads the blogs, and boosts stories that mention them. Add founders, startups or labs the same way.

**X:** X doesn't allow scraping, and its API is paid. So you collect posts by hand in `inbox/x.md`, and `npm run x` fetches their text through X's official public embed endpoint, which needs no login.
