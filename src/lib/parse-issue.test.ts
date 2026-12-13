// Run with: npm test
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { parseIssue } from './parse-issue.ts';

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

test('teasers do not stop at Rs. or U.S.', () => {
  assert.equal(wiki.dek, 'The company raised Rs. 50 crore.');
  assert.equal(plain.dek, 'U.S. regulators cleared the deal.');
});

test('an unknown amount or round is empty', () => {
  assert.deepEqual(issue.funding[1], { name: 'Baz', link: undefined, amount: '', round: '', investors: '', sector: '' });
});
