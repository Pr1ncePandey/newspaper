# Tech Calorie — Design System (DESIGN.md)

> **For any AI (Claude or other) or human changing this website: read this
> entire file before touching design, layout, CSS or components.**
> This is the single source of truth for how Tech Calorie looks. If this file
> and your taste disagree, this file wins. If this file and the existing CSS
> disagree, stop and ask the owner — do not silently pick one.
> If something is not covered here, it is **undecided**: ask the owner, do
> not invent a treatment. Silence in this file is never permission.
>
> Put this file at the repo root as `DESIGN.md`. Add to `CLAUDE.md`:
> "Before any design/UI change, read DESIGN.md in full and follow it.
> After any approved design change, update DESIGN.md in the same commit."

---

## 0. What this paper is

Tech Calorie is a twice-weekly (Tue & Fri, 08:00 IST) newspaper on Indian
startups and AI. One Markdown file per issue (`src/content/issues/`), Astro
static site, Cloudflare Pages deploy on push. The design identity is a
**printed newspaper re-set for the web**: cream paper, forest-green ink,
marigold accents, heavy grotesque headlines, serif body text, mono labels,
hairline rules, square corners. It is deliberately **not** a copy of any
other startup newspaper: no rust/orange masthead, no contents rail or
contents list, no subscribe strip, no "free" branding, no games corner.

Design goals, in order: (1) readable like print, (2) scannable in 60
seconds, (3) every number and link honest about its source, (4) identical
character on phone and desktop.

## 1. Hard rules — never break these

1. **The word "free" appears nowhere** in UI, meta description, tags, alt
   text or config. (Quoting a source inside story body text is the only
   exception.) Check `src/site.config.ts` description/tags too.
2. **No subscribe anything.** No email box, no WhatsApp CTA, no "in your
   inbox", no contact/suggestion forms, no popups. The paper is open for
   all. RSS feed file may exist; never promote it as a subscribe CTA
   (placement: see §14, undecided — do not move it without asking).
3. **No contents rail, no contents list.** No "Also in this issue" beside
   the Lead, no "In this issue" band below it. The Lead is full-width;
   below it is The Week in Numbers.
4. **No "NEW" / "NEW TAB" stamps** anywhere, including Bookshelf and nav.
5. **No invented content.** No sample books, fake stats, reader counts,
   testimonials, logos or quotes in production. Empty states are honest
   text (see Bookshelf, §8.9).
6. **No gradients, no drop shadows, no glass/blur, no rounded corners**
   (border-radius: 0 everywhere), no pill buttons. One exception: the
   edge fade on the phone section bar (§8.1). Depth comes from
   background tints and rules only.
7. **Marigold is never small text on paper** (contrast fails). Marigold =
   stamps, big numerals, rules, hover underline,
   slash in wordmark. Text on marigold is always forest (`--on-accent`).
8. **Brick red is only** for DEBT flags, Policy Watch stamps and
   correction notes. Nowhere else.
9. **Amounts are printed exactly as reported** (₹250 Cr stays ₹250 Cr).
   Currency conversion is for sorting/totals only, never for display.
10. **Outbound links must look outbound**: story source line reads
    `Read at <Publisher> ↗`. Never let a headline silently leave the site.
11. **Do not push/deploy without owner approval.** Pushing deploys to
    Cloudflare. Work locally, screenshot, report, stop.
12. **Do not visit the live site to check your work** — it skews the
    owner's analytics. Local dev (`npm run dev`, localhost:4321) only.

## 2. Colour tokens — exact values, use the variables

Defined in `src/styles/global.css`. **Never hard-code a hex in a component.**
If a colour you need is not a token, ask before adding one.

