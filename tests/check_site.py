#!/usr/bin/env python3
"""FixiFax site checks.

Verifies the site against tests/content-inventory.json (the content of the original
FixiFax page) and checks links, contact email, interactions, console errors and
layout overflow at several screen widths.

Usage:
    pip install playwright && python -m playwright install chromium
    python3 tests/check_site.py                 # serves the repo locally and checks it
    python3 tests/check_site.py https://fixifax.com/   # checks a deployed copy

Exits with status 1 if any check fails.
"""
import functools
import http.server
import json
import pathlib
import re
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
INVENTORY = json.loads((ROOT / 'tests' / 'content-inventory.json').read_text(encoding='utf-8'))
CONTACT = 'mailto:sales@ixitek.com'
OLD_DOMAIN = re.compile('ixi' + 'tech', re.I)  # misspelled domain used by the original page
WIDTHS = [1440, 1280, 1024, 768, 414, 390, 360]

SECTION_SELECTORS = {
    'header': '.site-header',
    'hero': 'section.hero',
    'how-it-works': '#how-it-works',
    'pricing': '#pricing',
    'comparison': '#comparison',
    'faq': '#faq',
    'contact': '#contact',
    'footer': 'footer',
}

# Text of an element including hidden content, with a space at every block boundary.
TEXT_JS = r"""
(el) => {
  const out = [];
  const walk = (n) => {
    if (n.nodeType === 3) { out.push(n.nodeValue); return; }
    if (n.nodeType !== 1) return;
    const tag = n.tagName;
    if (tag === 'SCRIPT' || tag === 'STYLE' || tag === 'TEMPLATE') return;
    const d = getComputedStyle(n).display;
    const block = !(d === 'inline' || d === 'contents');
    if (block) out.push(' ');
    n.childNodes.forEach(walk);
    if (block) out.push(' ');
  };
  walk(el);
  return out.join('').replace(/\s+/g, ' ').trim();
}
"""

norm = lambda s: re.sub(r'\s+', ' ', s or '').strip()


class Report:
    def __init__(self):
        self.failures, self.passes = [], []

    def check(self, ok, label):
        (self.passes if ok else self.failures).append(label)
        return ok


def serve_repo():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    handler = functools.partial(Quiet, directory=str(ROOT))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{srv.server_address[1]}/'


def check_repo_files(r):
    bad = []
    for f in ROOT.rglob('*'):
        if f.is_file() and '.git' not in f.parts and f.suffix not in ('.png', '.jpg', '.ico', '.woff2'):
            if OLD_DOMAIN.search(f.read_text(encoding='utf-8', errors='ignore')):
                bad.append(str(f.relative_to(ROOT)))
    r.check(not bad, f'old (misspelled) email domain absent from all source files {bad or ""}')


def check_content(r, page):
    r.check(page.title() == INVENTORY['title'], f'page title unchanged: {page.title()!r}')
    texts = {}
    for sec, sel in SECTION_SELECTORS.items():
        el = page.query_selector(sel)
        texts[sec] = page.evaluate(TEXT_JS, el) if el else ''
    missing = []
    for i in INVENTORY['items']:
        found = texts.get(i['section'], '').count(norm(i['text']))
        if found < i.get('count', 1):
            missing.append(f"[{i['section']}] {i['text']} (expected {i.get('count', 1)}x, found {found}x)")
    r.check(not missing, f"all {len(INVENTORY['items'])} original text items present in their sections, as often as in the original" + ('' if not missing else ' — MISSING: ' + ' | '.join(missing)))
    order = [page.evaluate("(s) => { const e = document.querySelector(s); return e ? e.getBoundingClientRect().top + scrollY : -1 }", SECTION_SELECTORS[s])
             for s in ['hero', 'how-it-works', 'pricing', 'comparison', 'faq', 'contact', 'footer']]
    r.check(order == sorted(order) and -1 not in order, 'sections appear in the original order')


def check_links(r, page):
    anchors = page.evaluate("""() => [...document.querySelectorAll('a[href]')].map(a => {
        const sec = a.closest('.site-header') ? 'header' : a.closest('footer') ? 'footer' :
                    (a.closest('section') ? (a.closest('section').id || (a.closest('.hero') ? 'hero' : '')) : '');
        return {section: sec, text: a.textContent.replace(/\\s+/g, ' ').trim(), href: a.getAttribute('href')};
    })""")
    pending = page.evaluate("() => [...document.querySelectorAll('.foot-pending')].map(e => e.textContent.trim())")
    for exp in INVENTORY['links']:
        if exp['expected_href'] == 'pending':
            r.check(exp['text'] in pending, f"[{exp['section']}] '{exp['text']}' kept (shown as text — page URL pending)")
        else:
            ok = any(a['section'] == exp['section'] and a['text'] == exp['text'] and a['href'] == exp['expected_href'] for a in anchors)
            r.check(ok, f"[{exp['section']}] '{exp['text']}' -> {exp['expected_href']}")
    mailtos = [a['href'] for a in anchors if a['href'].startswith('mailto:')]
    r.check(mailtos and all(h == CONTACT for h in mailtos), f'all {len(mailtos)} mailto links use {CONTACT}')
    r.check(not [a for a in anchors if a['href'] == '#'], 'no dead "#" links')
    targets = {a['href'] for a in anchors if a['href'].startswith('#')}
    broken = [t for t in targets if not page.query_selector(t)]
    r.check(not broken, f'all {len(targets)} in-page anchor targets exist {broken or ""}')
    html = page.content()
    r.check(not OLD_DOMAIN.search(html), 'old (misspelled) email domain absent from rendered page')


