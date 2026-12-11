# FixiFax website

Production source for **https://fixifax.com** — the website for FixiFax, white-label internet fax with bring-your-own VoIP carrier.

- Static pages (HTML, CSS, JavaScript) plus one small PHP endpoint for the contact form. No database, no third-party requests, no cookies.
- Visual design follows the Ixitek brand system (colours, type and components taken from ixitek.com). FixiFax keeps its own name and FX mark.
- Every sales enquiry goes to **sales@ixitek.com**.

## Pages

| URL | What it is |
|---|---|
| `/` | Home: how it works, pricing, savings calculator, provider comparison, FAQ |
| `/contact/` | Contact Sales form (saves and emails each enquiry) |
| `/contact/thank-you/` | Confirmation page for browsers without JavaScript |
| `/privacy/`, `/terms/` | Privacy Policy, Terms of Service |
| `/integrations/` | Overview of the integration pages |
| `/integrations/webhook-api/` | How faxes are delivered to your HTTPS endpoint, with Node.js / PHP / Python receivers |
| `/integrations/crm-connectors/` | Getting faxes into Salesforce, HubSpot, Zoho CRM, Dynamics 365 or any CRM |
| `/integrations/spreadsheet-import/` | Number → URL spreadsheet template and an in-browser checker |
| `/status/` | Service status (edit `status/status.json`) |

## Structure

```
src/layout.html, src/partials/   shared page shell, header and footer
src/pages/*.html                 page content (first line = page settings)
tools/build.py                   builds the HTML pages and sitemap.xml from src/
index.html, contact/, privacy/ … built pages (committed — the server serves them as-is)
api/contact.php                  contact form endpoint
api/health.php                   health check used by the status page
api/lib/                         shared PHP (storage, mailer) — blocked from the web
assets/css/styles.css            all styles; brand colours are CSS variables at the top
assets/js/                       main.js (all pages), contact.js, status.js, spreadsheet.js, docs.js
status/status.json               published service status
tests/check_site.py              automated checks (see below)
.htaccess                        HTTPS + www→apex redirects, security headers, caching, blocked folders
```

## Editing

1. Change files in `src/` (or `assets/`, `status/status.json`).
2. Run `python3 tools/build.py` to rebuild the pages.
3. If you changed CSS or JS, bump `VERSION` in `tools/build.py` and rebuild, so browsers fetch the new files.
4. Run the checks, commit and push.

- **Plans and prices on the cards:** the `plans` object in `assets/js/main.js`. Block table, comparison table, FAQs: `src/pages/index.html`.
- **Calculator figures:** `BLOCK_PRICE`, `BLOCK_PAGES` and `BUNDLED` in `assets/js/main.js`.
- **Status page:** edit `status/status.json` (statuses: `operational`, `degraded`, `partial_outage`, `major_outage`, `maintenance`; add incidents newest first) and update `updated`.
- If you change original wording on the home page on purpose, update `tests/content-inventory.json` too.

## Contact form

`POST /api/contact.php` validates the form, blocks spam (hidden field, 2-second timer, 5 enquiries per 15 minutes per IP) and then:

1. **Emails the enquiry to sales@ixitek.com**, with Reply-To set to the customer, so you can answer straight from your inbox.
2. **Saves it** to `enquiries.csv` in a private folder **outside the web root**: on Hostinger `/home/u935782097/domains/fixifax.com/fixifax-private/enquiries.csv` (open it from hPanel → File Manager). Each row records whether the email was sent, so no enquiry is lost even if email fails.

**Connecting email (one time):** open **https://fixifax.com/api/setup-email.php**, enter the sales@ixitek.com mailbox password and press *Check and connect*. The page logs in to smtp.hostinger.com, sends a confirmation email, and only then saves the settings privately; afterwards it locks itself. (PHP `mail()` is refused on this hosting account, so email does not go out until this is done — enquiries are still saved.)

By default the email is sent with PHP `mail()` (Hostinger limit: 100 a day; the form stops emailing at 90 and keeps saving). For better delivery, use authenticated SMTP: create `fixifax-private/config.php` on the server (never in this repository):

```php
<?php return [
    'smtp' => [
        'host' => 'smtp.hostinger.com',
        'port' => 465,               // or 587 with 'secure' => 'tls'
        'secure' => 'ssl',
        'username' => 'sales@ixitek.com',
        'password' => 'the mailbox password',
    ],
];
```

`GET /api/health.php` shows whether storage and email are ready (`mail_transport` becomes `smtp` once the file is in place).

## Checks

```bash
pip install playwright && python -m playwright install chromium   # PHP 8 is also needed
python3 tests/check_site.py                        # full local check, including a real form submission
python3 tests/check_site.py https://fixifax.com/   # read-only check of the live site
```

They cover: pages built from `src/`, every original text item and link, every page and internal link, overflow at 7 screen widths, console errors, FAQ, mobile menu, pricing cards, calculator maths, contact form (saved + emailed), spreadsheet checker, status page and code tabs. GitHub Actions runs them on every push (`.github/workflows/site-checks.yml`).

## Deployment

Hostinger Business plan (same plan as ixitek.com). The repository's `main` branch is cloned into the `fixifax.com` document root; after pushing, redeploy from hPanel (Websites → fixifax.com → Advanced → Git → Deploy) or ask for automatic deployment to be enabled. `docs/`, `tests/`, `src/`, `tools/`, `api/lib/`, `storage/` and `.github/` are blocked from the web by `.htaccess`. No credentials are stored in this repository.
