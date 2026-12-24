// Splits an issue's Markdown into the pieces the newspaper layout needs: the Lead,
// sections (## headings), stories (### headings), funding rows (The Cheque Book, /funding)
// and the book pick (/bookshelf).
// The Markdown format itself is documented in CLAUDE.md.
import { Marked } from 'marked';
import { sectionMeta, type SectionMeta } from '../site.config.ts';
import { toUsdMn } from './money.ts';

const md = new Marked({ gfm: true });

// A Markdown link: [text](url). The URL may contain one level of brackets, as on Wikipedia.
const LINK = String.raw`\[([^\]]*)\]\(((?:[^()]|\([^()]*\))*)\)`;

export interface Story {
  id: string;
  title: string;
  link?: string;
  html: string; // the whole story
  // The same story in pieces, for the cards:
  figureHtml: string; // its picture, '' if none
  textHtml: string; // without the picture and the source line
  source?: { publisherHtml: string; moreHtml: string }; // who `link` goes to, and any other sources
}

export interface Section {
  id: string;
  name: string;
  meta: SectionMeta;
  preambleHtml: string; // text before the first story (or the whole section if it has none)
  stories: Story[];
  afterHtml: string; // e.g. the "**Also:**" line after the last story
  count: number; // stories, rounds or bullet points, for the section header
}

export interface FundingRow {
  name: string;
  link?: string;
  amount: string; // '' when unknown ("—" in the table); same for the three below
  round: string;
  investors: string;
  sector: string;
}

export interface Lead {
  title: string;
  dekHtml: string;
  introHtml: string; // shown on the front page
  pullHtml: string; // the pull quote: the Lead's first `>` block, '' if none
  moreHtml: string; // behind "Read more"
  readMinutes: number;
}

export interface FundingText {
  introHtml: string; // text above the table
  afterHtml: string; // text below it
  total: string; // "$291–410 Mn" when trackers disagree, "$410 Mn" when there's one figure, '' if none
}

export interface Book {
  title: string;
  author: string;
  link?: string;
  noteHtml: string;
  pages?: string;
  readers?: string; // who should read it
  remember?: string; // one line to remember
  lovedHtml?: string; // "Why I loved it", in the words of whoever picked it
  photo?: { src: string; alt: string; credit: string }; // the editor's own photo of the book
}

export interface ParsedIssue {
  lead: Lead;
  sections: Section[];
  funding: FundingRow[];
  fundingText: FundingText;
  book?: Book;
  readMinutes: number; // whole issue
}

export function slugify(text: string): string {
  return text
    .toLowerCase()
    .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 60);
}

/**
 * Splits a picture's credit from how it sits in its 16:9 frame. Pictures with words in them (GitHub and
 * Hugging Face cards) and our own illustrations show whole; photographs fill the frame. A suffix in the
 * Markdown title decides otherwise: "Image: Acme | contain" or "| cover".
 */
export function pictureFit(src: string, title = ''): { credit: string; contain: boolean } {
  const [, credit, fit] = title.match(/^(.*?)\s*(?:\|\s*(contain|cover)\s*)?$/s)!;
  const host = URL.canParse(src) ? new URL(src).hostname : '';
  const whole = /(^|\.)(github\.com|githubassets\.com|huggingface\.co)$/.test(host) || credit.startsWith('Illustration:');
  return { credit, contain: fit ? fit === 'contain' : whole };
}

const escapeAttr = (t: string) => t.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');

function render(markdown: string): string {
  let html = md.parse(markdown.trim(), { async: false }) as string;
  // A paragraph that is only an image, ![Alt](url "Image: Credit"), becomes a credited figure.
  // Pictures are hotlinked from the official source; a broken one removes itself.
  html = html.replace(
    /<p>\s*<img src="([^"]+)" alt="([^"]*)"(?: title="([^"]*)")?\s*\/?>\s*<\/p>/g,
    (_, src, alt, title) => {
      const { credit, contain } = pictureFit(src, title);
      return `<figure class="story__figure${contain ? ' story__figure--contain' : ''}"><img src="${src}" alt="${alt}" loading="lazy" decoding="async" ` +
      `referrerpolicy="no-referrer" onerror="this.parentElement.remove()" />` +
      (credit ? `<figcaption>${escapeAttr(credit)}</figcaption>` : '') +
      `</figure>`;
    },
  );
  // "*Source: Publisher*" at the end of a paragraph (or on its own line) becomes a separate,
  // labelled sources line.
  return html
    .replace(
      /\s*<em>(Sources?):\s*([\s\S]*?)<\/em><\/p>/g,
      '</p><p class="sources"><span class="sources__label">$1</span> $2</p>',
    )
    .replace(/<p>\s*<\/p>/g, '');
}

