// Social preview card per issue (/og/<issue-date>.png) plus a site-wide one (/og/default.png).
import type { APIRoute } from 'astro';
import { getIssues, parse, formatDate } from '../../lib/issues';
import { card } from '../../lib/og';

export async function getStaticPaths() {
  const issues = await getIssues();
  return [
    ...issues.map((entry) => ({ params: { slug: entry.id }, props: { entry } })),
    { params: { slug: 'default' }, props: { entry: undefined } },
  ];
}

export const GET: APIRoute = async ({ props }) => {
  const entry = props.entry as Awaited<ReturnType<typeof getIssues>>[number] | undefined;
  let image: Uint8Array;
  if (!entry) {
    image = await card({ title: 'Indian startups and AI, twice a week. Funding, launches, policy and original analysis.' });
  } else {
    const { funding, readMinutes } = parse(entry);
    const no = String(entry.data.issue).padStart(3, '0');
    const date = formatDate(entry.data.date, { day: 'numeric', month: 'short', year: 'numeric' });
    const bits = [funding.length ? `${funding.length} funding rounds` : '', `${readMinutes} min read`];
    image = await card({ kicker: `No. ${no} · ${date}`, title: entry.data.title, footer: bits.filter(Boolean).join(' · ') });
  }
  return new Response(image, { headers: { 'Content-Type': 'image/png' } });
};
