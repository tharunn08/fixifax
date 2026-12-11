#!/usr/bin/env python3
"""FixiFax site checks.

    pip install playwright && python -m playwright install chromium
    python3 tests/check_site.py                       # serves this folder with PHP and checks it
    python3 tests/check_site.py https://fixifax.com/  # read-only checks of a deployed copy (no form submission)

Checks: pages are built from src/, original content and links (tests/content-inventory.json),
every page and every internal link loads, no console errors or failed requests, no horizontal
overflow, FAQ, mobile menu, pricing cards, savings calculator, contact form end to end
(local only: saved + emailed), spreadsheet checker, status page, code tabs.
Exits with status 1 if anything fails.
"""
import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
INVENTORY = json.loads((ROOT / 'tests' / 'content-inventory.json').read_text(encoding='utf-8'))
OLD_DOMAIN = re.compile('ixi' + 'tech', re.I)  # misspelled domain used by the original page
WIDTHS = [1440, 1280, 1024, 768, 414, 390, 360]
PAGES = ['/', '/contact/', '/contact/thank-you/', '/privacy/', '/terms/', '/integrations/',
         '/integrations/webhook-api/', '/integrations/crm-connectors/', '/integrations/spreadsheet-import/',
         '/status/', '/404.html']
SECTION_SELECTORS = {
    'header': '.site-header', 'hero': 'section.hero', 'how-it-works': '#how-it-works', 'pricing': '#pricing',
    'comparison': '#comparison', 'faq': '#faq', 'contact': '#contact', 'footer': 'footer',
}
TEXT_JS = r"""
(el) => {
  const out = [];
  const walk = (n) => {
    if (n.nodeType === 3) { out.push(n.nodeValue); return; }
    if (n.nodeType !== 1) return;
    if (['SCRIPT', 'STYLE', 'TEMPLATE'].includes(n.tagName)) return;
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
SECTION_OF_LINK_JS = """() => [...document.querySelectorAll('a[href]')].map(a => {
  const sec = a.closest('.site-header') ? 'header' : a.closest('footer') ? 'footer' :
              (a.closest('section') ? (a.closest('section').id || (a.closest('.hero') ? 'hero' : '')) : '');
  return {section: sec, text: a.textContent.replace(/\\s+/g, ' ').trim(), href: a.getAttribute('href')};
})"""
# Elements sticking out past the right edge of the screen (the page clips sideways overflow,
# so scrollWidth alone would hide this). Content inside scrollable boxes and decorative layers is ignored.
OVERFLOW_JS = """() => {
  const vw = document.documentElement.clientWidth, out = [];
  const skip = el => el.closest('.table-scroll, pre, .glow, .band-grid, .band-flow, .fax-sheet, .hp-field, .skip-link, .visually-hidden');
  for (const el of document.querySelectorAll('body *')) {
    if (skip(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width && r.right > vw + 1 && getComputedStyle(el).position !== 'fixed') out.push((el.id ? '#' + el.id : el.tagName.toLowerCase() + '.' + (el.className.baseVal ?? el.className).toString().split(' ')[0]) + ' right=' + Math.round(r.right));
    if (out.length > 4) break;
  }
  return out.join(', ');
}"""
norm = lambda s: re.sub(r'\s+', ' ', s or '').strip()


class Report:
    def __init__(self):
        self.failures, self.passes = [], []

    def check(self, ok, label):
        (self.passes if ok else self.failures).append(label)
        return ok


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def start_php_server(tmp):
    """Serve the repo with PHP; mail() is captured to files and enquiries go to a temp folder."""
    outbox = tmp / 'outbox'
    outbox.mkdir()
    sendmail = tmp / 'sendmail.sh'
    sendmail.write_text(f'#!/bin/sh\ncat > "{outbox}/$(date +%s%N).eml"\n')
    sendmail.chmod(0o755)
    port = free_port()
    env = dict(os.environ, FIXIFAX_PRIVATE_DIR=str(tmp / 'private'), PHP_CLI_SERVER_WORKERS='6')
    proc = subprocess.Popen(['php', '-d', f'sendmail_path={sendmail}', '-S', f'127.0.0.1:{port}', '-t', str(ROOT)],
                            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            socket.create_connection(('127.0.0.1', port), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    return proc, f'http://127.0.0.1:{port}', outbox, tmp / 'private'


def check_build(r):
    res = subprocess.run([sys.executable, str(ROOT / 'tools' / 'build.py'), '--check'], capture_output=True, text=True)
    r.check(res.returncode == 0, 'built pages match src/ ' + res.stdout.strip())


def check_repo_files(r):
    bad = [str(f.relative_to(ROOT)) for f in ROOT.rglob('*')
           if f.is_file() and '.git' not in f.parts and '__pycache__' not in f.parts and f.suffix not in ('.png', '.jpg', '.ico', '.woff2', '.pyc')
           and OLD_DOMAIN.search(f.read_text(encoding='utf-8', errors='ignore'))]
    r.check(not bad, f'old (misspelled) email domain absent from all files {bad or ""}')


def watch(page):
    errors = []
    page.on('console', lambda m: errors.append(f'console {m.type}: {m.text}') if m.type == 'error' else None)
    page.on('pageerror', lambda e: errors.append(f'pageerror: {e}'))
    page.on('requestfailed', lambda q: errors.append(f'request failed {q.url}'))
    page.on('response', lambda s: errors.append(f'HTTP {s.status} {s.url}') if s.status >= 400 and not s.url.endswith('/404.html') else None)
    return errors


def check_home_content(r, page):
    r.check(page.title() == INVENTORY['title'], f'home title unchanged: {page.title()!r}')
    texts = {sec: (page.evaluate(TEXT_JS, page.query_selector(sel)) if page.query_selector(sel) else '')
             for sec, sel in SECTION_SELECTORS.items()}
    missing = [f"[{i['section']}] {i['text']} (need {i.get('count', 1)}x)" for i in INVENTORY['items']
               if texts.get(i['section'], '').count(norm(i['text'])) < i.get('count', 1)]
    r.check(not missing, f"all {len(INVENTORY['items'])} original text items present in their sections"
            + ('' if not missing else ' — MISSING: ' + ' | '.join(missing)))
    order = [page.evaluate("(s) => { const e = document.querySelector(s); return e ? e.getBoundingClientRect().top + scrollY : -1 }",
                           SECTION_SELECTORS[s]) for s in ['hero', 'how-it-works', 'pricing', 'comparison', 'faq', 'contact', 'footer']]
    r.check(order == sorted(order) and -1 not in order, 'home sections in the original order')
    anchors = page.evaluate(SECTION_OF_LINK_JS)
    for exp in INVENTORY['links']:
        ok = any(a['section'] == exp['section'] and a['text'] == exp['text'] and a['href'] == exp['expected_href'] for a in anchors)
        r.check(ok, f"[{exp['section']}] '{exp['text']}' -> {exp['expected_href']}")
    r.check(not [a for a in anchors if a['href'] == '#'], 'home: no dead "#" links')
    cards = page.evaluate("""() => [...document.querySelectorAll('#pricingCards .card')].map(c => [
        c.querySelector('h3').textContent, c.querySelector('.price').textContent, c.querySelector('.pages').textContent,
        c.classList.contains('popular'), c.querySelectorAll('.popular-tag').length, c.querySelector('.plan-btn').getAttribute('href')])""")
    r.check(cards == [['Starter', '$150/mo', '1 block (10,000 pages)', False, 0, '/contact/?plan=starter'],
                      ['Professional', '$750/mo', '5 blocks (50,000 pages)', True, 1, '/contact/?plan=professional'],
                      ['Business', '$3,000/mo', '20 blocks (200,000 pages)', False, 0, '/contact/?plan=business'],
                      ['Enterprise', 'Custom', 'Custom blocks', False, 0, '/contact/?plan=enterprise']],
            f'pricing cards: original plans and prices, one Most Popular badge, buttons open the form {cards}')


def check_faq(r, page):
    qs = page.query_selector_all('.faq-q')
    ok = len(qs) == 6
    for i, q in enumerate(qs):
        q.scroll_into_view_if_needed(); q.click(); page.wait_for_timeout(420)
        states = page.evaluate("() => [...document.querySelectorAll('.faq-q')].map(b => b.getAttribute('aria-expanded'))")
        h = page.evaluate("(i) => document.querySelectorAll('.faq-a')[i].getBoundingClientRect().height", i)
        ok &= states == ['true' if j == i else 'false' for j in range(6)] and h > 20
    r.check(ok, 'FAQ: 6 questions; each opens its answer and closes the others')
    qs[5].click(); page.wait_for_timeout(420)
    r.check(page.evaluate("() => document.querySelectorAll('.faq-q')[5].getAttribute('aria-expanded')") == 'false', 'FAQ: clicking an open question closes it')
    qs[0].focus(); page.keyboard.press('Enter'); page.wait_for_timeout(420); page.keyboard.press('ArrowDown'); page.keyboard.press(' '); page.wait_for_timeout(420)
    r.check(page.evaluate("() => document.querySelectorAll('.faq-q')[1].getAttribute('aria-expanded')") == 'true', 'FAQ: keyboard (Enter, ArrowDown, Space)')


def check_calculator(r, page):
    r.check(not page.is_visible('#calc-current-field') and not page.is_visible('#calc-custom'),
            'calculator: optional fields hidden until needed')
    page.fill('#calc-pages', '50000'); page.fill('#calc-numbers', '10'); page.fill('#calc-carrier', '0')
    page.select_option('#calc-compare', 'efax'); page.wait_for_timeout(100)
    got = page.evaluate("() => ['calc-blocks','calc-fixifax','calc-total','calc-compare-out','calc-verdict'].map(i => document.getElementById(i).textContent)")
    r.check(got[:4] == ['5 blocks', '$750', '$750', '$4,989.90'] and 'saving: $4,239.90' in got[4],
            f'calculator: 50,000 pages / 10 numbers vs eFax = $750 vs $4,989.90 {got}')
    page.fill('#calc-pages', '1000'); page.fill('#calc-numbers', '1'); page.select_option('#calc-compare', 'faxplus'); page.wait_for_timeout(100)
    v = page.inner_text('#calc-verdict')
    r.check('costs $63.01 more' in v, f'calculator: low volume honestly shows FixiFax costs more ({v})')
    page.fill('#calc-pages', '600000'); page.select_option('#calc-compare', 'current'); page.fill('#calc-current', '2000'); page.fill('#calc-carrier', '100'); page.wait_for_timeout(100)
    got = page.evaluate("() => [document.getElementById('calc-blocks').textContent, document.getElementById('calc-total').textContent, !document.getElementById('calc-custom').hidden, !document.getElementById('calc-current-field').hidden]")
    r.check(got == ['60 blocks', '$9,100', True, True], f'calculator: 600,000 pages, carrier and current bill inputs {got}')


def check_mobile_nav(r, page):
    t = page.query_selector('.nav-toggle')
    t.click(); page.wait_for_timeout(300)
    opened = page.is_visible('#mobile-menu') and t.get_attribute('aria-expanded') == 'true'
    page.click('#mobile-menu a[href$="#pricing"]'); page.wait_for_timeout(1200)
    closed = not page.is_visible('#mobile-menu')
    top = page.evaluate("() => document.getElementById('pricing').getBoundingClientRect().top")
    t.click(); page.wait_for_timeout(200); page.keyboard.press('Escape'); page.wait_for_timeout(200)
    r.check(opened and closed and -5 < top < 120 and not page.is_visible('#mobile-menu'),
            f'mobile menu: opens, closes after a link, scrolls to section, Escape closes (top={top:.0f})')


def check_contact_form(r, page, base, outbox, private):
    page.goto(base + '/contact/?plan=professional', wait_until='networkidle')
    r.check(page.input_value('#cf-plan') == 'professional' and page.input_value('#cf-topic') == 'plan',
            'contact: plan and topic pre-filled from the Select Plan button')
    r.check(not page.is_visible('#form-success') and not page.is_visible('#form-status') and page.is_visible('#contact-form'),
            'contact: success and error messages hidden until the form is sent')
    page.click('#cf-submit'); page.wait_for_timeout(200)
    invalid = page.evaluate("() => [...document.querySelectorAll('[aria-invalid=true]')].map(e => e.name)")
    r.check(set(invalid) == {'name', 'email', 'company', 'message'} and page.is_visible('#form-status'),
            f'contact: empty form shows field errors {invalid}')
    page.fill('#cf-name', 'Test Person'); page.fill('#cf-email', 'test.person@example.com'); page.fill('#cf-company', 'Example Clinic')
    page.fill('#cf-pages', '42000'); page.fill('#cf-message', 'Automated test of the FixiFax contact form.')
    page.wait_for_timeout(2100)  # the form ignores submissions made within 2 s of loading (bot trap)
    page.click('#cf-submit')
    page.wait_for_selector('#form-success:not([hidden])', timeout=8000)
    ref = page.inner_text('#success-ref')
    r.check(bool(re.fullmatch(r'FX-\d{6}-[0-9A-F]{6}', ref)), f'contact: success message with reference {ref}')
    csv = (private / 'enquiries.csv').read_text(encoding='utf-8-sig') if (private / 'enquiries.csv').exists() else ''
    r.check(ref in csv and 'Example Clinic' in csv and 'sent via php-mail' in csv, 'contact: enquiry saved privately with email status')
    mails = [p.read_text(errors='ignore') for p in outbox.glob('*.eml')]
    r.check(any('To: sales@ixitek.com' in m and 'Reply-To: Test Person <test.person@example.com>' in m for m in mails),
            'contact: email addressed to sales@ixitek.com with Reply-To = customer')
    health = page.request.get(base + '/api/health.php').json()
    r.check((health.get('last_enquiry_email') or {}).get('result') == 'sent', f"health check reports the last email as sent {health.get('last_enquiry_email')}")


def check_spreadsheet(r, page, base):
    page.goto(base + '/integrations/spreadsheet-import/', wait_until='networkidle')
    r.check(not page.is_visible('#sheet-results'), 'spreadsheet checker: results hidden until a file is checked')
    page.click('#sheet-sample'); page.wait_for_timeout(200)
    s = page.inner_text('#sheet-summary')
    r.check('4 rows checked: 2 OK, 1 to check, 1 to fix' in s and page.is_disabled('#sheet-download'),
            f'spreadsheet checker: example flags warnings and errors ({s})')
    page.fill('#sheet-text', 'fax_number,webhook_url\n+1 555 010 2020,https://a.example.com/fax\n+15550102021,https://a.example.com/fax2')
    page.click('#sheet-check'); page.wait_for_timeout(200)
    with page.expect_download() as dl:
        page.click('#sheet-download')
    content = pathlib.Path(dl.value.path()).read_bytes().decode()
    r.check(content == 'fax_number,webhook_url\r\n+15550102020,https://a.example.com/fax\r\n+15550102021,https://a.example.com/fax2\r\n',
            'spreadsheet checker: downloads a cleaned CSV')
    resp = page.request.get(base + '/integrations/spreadsheet-import/fixifax-number-map-template.csv')
    r.check(resp.status == 200 and resp.text().startswith('fax_number,webhook_url'), 'spreadsheet: CSV template downloads')


def check_status_and_tabs(r, page, base):
    page.goto(base + '/status/', wait_until='networkidle'); page.wait_for_timeout(300)
    items = page.eval_on_selector_all('#status-list .status-item', 'els => els.length')
    r.check(page.inner_text('#status-headline') == 'All systems operational' and items == 6,
            f'status page: banner and {items} components (incl. live website check)')
    page.goto(base + '/integrations/webhook-api/', wait_until='networkidle')
    page.click('#tab-php')
    r.check(page.is_visible('#panel-php') and not page.is_visible('#panel-node'), 'webhook guide: language tabs switch')


def crawl_links(r, ctx, base):
    page = ctx.new_page()
    seen, bad = set(), []
    for path in PAGES:
        page.goto(base + path, wait_until='domcontentloaded')
        for href in page.eval_on_selector_all('a[href]', 'els => els.map(a => a.getAttribute("href"))'):
            if href.startswith('mailto:'):
                if href != 'mailto:sales@ixitek.com':
                    bad.append(f'{path}: {href}')
                continue
            target = urllib.parse.urljoin(base + path, href)
            if not target.startswith(base):
                continue
            url, _, frag = target.partition('#')
            if (url, frag) in seen:
                continue
            seen.add((url, frag))
            resp = page.request.get(url)
            if resp.status != 200:
                bad.append(f'{path}: {href} -> HTTP {resp.status}')
            elif frag and not re.search(r'id="' + re.escape(frag) + '"', resp.text()):
                bad.append(f'{path}: {href} -> no #{frag}')
    page.close()
    r.check(not bad, f'all {len(seen)} internal links on {len(PAGES)} pages resolve (pages and #anchors) {bad or ""}')


def main():
    remote = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else None
    r = Report()
    proc = tmp = None
    if not remote:
        check_build(r)
        check_repo_files(r)
        tmp = pathlib.Path(tempfile.mkdtemp(prefix='fixifax-test-'))
        proc, base, outbox, private = start_php_server(tmp)
    else:
        base = remote
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for w in WIDTHS:
                mobile = w < 768
                ctx = browser.new_context(viewport={'width': w, 'height': 900 if not mobile else 800},
                                          is_mobile=mobile, has_touch=mobile, accept_downloads=True)
                page = ctx.new_page()
                errors = watch(page)
                pages_to_load = PAGES
                overflow = []
                for path in pages_to_load:
                    page.goto(base + path, wait_until='networkidle')
                    wide = page.evaluate(OVERFLOW_JS)
                    if wide:
                        overflow.append(f'{path}: {wide}')
                    if w == 1440:
                        h1 = page.eval_on_selector_all('h1', 'e => e.length')
                        has = page.evaluate("() => !!document.querySelector('.site-header') && !!document.querySelector('footer') && document.title.length > 5")
                        tags = page.eval_on_selector_all('.brand-tag', 'els => els.map(e => e.textContent)')
                        if w == 1440:
                            logo = page.evaluate("() => { const a = document.querySelector('.header-actions .ixitek-logo'); const i = a && a.querySelector('img'); return a && i && i.complete && i.naturalWidth > 0 && a.getAttribute('href') === 'https://ixitek.com' && a.previousElementSibling.textContent.trim() === 'Contact Sales'; }")
                            r.check(logo, f'{path}: Ixitek logo after Contact Sales, links to ixitek.com')
                        r.check(h1 == 1 and has and tags == ['An Ixitek.com Offer'] * 2,
                                f'{path}: one h1, header, footer, title, "An Ixitek.com Offer" beside both logos')
                r.check(not overflow, f'{w}px: no horizontal overflow on {len(pages_to_load)} page(s) {overflow or ""}')
                if w == 1440:
                    page.goto(base + '/', wait_until='networkidle')
                    check_home_content(r, page)
                    check_faq(r, page)
                    check_calculator(r, page)
                    fonts = page.evaluate("() => [document.fonts.check('600 16px Inter'), document.fonts.check('800 32px \"Plus Jakarta Sans\"')]")
                    r.check(all(fonts), 'self-hosted fonts load')
                    check_spreadsheet(r, page, base)
                    check_status_and_tabs(r, page, base)
                    if not remote:
                        check_contact_form(r, page, base, outbox, private)
                        setup = page.request.get(base + '/api/setup-email.php')
                        r.check(setup.status == 200 and 'Check and connect' in setup.text() and 'noindex' in (setup.headers.get('x-robots-tag') or ''),
                                'email setup page loads (not indexed by search engines)')
                    crawl_links(r, ctx, base)
                if w == 390:
                    page.goto(base + '/', wait_until='networkidle')
                    check_mobile_nav(r, page)
                    page.goto(base + '/contact/', wait_until='networkidle')
                    r.check(page.is_visible('.nav-toggle') and page.is_visible('#cf-name'), 'mobile: contact page usable')
                r.check(not errors, f'{w}px: no console errors / failed requests {errors or ""}')
                ctx.close()
            browser.close()
    finally:
        if proc:
            proc.terminate()
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)

    for line in r.passes:
        print('PASS ', line)
    for line in r.failures:
        print('FAIL ', line)
    print(f'\n{len(r.passes)} passed, {len(r.failures)} failed')
    sys.exit(1 if r.failures else 0)


if __name__ == '__main__':
    main()