def check_pricing(r, page):
    cards = page.evaluate("""() => [...document.querySelectorAll('#pricingCards .card')].map(c => ({
        name: c.querySelector('h3').textContent, price: c.querySelector('.price').textContent,
        pages: c.querySelector('.pages').textContent, popular: c.classList.contains('popular'),
        badges: c.querySelectorAll('.popular-tag').length,
        cta: c.querySelector('.plan-btn').textContent.trim(), href: c.querySelector('.plan-btn').getAttribute('href')}))""")
    expected = [('Starter', '$150/mo', '1 block (10,000 pages)', False),
                ('Professional', '$750/mo', '5 blocks (50,000 pages)', True),
                ('Business', '$3,000/mo', '20 blocks (200,000 pages)', False),
                ('Enterprise', 'Custom/mo', 'Custom blocks', False)]
    got = [(c['name'], c['price'], c['pages'], c['popular']) for c in cards]
    r.check(got == expected, f'pricing cards render with original plans/prices: {got}')
    r.check(all(c['badges'] == (1 if c['popular'] else 0) for c in cards), 'exactly one "Most Popular" badge, on Professional')
    r.check(all(c['href'] == CONTACT for c in cards), 'every plan button opens ' + CONTACT)


def check_faq(r, page):
    qs = page.query_selector_all('.faq-q')
    r.check(len(qs) == 6, f'6 FAQ questions ({len(qs)})')
    ok = True
    for i, q in enumerate(qs):
        q.scroll_into_view_if_needed(); q.click(); page.wait_for_timeout(420)
        states = page.evaluate("() => [...document.querySelectorAll('.faq-q')].map(b => b.getAttribute('aria-expanded'))")
        h = page.evaluate("(i) => document.querySelectorAll('.faq-a')[i].getBoundingClientRect().height", i)
        ok &= states == ['true' if j == i else 'false' for j in range(len(qs))] and h > 20
    r.check(ok, 'FAQ: each question opens its answer and closes the others')
    qs[5].click(); page.wait_for_timeout(420)
    closed = page.evaluate("() => document.querySelectorAll('.faq-q')[5].getAttribute('aria-expanded')")
    r.check(closed == 'false', 'FAQ: clicking an open question closes it')
    qs[0].focus(); page.keyboard.press('Enter'); page.wait_for_timeout(420)
    r.check(page.evaluate("() => document.querySelectorAll('.faq-q')[0].getAttribute('aria-expanded')") == 'true', 'FAQ: opens with the keyboard (Enter)')
    page.keyboard.press('ArrowDown')
    r.check(page.evaluate("() => document.activeElement === document.querySelectorAll('.faq-q')[1]"), 'FAQ: ArrowDown moves to the next question')
    page.keyboard.press(' '); page.wait_for_timeout(420)
    r.check(page.evaluate("() => document.querySelectorAll('.faq-q')[1].getAttribute('aria-expanded')") == 'true', 'FAQ: opens with the keyboard (Space)')


def check_mobile_nav(r, page):
    t = page.query_selector('.nav-toggle')
    r.check(t is not None and t.is_visible(), 'mobile: menu button visible')
    t.click(); page.wait_for_timeout(300)
    r.check(page.is_visible('#mobile-menu') and t.get_attribute('aria-expanded') == 'true', 'mobile: menu opens')
    page.click('#mobile-menu a[href="#pricing"]'); page.wait_for_timeout(900)
    r.check(not page.is_visible('#mobile-menu') and t.get_attribute('aria-expanded') == 'false', 'mobile: menu closes after choosing a link')
    top = page.evaluate("() => document.getElementById('pricing').getBoundingClientRect().top")
    r.check(-5 < top < 120, f'mobile: menu link scrolls to its section (top={top:.0f}px)')
    t.click(); page.wait_for_timeout(200); page.keyboard.press('Escape'); page.wait_for_timeout(200)
    r.check(not page.is_visible('#mobile-menu'), 'mobile: Escape closes the menu')


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else None
    srv = None
    if not url:
        srv, url = serve_repo()
    r = Report()
    check_repo_files(r)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for w in WIDTHS:
            mobile = w < 768
            ctx = browser.new_context(viewport={'width': w, 'height': 900 if not mobile else 800}, is_mobile=mobile, has_touch=mobile)
            page = ctx.new_page()
            errors = []
            page.on('console', lambda m: errors.append(f'console {m.type}: {m.text}') if m.type == 'error' else None)
            page.on('pageerror', lambda e: errors.append(f'pageerror: {e}'))
            page.on('response', lambda resp: errors.append(f'HTTP {resp.status} {resp.url}') if resp.status >= 400 else None)
            page.on('requestfailed', lambda req: errors.append(f'request failed {req.url}'))
            page.goto(url, wait_until='networkidle')
            page.wait_for_timeout(400)
            sw, iw = page.evaluate("[document.documentElement.scrollWidth, innerWidth]")
            r.check(sw <= iw, f'{w}px: no horizontal page overflow ({sw} <= {iw})')
            if w == 1440:
                check_content(r, page)
                check_links(r, page)
                check_pricing(r, page)
                check_faq(r, page)
                fonts = page.evaluate("() => [document.fonts.check('600 16px Inter'), document.fonts.check('800 32px \"Plus Jakarta Sans\"')]")
                r.check(all(fonts), 'self-hosted fonts load (Inter, Plus Jakarta Sans)')
            if w == 390:
                check_mobile_nav(r, page)
            r.check(not errors, f'{w}px: no console errors / failed requests {errors or ""}')
            ctx.close()
        browser.close()
    if srv:
        srv.shutdown()

    for line in r.passes:
        print('PASS ', line)
    for line in r.failures:
        print('FAIL ', line)
    print(f'\n{len(r.passes)} passed, {len(r.failures)} failed')
    sys.exit(1 if r.failures else 0)


if __name__ == '__main__':
    main()
