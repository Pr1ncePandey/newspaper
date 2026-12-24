// Run with: npm test
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { parseFeatured, parseIssue, pictureFit, firstSentence } from './parse-issue.ts';

const issue = parseIssue(`# Lead

dek

## Funding Roundup

| Startup | Amount | Round |
|---|---|---|
| [Foo](https://a.com/x_(y)) (fka Bar) | $5 Mn | Seed |
| Baz | — | — |

## Startup Pulse

### [Wiki story](https://en.wikipedia.org/wiki/Foo_(bar))
The company raised Rs. 50 crore. It is in the U.S. market.

### [Plain story](https://a.com/b)
U.S. regulators cleared the deal. Next.
`);
const [wiki, plain] = issue.sections[1].stories;

test('links with brackets in the URL keep their title and link', () => {
  assert.equal(wiki.title, 'Wiki story');
  assert.equal(wiki.link, 'https://en.wikipedia.org/wiki/Foo_(bar)');
  assert.equal(plain.link, 'https://a.com/b');
  assert.equal(issue.funding[0].link, 'https://a.com/x_(y)');
});

test('a story splits into picture, text and sources', () => {
  const [a, b, c] = parseIssue(`# L

## AI: Global

### [A](https://a.com)
![Alt](https://a.com/p.jpg "Image: A")

Text of A. *Source: Johnson & Co; also [CNBC](https://c.com), D*

### [B](https://b.com)
Text of B. *Sources: ET, Indian Startup News*

### [C](https://c.com)
Text of C. *Source: WSJ, via Bloomberg*
`).sections[0].stories;
  assert.match(a.figureHtml, /p\.jpg/);
  assert.equal(a.textHtml, '<p>Text of A.</p>');
  assert.deepEqual(a.source, { publisherHtml: 'Johnson &amp; Co', moreHtml: '<a href="https://c.com">CNBC</a>, D' });
  assert.deepEqual(b.source, { publisherHtml: 'ET', moreHtml: 'Indian Startup News' });
  assert.equal(b.figureHtml, '');
  assert.deepEqual(c.source, { publisherHtml: 'WSJ, via Bloomberg', moreHtml: '' });
});

const total = (intro: string) => parseIssue(`# L\n\n## Funding Roundup\n\n${intro}\n\n| A | B |\n|---|---|\n| x | $1 Mn |\n\nAfter.`).fundingText;

test('the funding total shows the range when trackers disagree', () => {
  assert.equal(total('X says **$410 Mn**, Y says **$291 Mn**, Z **$403 Mn**. Two $100 Mn rounds.').total, '$291–410 Mn');
  assert.equal(total('X says **$900 Mn**, Y **$1.2 Bn**.').total, '$900 Mn–$1.2 Bn');
  assert.equal(total('X says **$410 Mn**.').total, '$410 Mn');
  assert.equal(total('No figure.').total, '');
  assert.equal(total('No figure.').afterHtml.trim(), '<p>After.</p>');
});

test("the Lead's first quote is the pull quote, and the rest keeps its order", () => {
  const { lead } = parseIssue('# T\n\ndek\n\none\n\n> strong\n\ntwo\n\nthree');
  assert.match(lead.pullHtml, /strong/);
  assert.match(lead.introHtml, /one[\s\S]*two/);
  assert.match(lead.moreHtml, /three/);
});

test('a book pick, with and without its meta lines', () => {
  const book = (md: string) => parseIssue(`# L\n\n## Bookshelf\n\n${md}`).book;
  const full = book('**[Title](https://p.com/b)** by A. B. Author\n\nThe note.\n\nPages: 224\nFor: founders who sell\nRemember: "one line"');
  assert.deepEqual(full, {
    title: 'Title', author: 'A. B. Author', link: 'https://p.com/b', noteHtml: '<p>The note.</p>\n',
    pages: '224', readers: 'founders who sell', remember: 'one line',
  });
  assert.equal(book('**T** by A\n\nNote.\n\nPages: 10 · For: anyone')?.readers, 'anyone');
  assert.equal(book('**T** by A\n\nNote.')?.pages, undefined);
  assert.equal(parseIssue('# L').book, undefined);
});

