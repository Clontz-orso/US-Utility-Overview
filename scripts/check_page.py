"""Check the built site before it is published. Runs in CI after build_html.py and build_downloads.py.

Usage: python scripts/check_page.py [dist]

- The page must stay self-contained: nothing it loads may come from another site. Links people click
  (<a href>), the canonical URL and social-preview tags are fine; scripts, styles, images, frames and
  fetches are not. data: URIs are allowed.
- The files the page links to on its own site (social preview image, downloads) must exist in dist/.
Standard library only.
"""
import html.parser
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'dist'
SITE = 'https://clontz-orso.github.io/US-Utility-Overview/'
page = (DIST / 'index.html').read_text(encoding='utf-8')
problems = []
own_files = set()


class Scan(html.parser.HTMLParser):
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for attr in ('src', 'href', 'srcset', 'poster', 'data'):
            v = (a.get(attr) or '').strip()
            if not v or v.startswith(('#', 'data:')):
                continue
            if tag == 'a' and attr == 'href':
                if v.startswith(SITE) and len(v) > len(SITE):
                    own_files.add(v[len(SITE):].split('#')[0])
                continue
            if tag == 'link' and a.get('rel') == 'canonical':
                continue
            problems.append(f'<{tag} {attr}="{v[:80]}"> loads a resource; the page must be self-contained')
        if tag == 'meta' and (a.get('property') or '').startswith('og:image') and (a.get('content') or '').startswith(SITE):
            own_files.add(a['content'][len(SITE):])


Scan().feed(page)
scripts = re.findall(r'<script(?![^>]*application/json)[^>]*>(.*?)</script>', page, re.S)
for pat in (r'\bfetch\(', r'XMLHttpRequest', r'new WebSocket', r'navigator\.sendBeacon', r'\bimport\(', r'@import'):
    # the bundled libraries mention some of these; only the page's own script (the last one) is checked
    if scripts and re.search(pat, scripts[-1]):
        problems.append(f'page script uses {pat.strip(chr(92))}: the page must not make network requests')
for f in sorted(own_files):
    if not (DIST / f).is_file():
        problems.append(f'page links to {SITE}{f}, but dist/{f} was not built')

if problems:
    print('\n'.join('problem: ' + p for p in problems))
    sys.exit(1)
print(f'ok: page is self-contained; {len(own_files)} linked site files present ({", ".join(sorted(own_files))})')
