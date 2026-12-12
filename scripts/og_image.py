"""Print the share image (og:image) an official page declares, for story pictures.

Use it on the company's, lab's or government body's OWN announcement page for a story (found by the
editor or /new-issue), never on news outlets' pages. It reads only the page's <meta> tags, once.

    .venv/bin/python scripts/og_image.py https://openai.com/index/introducing-gpt-6-3-astra/ [more urls]

For each URL it prints the image URL, its alt text when the page gives one, and the ready-made
Markdown line to paste under the story's ### headline. Check the picture is about the story (pages
often reuse a generic banner) before using it.
"""

import html
import re
import sys
import urllib.parse

from collectors import download

META = re.compile(r"<meta\b[^>]*>", re.I)


def meta_tags(page):
    tags = {}
    for tag in META.findall(page):
        key = re.search(r"(?:property|name)\s*=\s*[\"']([^\"']+)", tag, re.I)
        val = re.search(r"content\s*=\s*[\"']([^\"']*)", tag, re.I)
        if key and val:
            tags.setdefault(key.group(1).lower(), html.unescape(val.group(1)).strip())
    return tags


def main(urls):
    for url in urls:
        try:
            page = download(url, timeout=20).decode("utf-8", "replace")
        except Exception as exc:
            print("%s\n  failed: %s\n" % (url, exc))
            continue
        tags = meta_tags(page)
        image = tags.get("og:image") or tags.get("twitter:image")
        if not image:
            print("%s\n  no share image declared\n" % url)
            continue
        image = urllib.parse.urljoin(url, image)
        alt = tags.get("og:image:alt") or tags.get("twitter:image:alt") or ""
        site = tags.get("og:site_name") or urllib.parse.urlsplit(url).netloc.removeprefix("www.")
        print(url)
        print("  image: %s" % image)
        if alt:
            print("  alt:   %s" % alt)
        print('  ![%s](%s "Image: %s")\n' % (alt or "DESCRIBE THE PICTURE", image, site))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
