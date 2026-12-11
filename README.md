# FixiFax website

Production source for **https://fixifax.com** — the marketing site for FixiFax, white-label internet fax with bring-your-own VoIP carrier.

- Static site: plain HTML, CSS and JavaScript. No build step, no backend, no third-party requests.
- Visual design follows the Ixitek brand system (colours, type and components taken from ixitek.com). FixiFax keeps its own name and FX mark.
- Contact address used by every contact action: **sales@ixitek.com**.

## Structure

```
index.html                 the site (one page)
404.html                   not-found page
.htaccess                  HTTPS + www→apex redirects, security headers, caching (Apache/LiteSpeed)
robots.txt, sitemap.xml, site.webmanifest, favicon.ico
assets/css/styles.css      all styles; brand colours are CSS variables at the top
assets/js/boot.js          sets the `js` class before first paint (for entrance animations)
assets/js/main.js          pricing cards, FAQ accordion, mobile menu, scroll effects
assets/fonts/              Inter + Plus Jakarta Sans (self-hosted, SIL OFL)
assets/img/                FX mark, favicons, social share image
docs/CONTENT-INVENTORY.md  every text item and link from the original page
docs/QA-REPORT.md          redesign notes, test results and open items
tests/content-inventory.json   machine-readable inventory used by the checks
tests/check_site.py        automated checks (content, links, email, FAQ, menu, overflow, errors)
```

## Editing content

- **Plans and prices on the cards** live in the `plans` object at the top of `assets/js/main.js`.
- **Block pricing table, comparison table, FAQs and all other copy** are in `index.html`.
- **Contact email:** search for `sales@ixitek.com` (`index.html`, and `CONTACT_EMAIL` in `main.js`).
- **Colours:** change the tokens in `:root` at the top of `assets/css/styles.css`; components use the semantic aliases (`--color-primary`, etc.).
- After changing CSS or JS, bump the `?v=` number on the `<link>`/`<script>` tags in `index.html` so browsers pick up the new file.

If you intentionally change wording, update `tests/content-inventory.json` too, otherwise the content check will (correctly) fail.

## Run locally

```bash
python3 -m http.server 8000      # then open http://localhost:8000
```

## Checks

```bash
pip install playwright
python -m playwright install chromium
python3 tests/check_site.py                       # checks the local copy
python3 tests/check_site.py https://fixifax.com/  # checks the live site
```

The same checks run on GitHub Actions for every push and pull request (`.github/workflows/site-checks.yml`).

## Deployment

Hosted on Hostinger web hosting. The `main` branch is deployed to the `fixifax.com` document root; files that are not part of the public site (`docs/`, `tests/`, `.github/`, `README.md`) are blocked from the web by `.htaccess`. No credentials or secrets are stored in this repository.
