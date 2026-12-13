// Splits an issue's Markdown into the pieces the newspaper layout needs: the Lead,
// sections (## headings), stories (### headings) and funding rows (front-page index, /funding).
// The Markdown format itself is documented in CLAUDE.md.
import { Marked } from 'marked';
import { sectionMeta, type SectionMeta } from '../site.config.ts';
import { formatUsdMn, isRupees, toUsdMn, INR_PER_USD } from './money.ts';

const md = new Marked({ gfm: true });

// A Markdown link: [text](url). The URL may contain one level of brackets, as on Wikipedia.
const LINK = String.raw`\[([^\]]*)\]\(((?:[^()]|\([^()]*\))*)\)`;

export interface Story {
  id: string;
  title: string;
  link?: string;
  html: string;
  dek: string; // plain-text teaser for the front-page index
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
  moreHtml: string; // behind "Read more"
  readMinutes: number;
}

export interface ParsedIssue {
  lead: Lead;
  sections: Section[];
  funding: FundingRow[];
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

const escapeAttr = (t: string) => t.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');

function render(markdown: string): string {
  let html = md.parse(markdown.trim(), { async: false }) as string;
  // A paragraph that is only an image, ![Alt](url "Image: Credit"), becomes a credited figure.
  // Pictures are hotlinked from the official source; a broken one removes itself.
  html = html.replace(
    /<p>\s*<img src="([^"]+)" alt="([^"]*)"(?: title="([^"]*)")?\s*\/?>\s*<\/p>/g,
    (_, src, alt, credit) =>
      `<figure class="story__figure"><img src="${src}" alt="${alt}" loading="lazy" decoding="async" ` +
      `referrerpolicy="no-referrer" onerror="this.parentElement.remove()" />` +
      (credit ? `<figcaption>${escapeAttr(credit)}</figcaption>` : '') +
      `</figure>`,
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

function teaser(markdown: string, max = 120): string {
  const first = markdown.split(/\n\s*\n/).find((b) => b.trim() && !/^(\*Sources?:|!\[)/.test(b.trim())) ?? '';
  const text = plain(first);
  const sentence = text.match(/^.*?(?<!\b(?:Rs|U\.S|U\.K|Mr|Ms|Dr|vs))[.!?](\s|$)/)?.[0].trim() ?? text;
  const out = sentence.length <= max ? sentence : sentence.slice(0, max).replace(/\s+\S*$/, '') + '…';
  return out;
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
  const parts = blocks(rest);
  const words = plain(rest).split(' ').length;
  return {
    title: titleLine.slice(2).trim(),
    dekHtml: parts[0] ? render(parts[0]) : '',
    introHtml: render(parts.slice(1, 3).join('\n\n')),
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

/** Funding table: add an approximate $ figure after each ₹ amount, and a note on the rate under the table. */
function withDollars(markdown: string): string {
  let converted = false;
  const lines = markdown.split('\n');
  let row = 0;
  const out = lines.map((line) => {
    if (!line.trim().startsWith('|')) return line;
    row++;
    if (row <= 2) return line; // header and |---| separator
    const cells = line.split('|');
    const amount = cells[2] ?? '';
    const usd = isRupees(amount) ? toUsdMn(amount) : null;
    if (usd === null) return line;
    converted = true;
    cells[2] = ` ${amount.trim()} <span class="fx">≈ ${formatUsdMn(usd)}</span> `;
    return cells.join('|');
  });
  if (!converted) return markdown;
  // the note goes right after the table's last row
  const last = out.map((l) => l.trim().startsWith('|')).lastIndexOf(true);
  out.splice(last + 1, 0, '', `<p class="fx-note">≈ $ converts ₹ at ₹${INR_PER_USD}/$, for comparison only.</p>`);
  return out.join('\n');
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
    stories.push({ id: slugify(title), title, link: link?.[2], html: render(text), dek: teaser(text) });
  });
  const bullets = (preamble.match(/^\s*[-*] /gm) ?? []).length;
  const rows = parseFunding(preamble).length;
  return {
    id: slugify(name),
    name,
    meta: sectionMeta(name),
    preambleHtml: render(/^Funding/i.test(name) ? withDollars(preamble) : preamble),
    stories,
    afterHtml,
    count: stories.length || rows || bullets,
  };
}

export function parseIssue(body: string): ParsedIssue {
  const [leadChunk, ...sectionChunks] = body.split(/^## /m);
  const sections = sectionChunks.map(parseSection);
  const fundingChunk = sectionChunks.find((c) => /^Funding/i.test(c.trim())) ?? '';
  const words = plain(body).split(' ').length;
  return {
    lead: parseLead(leadChunk),
    sections,
    funding: parseFunding(fundingChunk),
    readMinutes: Math.max(1, Math.round(words / 230)),
  };
}
