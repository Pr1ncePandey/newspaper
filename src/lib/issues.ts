import { getCollection, type CollectionEntry } from 'astro:content';
import { parseIssue, type ParsedIssue } from './parse-issue';

export type Issue = CollectionEntry<'issues'>;

/** Published issues, newest first. Drafts are visible in `npm run dev` only. */
export async function getIssues(): Promise<Issue[]> {
  const all = await getCollection('issues', ({ data }) => import.meta.env.DEV || !data.draft);
  return all.sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf());
}

export function parse(entry: Issue): ParsedIssue {
  return parseIssue(entry.body ?? '');
}

export function formatDate(d: Date, opts: Intl.DateTimeFormatOptions = { dateStyle: 'full' }) {
  return new Intl.DateTimeFormat('en-IN', { ...opts, timeZone: 'Asia/Kolkata' }).format(d);
}
