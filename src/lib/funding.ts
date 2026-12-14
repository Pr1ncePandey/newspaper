// Every round from every published issue's Funding Roundup table, for the /funding page.
import { getIssues, parse } from './issues';
import type { FundingRow } from './parse-issue';
import { toUsdMn } from './money';
export { formatUsdMn, isRupees } from './money';

export interface Round extends FundingRow {
  issue: number;
  date: Date;
  slug: string; // issue page, e.g. 2026-12-12
  usdMn: number | null; // for sorting and totals only; ₹ converted at INR_PER_USD
  stage: string; // normalised round for the filter
  investorList: string[];
}

export function stageOf(round: string): string {
  const r = round.toLowerCase();
  if (/pre-?seed/.test(r)) return 'Pre-seed';
  if (/\bseed\b/.test(r)) return 'Seed';
  const series = r.match(/series\s+([a-h])\b/);
  if (series) return `Series ${series[1].toUpperCase()}`;
  if (/debt|working capital|venture debt|ncd/.test(r)) return 'Debt';
  if (/pre-ipo/.test(r)) return 'Pre-IPO';
  if (/bridge/.test(r)) return 'Bridge';
  return 'Other / undisclosed';
}

export const STAGE_ORDER = ['Pre-seed', 'Seed', 'Series A', 'Series B', 'Series C', 'Series D', 'Series E', 'Series F', 'Series G', 'Series H', 'Pre-IPO', 'Bridge', 'Debt', 'Other / undisclosed'];

/** Largest first, comparing in US$; undisclosed amounts last, ties in table order. */
export function bySize<T extends FundingRow>(rows: T[]): T[] {
  return [...rows].sort((a, b) => (toUsdMn(b.amount) ?? -1) - (toUsdMn(a.amount) ?? -1));
}

/** "Bessemer (lead), Prosus, Accel, others" → ["Bessemer", "Prosus", "Accel"] */
export function investorsOf(cell: string): string[] {
  return cell
    .split(/,|;|\band\b|&/)
    .map((s) => s.replace(/\((co-)?leads?\)/gi, '').replace(/\s+/g, ' ').trim())
    .filter((s) => s && s !== '—' && s !== '-' && !/^others?$|^existing investors$|^undisclosed$/i.test(s));
}

export async function getRounds(): Promise<Round[]> {
  const rounds: Round[] = [];
  for (const entry of await getIssues()) {
    for (const row of parse(entry).funding) {
      rounds.push({
        ...row,
        issue: entry.data.issue,
        date: entry.data.date,
        slug: entry.id,
        usdMn: toUsdMn(row.amount),
        stage: stageOf(row.round),
        investorList: investorsOf(row.investors),
      });
    }
  }
  return rounds; // newest issue first, largest round first within an issue (table order)
}

export function tally<T>(items: T[], keys: (t: T) => string[]): [string, number][] {
  const counts = new Map<string, number>();
  for (const it of items) for (const k of new Set(keys(it))) counts.set(k, (counts.get(k) ?? 0) + 1);
  return [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}
