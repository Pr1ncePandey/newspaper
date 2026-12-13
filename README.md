# Tech Calorie

AI & startup news from India, twice a week. A static site built with [Astro](https://astro.build), hosted free on Cloudflare Pages.

## Setup (once)
```sh
npm run setup        # installs Node packages + Python venv for the news script
npm run dev          # preview at http://localhost:4321
```
The Python commands in `package.json` use Windows paths. On a Mac or Linux, change `.venv\\Scripts\\python` to `.venv/bin/python` there.

## Making an issue (with Claude Code)
During the week:
- **X:** paste links to posts you like into `inbox/x.md`, under "Spotted on X" (amazing tech) or "News tips" (possible news).
- **Books:** add books you'd recommend to `inbox/books.md` under "Up next".

On issue day, open Claude Code in this folder and type **`/new-issue`**. Claude will:
1. fetch and rank news from ~107 sources (`npm run news`) and pull your X posts (`npm run x`)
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

## Funding tracker
`/funding/` collects every round from every published issue's Funding Roundup table into one searchable table, with the most active investors. Nothing to maintain: keep the table's five columns in order and it updates on each build.

## Sharing, search and dark mode
Each issue gets a social preview card (`/og/<date>.png`) that X, WhatsApp, LinkedIn and Reddit show when the link is shared, plus share buttons on the issue and every story. `/search/` searches every issue (Pagefind; built by `npm run build`, so use `npm run build && npm run preview` to try it locally). The site follows the reader's light or dark setting.

## Pictures
Stories can carry a picture from the official source of the news (the company's or lab's own post, GitHub and Hugging Face cards), never news-outlet or agency photos. The digest shows an `image:` line where one is available. See "Pictures" in CLAUDE.md.

## Renaming the paper
Edit `src/site.config.ts` (name, tagline), `public/favicon.svg` and `CLAUDE.md`.

## Sources and ranking
`scripts/sources.yaml` lists ~107 sources, mostly RSS feeds: Indian startup and business outlets, Indian AI and policy sources, global AI outlets (TechCrunch, The Verge, Bloomberg, FT, The Information, Techmeme, MIT Tech Review…), AI labs' own blogs, and newsletters for long reads. It's RSS only, with no page scraping. Each source has a scope, a category and a weight. The script merges the same story from different outlets, works out whether each story is Indian or global, and ranks stories by how many outlets covered them, how strong those outlets are, relevance, round size and freshness. It penalises noise such as gadget launches and listicles. The `mix` block sets how many stories each section gets.

**Watchlist:** `scripts/watchlist.yaml` lists ~100 Indian VCs and other investors. `npm run watchlist` checks each website and finds the X, LinkedIn and Bluesky links and blog feeds on its homepage, confirming X handles through X's public embed endpoint. The pipeline searches news for every name, reads the blogs, and boosts stories that mention them. Add founders, startups or labs the same way.

**X:** X doesn't allow scraping, and its API is paid. So you collect posts by hand in `inbox/x.md`, and `npm run x` fetches their text through X's official public embed endpoint, which needs no login.
