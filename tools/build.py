#!/usr/bin/env python3
"""Build the static FixiFax pages from src/.

    python3 tools/build.py          # writes the HTML files and sitemap.xml
    python3 tools/build.py --check  # fails if the committed HTML is out of date (used in CI)

Each page in src/pages/ starts with a one-line comment holding its settings:

    <!--meta {"title": "...", "description": "...", "path": "/privacy/", "out": "privacy/index.html"} -->

Optional keys: "home" (true for the home page), "robots", "scripts" (extra JS files
in assets/js/), "head_extra" ("jsonld"), "sitemap" (false to leave it out).
The shared header and footer live in src/partials/.
"""
import json
import pathlib
import re
import sys

VERSION = '1.1.3'  # bump when CSS/JS change so browsers fetch the new files
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'src'
SITE = 'https://fixifax.com'
LASTMOD = '2026-12-11'

JSONLD = '''<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "Organization",
  "name": "FixiFax",
  "url": "https://fixifax.com/",
  "logo": "https://fixifax.com/assets/img/icon-512.png",
  "description": "White-label internet fax infrastructure. You bring the VoIP carrier; we handle the fax service.",
  "contactPoint": {
    "@type": "ContactPoint",
    "contactType": "sales",
    "email": "sales@ixitek.com",
    "url": "https://fixifax.com/contact/"
  }
}
</script>
'''

META_RE = re.compile(r'^<!--meta (\{.*?\}) -->\n', re.S)


def fill(template, values):
    def sub(m):
        key = m.group(1)
        if key not in values:
            raise KeyError(f'unknown placeholder {{{{{key}}}}}')
        return values[key]
    return re.sub(r'\{\{(\w+)\}\}', sub, template)


def build():
    layout = (SRC / 'layout.html').read_text(encoding='utf-8')
    header = (SRC / 'partials' / 'header.html').read_text(encoding='utf-8').strip()
    footer = (SRC / 'partials' / 'footer.html').read_text(encoding='utf-8').strip()
    outputs, sitemap = {}, []
    for page in sorted((SRC / 'pages').glob('*.html')):
        raw = page.read_text(encoding='utf-8')
        m = META_RE.match(raw)
        if not m:
            raise SystemExit(f'{page.name}: missing <!--meta {{...}} --> first line')
        meta = json.loads(m.group(1))
        body = raw[m.end():].rstrip() + '\n'
        is_home = bool(meta.get('home'))
        nav = {'home': '' if is_home else '/', 'brand_href': '#top' if is_home else '/'}
        scripts = ''.join(f'<script src="/assets/js/{s}?v={VERSION}" defer></script>\n' for s in meta.get('scripts', []))
        values = {
            'title': meta['title'],
            'description': meta['description'],
            'path': meta['path'],
            'robots': meta.get('robots', 'index, follow'),
            'body_class': meta.get('body_class', 'page-' + page.stem),
            'version': VERSION,
            'scripts': scripts,
            'head_extra': JSONLD if meta.get('head_extra') == 'jsonld' else '',
            'header': fill(header, nav),
            'footer': fill(footer, nav),
            'content': fill(body, nav),
        }
        outputs[meta['out']] = fill(layout, values)
        if meta.get('sitemap', True) and 'noindex' not in values['robots']:
            sitemap.append(meta['path'])
    urls = ''.join(f'  <url>\n    <loc>{SITE}{p}</loc>\n    <lastmod>{LASTMOD}</lastmod>\n  </url>\n' for p in sitemap)
    outputs['sitemap.xml'] = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + '</urlset>\n')
    return outputs


def main():
    outputs = build()
    if '--check' in sys.argv:
        stale = [p for p, html in outputs.items()
                 if not (ROOT / p).exists() or (ROOT / p).read_text(encoding='utf-8') != html]
        if stale:
            print('Out of date (run python3 tools/build.py):', ', '.join(stale))
            sys.exit(1)
        print(f'{len(outputs)} files up to date')
        return
    for p, html in outputs.items():
        target = ROOT / p
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding='utf-8')
        print('wrote', p)


if __name__ == '__main__':
    main()
