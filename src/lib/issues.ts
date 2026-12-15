import type { ImageMetadata } from 'astro';
import { getImage } from 'astro:assets';
import { getCollection, type CollectionEntry } from 'astro:content';
import { parseIssue, type ParsedIssue } from './parse-issue';
import { SITE } from '../site.config';

export type Issue = CollectionEntry<'issues'>;

/** Published issues, newest first. Drafts are visible in `npm run dev` only. */
export async function getIssues(): Promise<Issue[]> {
  const all = await getCollection('issues', ({ data }) => import.meta.env.DEV || !data.draft);
  return all.sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf());
}

// Story pictures kept in src/content/issues/images/, resized for the web: file name → URL.
const files = import.meta.glob<{ default: ImageMetadata }>('../content/issues/images/*.{webp,png,jpg,jpeg}', { eager: true });
const localPictures = new Map(
  await Promise.all(
    Object.entries(files).map(async ([path, { default: src }]) => {
      const { src: url } = await getImage({ src, width: Math.min(1280, src.width), format: 'webp' });
      return [path.split('/').at(-1)!, url] as const;
    }),
  ),
);

export function parse(entry: Issue): ParsedIssue {
  // ![Alt](./images/file.webp "Credit") → its built URL.
  const body = (entry.body ?? '').replace(/^(!\[[^\]]*\]\()\.\/images\/([^\s)]+)(.*)$/gm, (_, start, file, rest) => {
    const url = localPictures.get(file);
    if (!url) throw new Error(`${entry.id}: images/${file} is missing or not a webp, png or jpg`);
    return start + url + rest;
  });
  return parseIssue(body);
}

/** "Fri 11 – Mon 14 Dec": from the previous issue's date to the day before this one. */
export function coverage(entry: Issue, older?: Issue): string | undefined {
  if (entry.data.covers) return entry.data.covers;
  if (!older) return undefined;
  const start = older.data.date;
  const end = new Date(entry.data.date.valueOf() - 24 * 3600 * 1000);
  const day = (d: Date) => formatDate(d, { weekday: 'short', day: 'numeric' });
  return `${day(start)} – ${day(end)} ${formatDate(end, { month: 'short' })}`;
}

/** 1 → "001" */
export const issueNo = (n: number) => String(n).padStart(3, '0');

/** Newest issue first; returns [entry, the issue before it]. */
export async function withPrevious(slug?: string): Promise<[Issue | undefined, Issue | undefined]> {
  const all = await getIssues();
  const i = slug ? all.findIndex((e) => e.id === slug) : 0;
  return [all[i], all[i + 1]];
}

export function formatDate(d: Date, opts: Intl.DateTimeFormatOptions = { dateStyle: 'full' }) {
  return new Intl.DateTimeFormat('en-IN', { ...opts, timeZone: 'Asia/Kolkata' }).format(d);
}

/** schema.org NewsArticle for an issue page. */
export function articleLd(entry: Issue, site: URL) {
  const url = new URL(`/issues/${entry.id}/`, site).href;
  const org = { '@type': 'Organization', name: SITE.name, url: new URL('/', site).href };
  return {
    '@context': 'https://schema.org',
    '@type': 'NewsArticle',
    headline: entry.data.title,
    description: entry.data.summary,
    datePublished: entry.data.date.toISOString(),
    dateModified: entry.data.date.toISOString(),
    url,
    mainEntityOfPage: url,
    image: [new URL(`/og/${entry.id}.png`, site).href],
    author: org,
    publisher: { ...org, logo: { '@type': 'ImageObject', url: new URL('/icon-512.png', site).href } },
  };
}