function plain(markdown: string): string {
  return markdown
    .replace(new RegExp(`!?${LINK}`, 'g'), (link, text) => (link.startsWith('!') ? '' : text))
    .replace(/[*_`>#|]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function blocks(markdown: string): string[] {
  return markdown
    .split(/\n\s*\n/)
    .map((b) => b.trim())
    .filter(Boolean);
}

function parseLead(markdown: string): Lead {
  const lines = markdown.trim().split('\n');
  const titleLine = lines.find((l) => l.startsWith('# ')) ?? '# Untitled';
  const rest = lines.filter((l) => l !== titleLine).join('\n');
  const all = blocks(rest);
  const pull = all.find((b) => b.startsWith('>'));
  const parts = all.filter((b) => b !== pull);
  const words = plain(rest).split(' ').length;
  return {
    title: titleLine.slice(2).trim(),
    dekHtml: parts[0] ? render(parts[0]) : '',
    introHtml: render(parts.slice(1, 3).join('\n\n')),
    pullHtml: pull ? render(pull) : '',
    moreHtml: render(parts.slice(3).join('\n\n')),
    readMinutes: Math.max(1, Math.ceil(words / 220)),
  };
}

const known = (cell = '') => plain(cell).replace(/^[—–-]$/, '');

function parseFunding(markdown: string): FundingRow[] {
  const rows: FundingRow[] = [];
  const tableLines = markdown.split('\n').filter((l) => l.trim().startsWith('|'));
  for (const line of tableLines.slice(2)) {
    // skip the header and the |---| separator
    const cells = line.split('|').slice(1, -1).map((c) => c.trim());
    if (cells.length < 2) continue;
    const m = cells[0].match(LINK);
    rows.push({
      name: m ? m[1] : plain(cells[0]),
      link: m ? m[2] : undefined,
      amount: known(cells[1]),
      round: known(cells[2]),
      investors: known(cells[3]),
      sector: known(cells[4]),
    });
  }
  return rows;
}

/** The week's total from the bold $ figures above the table. Trackers often disagree: show the range. */
function fundingTotal(intro: string): string {
  const found = [...intro.matchAll(/\*\*(\$([\d.,]+)\s*(Mn|Bn))\*\*/g)]
    .map((m) => ({ text: m[1], number: m[2], unit: m[3], usd: toUsdMn(m[1]) ?? 0 }))
    .sort((a, b) => a.usd - b.usd);
  const [low, high] = [found[0], found.at(-1)];
  if (!low || !high) return '';
  if (low.usd === high.usd) return low.text;
  return low.unit === high.unit ? `$${low.number}–${high.number} ${low.unit}` : `${low.text}–${high.text}`;
}

function parseFundingText(markdown: string): FundingText {
  const lines = markdown.split('\n').slice(1); // drop the heading
  const isRow = lines.map((l) => l.trim().startsWith('|'));
  const first = isRow.indexOf(true);
  const intro = lines.slice(0, first === -1 ? undefined : first).join('\n');
  const after = first === -1 ? '' : lines.slice(isRow.lastIndexOf(true) + 1).join('\n');
  return { introHtml: render(intro), afterHtml: render(after), total: fundingTotal(intro) };
}

/**
 * `**Title** by Author` on the first line, an optional photo line, then the note, then optional
 * `Why I loved it: …` / Pages / For / Remember lines.
 */
function parseBook(markdown: string): Book | undefined {
  const meta: Record<string, string> = {};
  const photo = markdown.match(/^!\[([^\]]*)\]\((\S+?)(?:\s+"([^"]*)")?\)\s*$/m);
  if (photo) markdown = markdown.replace(photo[0], '');
  const loved = markdown.match(/^Why I loved it:\s*(.+)$/m);
  if (loved) markdown = markdown.replace(loved[0], '');
  // Meta lines sit on their own lines, or together on one line split by " · ".
  const kept = markdown.split('\n').filter((line) => {
    const bits = line.split(' · ').map((b) => b.trim().match(/^(Pages|For|Remember):\s*(.+)$/));
    if (!bits.every(Boolean)) return true;
    for (const b of bits) meta[b![1]] = plain(b![2]).replace(/^["“](.*)["”]$/, '$1');
    return false;
  });
  const body = kept.join('\n').trim();
  const [head, ...rest] = body.split('\n');
  const m = head.match(/\*\*(.+?)\*\*(.*)$/);
  if (!m) return undefined;
  return {
    title: plain(m[1]),
    author: plain(m[2]).replace(/^,?\s*by\s+/i, ''),
    link: body.match(LINK)?.[2],
    noteHtml: render(rest.join('\n')),
    pages: meta.Pages,
    readers: meta.For,
    remember: meta.Remember,
    ...(loved && { lovedHtml: render(loved[1]) }),
    ...(photo && { photo: { src: photo[2], alt: photo[1], credit: photo[3] ?? '' } }),
  };
}

/** The first sentence of a book's note: the issue shows this, the Bookshelf the whole note. */
export function firstSentence(noteHtml: string): string {
  const text = (noteHtml.match(/<p>([\s\S]*?)<\/p>/)?.[1] ?? '').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
  const [first] = new Intl.Segmenter('en', { granularity: 'sentence' }).segment(text);
  return first?.segment.trim() ?? '';
}

/** The "## Featured" list in inbox/books.md: `#<issue> Title | Author`. */
export function parseFeatured(markdown: string): { issue: number; title: string; author: string }[] {
  const list = markdown.replace(/<!--[\s\S]*?-->/g, '').split(/^## Featured\s*$/m)[1] ?? '';
  return [...list.matchAll(/^\s*(?:[-*]\s+)?#(\d+)\s+([^|\n]+?)\s*(?:\|\s*([^|\n]+?)\s*)?(?:\|.*)?$/gm)].map((m) => ({
    issue: Number(m[1]),
    title: m[2],
    author: m[3] ?? '',
  }));
}

/** Split a story's HTML into picture, text and sources for its card. */
function storyParts(html: string): Pick<Story, 'figureHtml' | 'textHtml' | 'source'> {
  const figureHtml = html.match(/<figure class="story__figure[^"]*">[\s\S]*?<\/figure>/)?.[0] ?? '';
  const line = html.match(/<p class="sources"><span class="sources__label">(Sources?)<\/span> ([\s\S]*?)<\/p>\s*$/);
  const textHtml = html.replace(figureHtml, '').replace(line?.[0] ?? '', '').trim();
  if (!line) return { figureHtml, textHtml };
  // "Source: A; also B, C" or "Sources: A, B". The first one is where the headline links.
  // A ";" that ends an HTML entity (&amp;) is not a separator.
  const end = line[2].search(line[1] === 'Sources' ? /(?<!&#?\w+);|,/ : /(?<!&#?\w+);/);
  const first = end === -1 ? line[2] : line[2].slice(0, end);
  return {
    figureHtml,
    textHtml,
    source: {
      publisherHtml: first.replace(/<[^>]+>/g, '').trim(),
      moreHtml: end === -1 ? '' : line[2].slice(end + 1).trim().replace(/^also\s+/i, ''),
    },
  };
}

function parseSection(chunk: string): Section {
  const newline = chunk.indexOf('\n');
  const name = (newline === -1 ? chunk : chunk.slice(0, newline)).trim();
  const body = newline === -1 ? '' : chunk.slice(newline + 1);
  const [preamble, ...storyChunks] = body.split(/^### /m);
  const stories: Story[] = [];
  let afterHtml = '';
  storyChunks.forEach((s, i) => {
    const nl = s.indexOf('\n');
    const heading = (nl === -1 ? s : s.slice(0, nl)).trim();
    let text = nl === -1 ? '' : s.slice(nl + 1);
    if (i === storyChunks.length - 1) {
      const also = text.search(/^\*\*Also:?\*\*/m);
      if (also !== -1) {
        afterHtml = render(text.slice(also));
        text = text.slice(0, also);
      }
    }
    const link = heading.match(`^${LINK}$`);
    const title = link ? link[1] : plain(heading);
    const html = render(text);
    stories.push({ id: slugify(title), title, link: link?.[2], html, ...storyParts(html) });
  });
  const bullets = (preamble.match(/^\s*[-*] /gm) ?? []).length;
  const rows = parseFunding(preamble).length;
  return {
    id: slugify(name),
    name,
    meta: sectionMeta(name),
    preambleHtml: render(preamble),
    stories,
    afterHtml,
    count: stories.length || rows || bullets,
  };
}

export function parseIssue(body: string): ParsedIssue {
  const [leadChunk, ...sectionChunks] = body.split(/^## /m);
  const sections = sectionChunks.map(parseSection);
  const fundingChunk = sectionChunks.find((c) => /^Funding/i.test(c.trim())) ?? '';
  const bookChunk = sectionChunks.find((c) => /^Bookshelf/i.test(c.trim()));
  const words = plain(body).split(' ').length;
  return {
    lead: parseLead(leadChunk),
    sections,
    funding: parseFunding(fundingChunk),
    fundingText: parseFundingText(fundingChunk),
    book: bookChunk ? parseBook(bookChunk.slice(bookChunk.indexOf('\n') + 1)) : undefined,
    readMinutes: Math.max(1, Math.round(words / 230)),
  };
}
