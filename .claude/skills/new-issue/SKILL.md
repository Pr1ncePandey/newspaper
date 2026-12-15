---
name: new-issue
description: Draft the next issue of Tech Calorie from this period's news, the editor's X inbox and book queue. Use when the user asks for a new issue, the next issue, or Tuesday's/Friday's edition.
---

# Draft a new issue

Follow `CLAUDE.md` for the editorial mix, section format and rules. Steps:

1. **Work out the issue.** Find the newest file in `src/content/issues/`. The new issue number is that number + 1. The date is the next Tuesday or Friday at 08:00 IST, unless the user gives one. The file is `src/content/issues/<YYYY-MM-DD>.md`.
2. **Collect.** Run `npm run news` and `npm run x`. Read `drafts/news-<today>.md` (Part 1 is the suggested line-up, Part 2 has more candidates) and `drafts/x-<today>.md`. Use the `.json` files when you need full links or `also` lists. Read the top entry under "Up next" in `inbox/books.md`. Tell the user about any failed feeds (Source health table) and any X posts that couldn't be fetched.
3. **Choose stories.** Start from the suggested line-up and fix what the ranking got wrong:
   - drop misclassified stories, for example a global story in an India section, or big-company news in Startup Pulse
   - swap in a stronger story from Part 2 when one is clearly more important
   - keep the AI mix at about 7 global and 3 Indian, all global when there's no real Indian AI news
   - stories tagged `watch:` mention a watched investor: these are usually the funding stories readers care about most, so weigh them up when choosing
   - for each X "News tip", find a news article confirming it (check the digest first, then search). Use it only if confirmed, or if the post is an official announcement.

   Read the linked article (via the web-fetch agent) whenever the feed summary is too thin to write an accurate summary. Never fill gaps with guesses.
4. **Propose The Lead.** Before writing it, give the user 2–3 candidate angles, one line each with the stories each angle would connect, and ask which they want, or whether they'll write it themselves. If the user said to go ahead without asking, pick the strongest angle.
5. **Pictures.** The Lead and every story get one, following "Pictures" in CLAUDE.md:
   - use the digest's `image:` lines for chosen stories first
   - for every story without one, find the company's, lab's or government body's own announcement (web search limited to its domain), then run `node scripts/py.mjs scripts/og_image.py <url>` to read the page's share image and alt text
   - look at each picture before using it: skip generic banners and logos that aren't about the story
   - add it right under the `###` headline as `![Alt](url "Image: Credit")`, then a blank line, with real alt text. Never use news outlets' pages or photos, even with a credit.
   - every story still without one goes into `inbox/art-briefs.md`, under a heading for this issue: the Lead first, then section order, in the format that file describes. Write the brief only; the user makes the art in Muse. When approved files arrive in `src/content/issues/images/`, add each story's picture line and remove its brief.
   - tell the user: X real pictures, Y to generate, and list both. Stories without art publish as text only, so never hold an issue for it.
6. **Write the issue** with `draft: true`, following the section order and format in CLAUDE.md exactly. Leave out empty optional sections (AI: India, Policy Watch, Spotted on X, Bookshelf). Then write the `tldr` frontmatter ("The 60-second issue"): five one-line bullets drawn only from what the issue says. Write `numbers` ("The Week in Numbers") the same way: up to five figures, each already in the issue.
7. **Check it.** Run `npm run build`. It must pass. Then show the user a short summary: the Lead headline, story counts per section (with the global/Indian AI split), real pictures and missing art story by story, anything marked unconfirmed, and the preview command (`npm run dev`, then open /issues/<date>/).
8. **Publish only when the user says so:**
   - set `draft: false` and run `npm run build` again
   - in `inbox/x.md`, move the links used in this issue under "## Used" as `#<issue> <link>`. Remove news tips that were checked but not used, unless the user wants to keep them.
   - in `inbox/books.md`, move the featured book from "Up next" to "## Featured" as `#<issue> Title | Author`
   - `git add` the issue file, any new pictures and the inbox files, commit with the message `Issue #N: <title>`, and `git push`. Cloudflare Pages deploys automatically.
