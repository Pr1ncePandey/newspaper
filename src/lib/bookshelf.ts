// Every book pick, newest first: from published issues' `## Bookshelf` sections, plus any in the
// "## Featured" list of inbox/books.md whose issue has no such section.
import featuredList from '../../inbox/books.md?raw';
import { getIssues, parse } from './issues';
import { parseFeatured, slugify, type Book } from './parse-issue';

export interface Pick extends Partial<Book> {
  title: string;
  author: string;
  issue: number;
  slug: string; // issue page
  page: string; // the book's own page
}

export interface Shelf {
  picks: Pick[];
  firstIssue: number; // where the first pick is, or the next issue when there is none yet
}

export async function getShelf(): Promise<Shelf> {
  const issues = await getIssues();
  const featured = parseFeatured(featuredList);
  const picks = issues.flatMap((entry): Pick[] => {
    const issue = entry.data.issue;
    const book = parse(entry).book ?? featured.find((f) => f.issue === issue);
    return book ? [{ ...book, issue, slug: entry.id, page: `/bookshelf/${slugify(book.title)}/` }] : [];
  });
  return { picks, firstIssue: picks.at(-1)?.issue ?? (issues[0]?.data.issue ?? 0) + 1 };
}