| Token | Light | Dark | Role |
|---|---|---|---|
| `--paper` | `#f4efe3` | `#121a14` | page background (cream) |
| `--paper-2` | `#ebe4d3` | `#1b261d` | tinted section band |
| `--ink` | `#14361f` | `#ece5d3` | forest: headlines, rules, labels, wordmark |
| `--text` | `#1f2a22` | `#d5d0c2` | body copy |
| `--muted` | `#5f6b61` | `#98a394` | secondary text, captions |
| `--rule-soft` | `#d8cfba` | `#2e3c31` | hairline dividers |
| `--accent` | `#e2a72e` | `#e2a72e` | marigold: stamps, numerals, hover |
| `--accent-soft` | `#f3d27c` | `#5c4a1c` | pale marigold fills |
| `--panel` | `#14361f` | `#1c3424` | dark forest panels |
| `--dark-text` | `#efe9da` | (same) | text on `--panel` |
| `--dark-muted` | `#b9c2b3` | (same) | secondary text on `--panel` |
| `--card` | `#fbf8f1` | `#182219` | card surface |
| `--on-accent` | `#14361f` | (same) | text on marigold |
| `--brick` | `#9c3d26` | `#e58e72` | DEBT flags, Policy Watch stamps, corrections only |

Dark mode follows `prefers-color-scheme` only — no toggle, no separate
dark design. Every new component must be checked in both modes. Images get
`opacity: 0.92` in dark mode (already in CSS).

Colour proportions on a front page, roughly: paper 70%, card/tint 15%,
forest panel 10%, marigold ≤5%. If marigold covers more than that, it is
wrong.

## 3. Typography — three families, fixed jobs

| Token | Family | Used for | Never for |
|---|---|---|---|
| `--display` | Archivo Variable | wordmark, headlines, section labels, pull-quotes, big numerals, podium amounts | body text, labels |
| `--serif` | Source Serif 4 Variable | body copy, deks/summaries, editor's note | labels, buttons, tables |
| `--mono` | IBM Plex Mono | dateline, nav, chips, kickers, source lines, amounts in ledger, footer nav | headlines, paragraphs |

Type scale (desktop; use `clamp()` so mobile scales, never fixed px
headlines):

| Element | Family/weight | Size | Line-height | Notes |
|---|---|---|---|---|
| Wordmark (full) | Archivo 900, wdth 112 | SVG, 100% width | 1 | letter-spacing −2px at 152px viewBox; slash in `--accent` |
| Wordmark (compact) | Archivo 900, wdth 112 | 1.9rem | 1 | inner pages |
| Lead headline | Archivo 800 | clamp(2.2rem, 6vw, 4.9rem) | 0.98 | `--ink`, tight tracking −0.03em |
| Section label | Archivo 900 | clamp(2rem, 4.6vw, 3.4rem) | 1 | with marigold rule above (see §8.6) |
| Card headline | Archivo 800 | clamp(1.35rem, 2.2vw, 1.65rem) | 1.12 | `--ink`; full-row cards clamp(1.5rem, 3vw, 2.2rem) |
| Week-in-Numbers numeral | Archivo 900, tabular | sized from the longest value, up to 4rem | 1 | `--accent` on forest, `white-space: nowrap` |
| Podium amount | Archivo 900 | clamp(2.2rem, 4.4vw, 3.4rem) | 1 | `--ink` |
| Body | Source Serif 4, 400 | 1.0625rem | 1.6 | `--text` |
| Lead dek | Source Serif 4, 400 | clamp(1.2rem, 2vw, 1.55rem) | 1.4 | `--text` |
| Pull-quote | Archivo 800 | clamp(1.5rem, 3.2vw, 2.5rem) | 1.12 | between two 2px `--ink` rules |
| Mono label/chip/nav | IBM Plex Mono 500 | 0.7rem | 1.3 | UPPERCASE, letter-spacing 0.07em |
| Chip (small) | IBM Plex Mono 500 | 0.62rem | 1.3 | 1px `--ink` border, padding 0.15rem 0.45rem |
| Caption/credit | IBM Plex Mono 400 | 0.68rem | 1.4 | `--muted`, under image |
| Ledger amount | IBM Plex Mono 500 | 0.9rem | 1.3 | right-aligned, tabular |

Rules: headlines are sentence case as written in the Markdown — never
force uppercase on headlines (mono labels are the only uppercase).
Underline: 1px, offset 0.18em; hover turns underline marigold 2px.
Focus: 3px marigold outline, 2px offset — never remove focus styles.

## 4. Layout grid & spacing

- Content wrap: `--wrap: 76rem`, centred, `--gutter: clamp(1rem, 3.5vw,
  2.5rem)` side padding. Full-bleed bands (Week in Numbers, dark
  panel, tint sections) span viewport width; their inner content still
  sits inside the wrap.
