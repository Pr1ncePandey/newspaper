// Every round from every published issue's Funding Roundup table, for the /funding page.
import { getIssues, parse } from './issues';
import type { FundingRow } from './parse-issue';
import { INR_PER_USD } from '../site.config';

export interface Round extends FundingRow {
  issue: number;
  date: Date;
  slug: string; // issue page, e.g. 2026-12-12
  usdMn: number | null; // for sorting and totals only; ₹ converted at INR_PER_USD
  stage: string; // normalised round for the filter
  investorList: string[];
}

/** "$100 Mn", "$2.25 Bn", "₹250 Cr", "₹25 lakh", "$10 Mn+" → millions of US dollars. */
export function toUsdMn(amount: string): number | null {
  const m = amount.replace(/,/g, '').match(/(₹|\$|Rs\.?|INR|USD)\s*([\d.]+)\s*(Bn|Mn|Cr|crore|lakh|L|K)?/i);
  if (!m) return null;
  const n = parseFloat(m[2]);
  if (!isFinite(n)) return null;
  const inr = /₹|Rs|INR/i.test(m[1]);
  const unit = (m[3] ?? '').toLowerCase();
  if (inr) {
    const rupees = n * (unit === 'cr' || unit === 'crore' ? 1e7 : unit === 'lakh' || unit === 'l' ? 1e5 : 1);
    return rupees / INR_PER_USD / 1e6;
  }
  return n * (unit === 'bn' ? 1000 : unit === 'k' ? 0.001 : unit === 'mn' ? 1 : 1e-6);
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

export function formatUsdMn(n: number): string {
  return n >= 1000 ? `$${(n / 1000).toFixed(2).replace(/\.?0+$/, '')} Bn` : `$${n >= 10 ? Math.round(n) : n.toFixed(1)} Mn`;
}
