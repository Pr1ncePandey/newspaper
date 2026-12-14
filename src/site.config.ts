// One place to rename the paper and tune section labels.
export const SITE = {
  name: 'Tech Calorie',
  // The big masthead: two words split by the yellow slash.
  wordmark: ['TECH', 'CALORIE'] as const,
  tagline: 'Indian startups and AI, twice a week',
  description:
    "Tech Calorie is a twice-weekly newspaper on Indian startups and AI: funding, launches, policy, the week's biggest AI news, and original analysis.",
  schedule: 'Every Tuesday & Friday',
  desk: 'Tech Calorie desk', // byline on the Lead
};

// ₹ per US$, used only to compare and total round sizes on /funding.
// Keep in step with `mix.inr_per_usd` in scripts/sources.yaml.
export const INR_PER_USD = 88;

// How many sources `npm run news` reads, shown in the footer. Keep in step with the number of
// entries under `sources:` in scripts/sources.yaml.
export const SOURCES_SCANNED = 108;

export interface SectionMeta {
  label: string; // green label on the page and in the nav
  intro: string; // one-line description next to the label
  tag?: string; // chip on each story card
  scope?: 'INDIA' | 'GLOBAL'; // next to the chip on story cards
  dark?: boolean; // full-width dark green panel
}

// Keyed by the issue's `##` heading text.
const SECTIONS: Record<string, SectionMeta> = {
  'AI: Global': { label: 'AI · Global', intro: 'The AI news that mattered this week, from everywhere.', tag: 'AI', scope: 'GLOBAL' },
  'AI: India': { label: 'AI · India', intro: 'What India’s AI builders, labs and companies did this week.', tag: 'AI', scope: 'INDIA' },
  'Funding Roundup': { label: 'The Cheque Book', intro: 'Every Indian round we could confirm this issue, biggest first.', scope: 'INDIA' },
  'Startup Pulse': { label: 'Startup pulse', intro: 'Listings, deals, results and shutdowns from Indian startups.', tag: 'Startups', scope: 'INDIA' },
  'Policy Watch': { label: 'Policy watch', intro: 'What the government and regulators did that affects Indian tech.', scope: 'INDIA' },
  'Spotted on X': { label: 'Spotted on X', intro: 'The most remarkable tech things we came across on X.', dark: true },
  'One Thing to Read': { label: 'One thing to read', intro: 'One long read worth your evening.' },
  Bookshelf: { label: 'Bookshelf', intro: 'One book worth making time for.' },
};

export function sectionMeta(name: string): SectionMeta {
  return SECTIONS[name] ?? { label: name, intro: '' };
}
