// Round sizes: parse "$100 Mn" / "₹250 Cr" and convert ₹ to $ for comparison.
import { INR_PER_USD } from '../site.config.ts';

const isInr = (t: string) => /₹|Rs|INR/i.test(t);

/** "$100 Mn", "$2.25 Bn", "₹250 Cr", "₹25 lakh", "$10 Mn+" → millions of US dollars. */
export function toUsdMn(amount: string): number | null {
  const m = amount.replace(/,/g, '').match(/(₹|\$|Rs\.?|INR|USD)\s*([\d.]+)\s*(Bn|Mn|Cr|crore|lakh|L|K)?/i);
  if (!m) return null;
  const n = parseFloat(m[2]);
  if (!isFinite(n)) return null;
  const unit = (m[3] ?? '').toLowerCase();
  if (isInr(m[1])) {
    const rupees = n * (unit === 'cr' || unit === 'crore' ? 1e7 : unit === 'lakh' || unit === 'l' ? 1e5 : 1);
    return rupees / INR_PER_USD / 1e6;
  }
  return n * (unit === 'bn' ? 1000 : unit === 'k' ? 0.001 : unit === 'mn' ? 1 : 1e-6);
}

/** True when the amount is in rupees, so a $ equivalent is worth showing. */
export function isRupees(amount: string): boolean {
  return isInr(amount) && toUsdMn(amount) !== null;
}

export function formatUsdMn(n: number): string {
  if (n >= 1000) return `$${(n / 1000).toFixed(2).replace(/\.?0+$/, '')} Bn`;
  return `$${n >= 10 ? Math.round(n) : n.toFixed(1)} Mn`;
}

export { INR_PER_USD };