test('the Featured list in books.md, ignoring its comment and the queue', () => {
  const md = '## Up next\n#9 No | No\n## Featured\n<!-- "#<issue> Title | Author" -->\n';
  assert.deepEqual(parseFeatured(md), []);
  assert.deepEqual(parseFeatured(`${md}#2 Book | Jo\n- #3 Other | Al | note\n`), [
    { issue: 2, title: 'Book', author: 'Jo' },
    { issue: 3, title: 'Other', author: 'Al' },
  ]);
});

test('an unknown amount or round is empty', () => {
  assert.deepEqual(issue.funding[1], { name: 'Baz', link: undefined, amount: '', round: '', investors: '', sector: '' });
});

test('photographs fill the frame; cards with words and illustrations show whole', () => {
  const fit = (src: string, title?: string) => pictureFit(src, title).contain;
  assert.equal(fit('https://cdn.openai.com/a.jpg', 'Image: OpenAI'), false);
  assert.equal(fit('https://opengraph.githubassets.com/1/a/b', 'Image: GitHub'), true);
  assert.equal(fit('https://cdn-thumbnails.huggingface.co/a.png', 'Image: Hugging Face'), true);
  assert.equal(fit('https://notgithub.com/a.png'), false);
  assert.equal(fit('/illustrations/a.svg', 'Illustration: Tech Calorie'), true);
});

test('a fit suffix overrides the default and stays out of the credit', () => {
  assert.deepEqual(pictureFit('https://a.com/b.png', 'Image: Acme | contain'), { credit: 'Image: Acme', contain: true });
  assert.deepEqual(pictureFit('https://github.com/b.png', 'Photo: A | cover'), { credit: 'Photo: A', contain: false });
  const { figureHtml, textHtml } = parseIssue(`# L

## AI: Global

### [A](https://a.com)
![Alt](https://a.com/b.png "Image: Acme | contain")

Text. *Source: Acme*
`).sections[0].stories[0];
  assert.match(figureHtml, /class="story__figure story__figure--contain"/);
  assert.match(figureHtml, /<figcaption>Image: Acme<\/figcaption>/);
  assert.equal(textHtml, '<p>Text.</p>');
});

test('a book pick keeps its own link when critics are quoted', () => {
  const { book } = parseIssue(`# Lead

dek

## Bookshelf

**[Book Lovers](https://publisher.com/book-lovers)** by Emily Henry

A sharp literary agent goes to a small town.

What critics say: "A heartfelt read" ([Kirkus Reviews](https://kirkus.com/review))

For: anyone who loves books about books
`);
  assert.equal(book?.title, 'Book Lovers');
  assert.equal(book?.author, 'Emily Henry');
  assert.equal(book?.link, 'https://publisher.com/book-lovers');
  assert.match(book!.noteHtml, /What critics say.*href="https:\/\/kirkus\.com\/review"/);
  assert.equal(book?.readers, 'anyone who loves books about books');
});

test("a book pick takes the editor's photo out of the note", () => {
  const { book } = parseIssue(`# Lead

dek

## Bookshelf

**Book Lovers** by Emily Henry

![The book on a table](/book.webp "Photo: @editor")

A sharp literary agent. [Publisher](https://publisher.com/book)
`);
  assert.deepEqual(book?.photo, { src: '/book.webp', alt: 'The book on a table', credit: 'Photo: @editor' });
  assert.equal(book?.author, 'Emily Henry');
  assert.equal(book?.link, 'https://publisher.com/book');
  assert.doesNotMatch(book!.noteHtml, /img|book\.webp/);
});

test('the issue gets the first sentence of a book note, the Bookshelf gets all of it', () => {
  const { book } = parseIssue(`# Lead

dek

## Bookshelf

**[A Book](https://publisher.com/a)** by B. Author

An agent & an editor meet in *one* town. They fight.

Why I loved it: It made me laugh. — [@me](https://x.com/me/1)

For: readers
`);
  assert.equal(firstSentence(book!.noteHtml), 'An agent &amp; an editor meet in one town.');
  assert.match(book!.noteHtml, /They fight/);
  assert.doesNotMatch(book!.noteHtml, /loved/);
  assert.match(book!.lovedHtml!, /made me laugh.*href="https:\/\/x\.com\/me\/1"/);
  assert.equal(book?.link, 'https://publisher.com/a');
  assert.equal(book?.readers, 'readers');
  assert.equal(firstSentence(''), '');
});