- Spacing scale (use only these): 0.25 / 0.5 / 0.75 / 1 / 1.5 / 2 / 3 /
  4.5 rem. Section vertical padding: 3rem desktop, 2rem mobile.
- Rules: hairline = 1px `--rule-soft`; strong rule = 1px `--ink`;
  section top accent = 5px `--accent` short rule (4rem wide) above the
  section label; card top rule = 2px `--ink`.
- Alignment: everything aligns to the wrap's left/right edges. No element
  floats outside the grid, no centred body text (centred is allowed only
  for podium rank stamps).

## 5. Illustrations & images

Owner decision (2026-12-15, after reviewing samples): the paper is
text-heavy, so **images are the visual hook**. Every story gets a real
image or a generated illustration. There are exactly three kinds of
visuals. Do not invent a fourth.

**Rejected — do not reintroduce:** giant letter tiles, flat editorial
illustration (owner: boring), busy cartoon scenes, palette-forced
illustrations, plain line-motif icons, robots as the default AI subject,
people-heavy scenes, vague metaphor objects, and a full page of single
centred subjects on the same whitish/cream background. All were shown to
the owner and turned down (image corrections, 2026-12-15).

### 5.1 Tier 1 — Real images (official sources)
- Allowed: official company/lab/government announcement or blog images,
  press-kit images, GitHub/Hugging Face preview cards, editor's own
  photos, free-licence images (Unsplash/Pexels/Wikimedia reusable).
- **Never**: news-outlet or agency photos, image-search finds,
  AI-generated "photos" of real people/companies, publisher book covers.
- Every image: real alt text + visible credit caption (`Image: <source>`).
  Broken image removes itself (`onerror` figure removal already in
  `parse-issue.ts`) — never show a broken-image icon or empty box.
- Fit rule (never crop text): photographs `object-fit: cover`, 16:9.
  Preview cards, screenshots, diagrams — anything containing text —
  `object-fit: contain` on a `--paper-2` matte, full image visible.
  GitHub/Hugging Face previews are always `contain`; Markdown override:
  `![alt](url "Image: GitHub | contain")` (parser strips `| contain`).
- Lead image: full section width, 16:9, credit below in mono.
  Story image: top of card, 16:9, credit below. No illustration may be
  cropped by its frame.
  Wide card (first story of a section, or the odd last one): picture on
  the left fills the card's full height, never a gap under it. Our own
  pictures fill it with `cover`; outside images keep `contain` on the
  matte. Each illustration is generated at the exact size of its space,
  measured in the preview, so `cover` crops nothing.

