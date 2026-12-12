import rss from '@astrojs/rss';
import { getIssues } from '../lib/issues';
import { SITE } from '../site.config';

export async function GET(context) {
  const issues = await getIssues();
  return rss({
    title: SITE.name,
    description: SITE.description,
    site: context.site,
    items: issues.map((i) => ({
      title: `#${i.data.issue}: ${i.data.title}`,
      pubDate: i.data.date,
      description: i.data.summary,
      link: `/issues/${i.id}/`,
    })),
  });
}