### 5.2 Tier 2 — Generated illustrations (locked house style)
For every story without a Tier-1 image. Clean 3D cartoon render, like
an animated-film still. Owner corrections after Issue 001 art
(2026-12-15) — these override any earlier single-subject/cream rule:
- **Literal first.** The image must mean exactly what the topic is
  about: show the actual subject, object, setting or action of the
  story, so a reader can guess the topic before reading the headline.
  No vague metaphor objects (a mango tree does not say "investors
  cashing out"; an umbrella alone does not say "Indian-language AI for
  insurance"). If the brief needs a sentence to explain the connection,
  the brief is wrong — rewrite it as a literal scene.
- **Vary every image.** Do NOT keep the same look across an issue: no
  single centred character in every image, no same whitish/cream
  background for all. Mix compositions and settings — a single object
  on a plain background is fine for some stories (about half of Issue
  001 was kept that way), object scenes in a real setting for others.
  Background colour, setting and composition change per story; no two
  neighbouring cards share the same background + composition.
- **No robots. Avoid people as much as possible** — people give the
  AI-made look. Tell the story with objects, settings, animals,
  vehicles and buildings (AI story = chip, server rack, phone, desk,
  test bench — never a robot). A person only when the story is
  literally about a role and no object/setting can carry it, and the
  owner approves that brief.
- **Natural colours** — the subject and setting look the way they
  should look. Do NOT force the website palette (forest/marigold)
  onto illustrations.
- Soft light, smooth matte 3D surfaces, simple and clean — related to
  the topic, not cluttered. No text, no letters, no logos, no real
  people's faces, no crowd scenes. Exact size from the brief (16:9
  unless the page's space says otherwise), main subject with
  breathing space, nothing important cropped. Accuracy matters: a
  drone has no cockpit and no windows; do not draw a piloted plane
  for a drone-maker story.
- Style block, verbatim in every art brief, plus the per-story literal
  scene and background/setting choice: "Clean 3D cartoon illustration,
  animated-film quality, literal scene showing exactly what the story
  is about, objects and setting only — no robots, avoid people,
  natural colours, background colour and composition varied per story
  (not the same whitish background as neighbouring images), soft
  lighting, smooth matte surfaces, simple clean composition, no text,
  no letters, no logos, no clutter, at the exact size given in the brief."
- Workflow: generation happens outside the build (Muse generates,
  owner approves each image). `/new-issue` writes `inbox/art-briefs.md`
  (Lead first, then section order): filename
  `images/<date>-<story-slug>.webp`, headline, the literal scene
  (what objects/setting/action prove the topic), the background
  colour/setting chosen and how it differs from its neighbours, and
  the verbatim style block. A brief that is a metaphor, a robot, or
  people-heavy is rejected and rewritten before generation. Approved
  files land in `src/content/issues/images/`; the issue Markdown
  references them like
  any story image with credit `Illustration: Tech Calorie`.
- Coverage: Lead + every story gets Tier-1 or Tier-2 art; `/new-issue`
  reports at draft time "X real, Y to generate" and lists them.
- If art is not ready by publish time, that story renders **text-only**
  (headline + summary, no empty box, no letter, no stock substitute)
  and the delivery report lists it as missing art. Never block publish
  on art.
- Bookshelf: a photo of the book when there is one (the editors' own or
  free-licence), shown whole with no name under it unless its licence
  asks for credit. Otherwise a typographic
  cover, never the publisher's image: title + author in Archivo on
  forest or marigold, spine rule on the left edge, issue stamp.
  Alternate the two colours down the shelf. (This is the one place type-as-cover
  remains — it is not a story fallback.)

### 5.3 Data visuals
Only these: Week in Numbers numerals (§8.5), Cheque Book podium + ledger
(§8.7), funding tracker stat strip. **No bar charts, no pie/donut charts,
no sparklines** unless the owner approves a mock first. Numbers are set in
type, not drawn.

## 6. Motion

- Slow and gentle: transitions 500–850ms, ease-out. Hover states (link
  underline, card top-rule colour, button brightness) use this range.
- No ticker/carousel/marquee anywhere (owner removed it 2026-12-15).
- No scroll-triggered reveals, no parallax, no bouncing, no auto-playing
  anything else.
- `prefers-reduced-motion`: smooth-scroll off, transitions
  effectively instant. This is already partly in CSS — keep it working.

## 7. Responsive rules

Breakpoints: **900px** (grid → fewer columns) and **640px** (phone layout).
Verify at 1440, 900, 390 and 360px. No horizontal scroll at any width.
- Nav wraps cleanly; tap targets ≥44px on touch (nav links, share,
  read-more). Top nav must not clip or overflow — if six
  items don't fit, reduce gap/font before wrapping to a second row, and
  never let a label be cut off mid-word.
- Story grid: 2 cols above 900px, 1 col at 900px and below.
- Week in Numbers: 5 cols desktop, 2 cols mobile (5th spans), shared-row
  alignment in both (§8.5).
- Cheque Book podium: 3 across → stacked. Ledger: 2 cols → 1 col stacked
  rows. Funding tracker: table → stacked cards ≤640px (never hide columns
  to squeeze a table).
- Masthead wordmark scales with width (SVG); dateline wraps to two lines
  cleanly, never overlapping.

## 8. Components — anatomy and data source

File ownership: masthead/nav/footer `src/layouts/Base.astro` +
`src/components/Wordmark.astro`; issue rendering
`src/components/IssueView.astro`; parsing `src/lib/parse-issue.ts`;
labels `src/site.config.ts`; styles `src/styles/global.css`; funding data
`src/lib/funding.ts` + `src/lib/money.ts`.

### 8.1 Masthead + nav
Top links row (mono, right-aligned): Today's issue · Archive · Funding ·
Bookshelf · Search · About. Current page underlined (offset 0.4em).
On phones (≤640px) all six fit one row: "Today's issue" shortens to
"Today", 0.62rem type, 0.9rem gap.
Full wordmark below (front page) / compact wordmark (inner pages).
Dateline between 1px `--ink` rules: `NO. 001 · SATURDAY, 12 DECEMBER 2026 ·
COVERS MON 7 – SAT 12 DEC · INDIAN STARTUPS AND AI, TWICE A WEEK`.
Sticky section-links bar under the masthead on issue pages: **see §14 —
undecided; do not add, remove or restyle it without asking.** If present,
it must never clip labels on mobile: at 900px and below it scrolls
sideways and both edges fade, so a label at the edge reads as "more".

### 8.2 (Removed) Ticker — do not re-add
The green ticker/carousel strip above the 60-second panel was removed
by the owner on 2026-12-15. Do not re-add a ticker, carousel or marquee
in any form. Because it is gone, the 60-second panel (§8.3) must carry
its own spacing: inset to the content wrap (not full-bleed),
`margin-top: clamp(1.5rem, 4vw, 2.5rem)` below the section bar and the
same below before the Lead; the section bar gets a 1px `--ink` bottom
rule so it reads as its own strip. The panel must never touch the
navbar/section bar.

### 8.3 The 60-second issue
Marigold panel inset to the content wrap (`--accent` bg, `--on-accent`
text, square corners, spacing per §8.2), Archivo 900 title
`The 60-second issue`, bullets numbered `1–5`, text in mono 0.88rem. Data: frontmatter `tldr` array. Absent `tldr` → panel
omitted entirely, no empty box.

### 8.4 The Lead (full width, no rail)
Order: picture (§5; left out if art is missing) → kicker chip `THE LEAD` →
headline → dek → byline (`Tech Calorie desk / date / N min read`) →
intro paragraphs in two columns (one at 900px and below) → pull-quote (only if the issue provides one;
never invent a quote) → Read more expand for the rest. The picture and the
text both span the wrap. Nothing sits beside the Lead.

### 8.5 The Week in Numbers
Forest band (`--panel`), inner wrap, 5 stats. Each stat: numeral
(Archivo 900 tabular, `--accent`, nowrap) / label (mono,
`--dark-text`) / note (serif 0.95rem, `--dark-muted`, ≤2 lines).
**Alignment contract:** one CSS grid, shared row tracks for
numeral/label/note (subgrid or fixed rows) so all numerals share a
baseline, all labels start at the same y, all notes start at the same y;
hairline dividers (`--rule-soft` at low contrast on panel) equal height;
uniform column padding. Long values (`$291–410M`) must fit one line —
size numerals with `clamp()` per breakpoint, never let one wrap.
Data: optional frontmatter `numbers:` list (max 5) of
`{value, label, note}` — values only from the issue's own reporting.
Absent → derive only safe facts (round count, largest round) or omit the
band. Never invent a stat. Source-count figure, if used, comes from one
named constant in `src/site.config.ts` (see §14 for its wording).

### 8.6 Story sections & cards
Sections in issue order: AI · Global, AI · India, The Cheque Book,
Startup Pulse, Policy Watch, Spotted on X (dark, only when present),
One Thing to Read / Bookshelf panel. Labels/intros/scopes come from
`sectionMeta()` in `src/site.config.ts`, keyed by the **exact** `##`
heading text in the Markdown — changing a label means editing the label
value only, never the key or the Markdown heading.
Section header: 5px marigold short rule → Archivo label → count chip
(mono, e.g. `7 STORIES`) → intro line (serif) → 1px `--ink` rule.
Background rhythm: paper, then `--paper-2` tint for AI · India, paper
again, forest for dark sections. Never two tint bands adjacent.
Card: `--card` bg, 2px `--ink` top rule, padding 1.25rem, square corners.
Inside, top to bottom: image (§5; text-only if art missing) → mono chip row (tag +
scope `INDIA`/`GLOBAL`) → Archivo headline (link, outbound) → serif
summary in full → source line `Read at <Publisher> ↗` (Archivo 700) + share button (≥44px target). Equal-height rows; a first story with a
picture takes a full row, and so does an odd last one; **never a blank grid cell**.
Policy Watch: ruled list instead of cards, brick stamp per item.
Spotted on X: dark panel, `--dark-text`, quoted posts attributed + linked.

### 8.7 The Cheque Book (funding section)
Display label `The Cheque Book`; Markdown heading stays
`## Funding Roundup`; table keeps exact 5 columns
(Startup | Amount | Round | Investors | Sector) — `/funding` depends on it.
- Stat strip: rounds count + total/range line. If trackers disagree,
  print the range and name the trackers — never silently pick one number.
- Podium: 3 largest rounds (sort by USD via `toUsdMn`/`INR_PER_USD`,
  display as reported), rank stamps `1/2/3` (marigold chip), amount in
  Archivo tabular, round/investors/sector below, startup name linked.
- Ledger: remaining rounds grouped by stage (`stageOf()` in
  `src/lib/funding.ts`): group label mono, rows = startup (linked) ·
  investors small serif · amount mono right-aligned. Debt/working-capital
  rows carry a brick `DEBT` stamp. Two columns desktop, one mobile.
- Footer link: `See the full funding tracker →` to `/funding/`.
- No bar charts. `/funding/` page: same tokens, stat strip (rounds /
  disclosed total / issues / investors), most-active-investor chips,
  search + round filter, table desktop / stacked cards ≤640px, totals
  computed, never typed by hand.

### 8.8 Dark reading panel (One Thing to Read + Bookshelf)
`--panel` band, two halves (stack on mobile). Left: kicker
`ONE THING TO READ`, headline Archivo `--dark-text`, why-read serif
`--dark-muted`, source line with `↗`. Right: kicker `BOOKSHELF`, current
pick title/author, with the editor's photo of the book if there is one
(text wraps around it; above the text on mobile), or the honest empty
line (§8.9). An issue with its own pick shows only the first sentence of
the note, then `Read why we picked it →` to the book's page; the full
note lives on the Bookshelf and is never repeated here. Otherwise link
`Browse the Bookshelf →`. Omit the whole panel if neither exists.

### 8.9 Bookshelf page (`/bookshelf/`)
Header `THE BOOKSHELF` + "One book worth making time for, every issue."
Data: `## Bookshelf` sections of published issues + `## Featured` list in
`inbox/books.md`. No database, no forms.
- Current pick hero: the editor's photo or typographic cover (§5.2) left, editor's note serif
  right, meta row (Pages / For / Remember — parsed from optional
  `Pages:` / `For:` / `Remember:` lines at the end of the section;
  omit missing fields, never invent), stamp `FROM ISSUE NO. NNN`,
  publisher/Goodreads link if present (never affiliate). Under the note,
  "Why I loved it": the picker's own words in serif italic, signed.
- Every book also has a permanent page, `/bookshelf/<title>/`, with the
  same full entry; issues and the shelf link there.
- The shelf: grid of past picks, each its photo in a 2:3 frame or its
  typographic cover with issue number,
  each linking to its book page. Alternate cover colours (§5.2).
- How-it-works strip: 3 steps (editor reads it → one pick per issue →
  note says who it's for), mono numerals + serif text.
- **Empty state (queue empty):** header + a blank forest cover (issue
  number and slash only) beside the honest line "The first pick lands
  with Issue No. 002." + how-it-works strip. No sample book. Page must look designed with 0, 1 and
  many picks.

### 8.10 Footer
Wordmark (compact), nav row (Today's issue · Archive · Funding ·
Bookshelf · Search · About), line "Curated stories are summarised in our
own words and link to their original publishers ↗", sources line (one
constant, §14). No subscribe CTA, no social-icon row unless owner asks.

### 8.11 Other pages
Archive (issue list, newest first, summary + date + issue no.), Search
(Pagefind), About (manifesto + how the paper is made + corrections
policy), 404 (wordmark + link home), RSS. All use compact masthead,
same tokens/type, no page invents its own style.

## 9. Content & data contracts (design depends on these)

- Issue frontmatter: `issue`, `date`, `title`, `summary`, `tldr[]`,
  `covers`, `image`/`imageAlt`/`imageCredit`, `numbers[]` (optional),
  `draft`. Schema in `src/content.config.ts`; new fields optional +
  backward compatible, documented in CLAUDE.md for `/new-issue`.
- Section headings are exact strings; `site.config.ts` keys must match.
- Story format: `### [Headline](url)`, optional image line, 1–2 sentence
  summary, `*Source: Publisher*`. Parser: `src/lib/parse-issue.ts`
  (+ tests — extend them when you touch the parser).
- Indian number formats in copy: ₹50 Cr, ₹25 lakh, $45 Mn, $2.25 Bn.
  Dates IST. "Reportedly / in talks" when the source hedges.

## 10. Accessibility checklist (every change)

Contrast: body text ≥7:1 on paper; `--muted` ≥4.5:1; marigold never small
text on paper; `--dark-muted` on panel ≥4.5:1. Focus visible (3px
marigold). Alt text real, credits visible. Tap targets ≥44px. Reduced
motion respected. Headings in order (one h1 per page). Skip link present.

## 11. Banned list — if you are about to add any of these, stop

Gradients · shadows · rounded corners · glass/blur · pill buttons ·
emoji as UI · stock photos · AI-generated photos of real subjects ·
giant letter tiles · flat/busy/palette-forced illustrations · robots in
illustrations · people-heavy illustration scenes · vague metaphor
illustrations · same-whitish-background single-subject illustration
sets · ticker/carousel ·
publisher book covers · bar/pie charts · subscribe/email/WhatsApp CTAs ·
forms · popups · contents rail/list · "NEW" stamps · the word in rule 1 ·
rust/orange palette · Inter/Roboto/Poppins/Montserrat/Playfair/Anton/Bebas
fonts · dark-mode toggle · cookie banner (none needed — no cookies) ·
invented stats/testimonials/logos · hard-coded hex in components ·
hard-coded weekly facts in templates.

## 12. How to make a design change safely

1. Read this file + the component you are changing + its data source.
2. Change tokens/components, not one-off inline styles.
3. `npm run build` and `npm run test` pass.
4. Screenshot front page + affected page at 1440 / 390 / 360px, light and
   dark. Check: no overflow, no blank grid cells, Week in Numbers aligned,
   nav not clipped, tap targets ≥44px.
5. Grep built output for banned items: the rule-1 word in UI/meta,
   "subscribe", "Also in this issue", "In this issue", "Who raised",
   "NEW TAB", `<form` with email input.
6. Regression: archive, funding (totals unchanged), search, about, RSS,
   an issue page, OG image, draft hidden in prod / visible in dev.
7. Report: files changed, screenshots, check results pasted, and a
   **"Not actually built"** list for anything skipped or stubbed.
   No silent stubs, no dead buttons.
8. Update this DESIGN.md in the same change if the design itself changed.
9. Do not commit/push until the owner approves screenshots.

## 13. Worked example — adding a new section

Owner approves a new section, say "Hiring". Correct path: add
`'Hiring': { label: 'Hiring', intro: '…', scope: 'INDIA' }` to
`SECTIONS` in `src/site.config.ts` (key = exact `## Hiring` heading),
render with the standard section header + card grid (§8.6), document the
heading in CLAUDE.md, add it to §8.6 of this file, screenshot + checks
(§12). Wrong path: new colours, new card style, contents-rail entry,
hard-coded sample jobs.

## 14. Undecided — do not settle these without the owner

These were left open after the redesign build. **Ask; do not choose.**
1. Source-count wording: owner counts **174** sources (feeds + investor
   watchlists); the project lists 108 feeds. Footer/Week-in-Numbers
   wording must be the owner's exact choice, stored as one constant.
2. Sticky section-links bar on issue pages: keep or remove.
3. RSS link placement: footer vs About page only.
4. Editorial sign-off for figures/pull-quotes added to already-published
   issues: owner approves each, every time.

---

*Design approved by owner from mock, Dec 2026; image system + ticker
removal updated by owner decision 2026-12-15 (§5, §8.2); layout and type
sizes corrected the same day to the look the owner approved. Palette forest & marigold,
Archivo + Source Serif 4 + IBM Plex Mono. When in doubt: print newspaper,
honest numbers, nothing invented, ask before adding.*
