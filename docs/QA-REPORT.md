# FixiFax redesign — QA report

Date: 11 Dec 2026 · Source of truth: original FixiFax HTML supplied by the FixiFax team.

## 1. Brand colours (verified, not chosen)

Read from the live ixitek.com stylesheet (`/assets/index-BXwk6aHk.css`) and confirmed identical to `tharunn08/ixitek` → `ixitek-frontend/src/index.css`. They are the CSS variables at the top of `assets/css/styles.css`.

| Role | Token | Value |
|---|---|---|
| Primary (buttons, links, active nav) | brand-600 | `#1d54c9` |
| Primary hover | brand-700 | `#1941a0` |
| Secondary blue | brand-500 | `#2f6fe4` |
| Light blues | brand-300 / brand-400 | `#93c5fd` / `#5b9bf5` |
| Tints | brand-50 / 100 / 200 | `#eff6ff` / `#dbeafe` / `#bfdbfe` |
| Dark band gradient (hero, CTA) | brand-900 → `#0f2454` → brand-950 | `#0f2554` → `#0a1938` |
| Headline gradient text | brand-300 → brand-500 | |
| Headings / body / muted | ink-900 / ink-800 / ink-500 | `#161b26` / `#262d3d` / `#64708a` |
| Borders | ink-100 / ink-200 | `#eceef2` / `#d8dce4` |
| Section backgrounds | white / ink-50 | `#ffffff` / `#f6f7f9` |
| Footer | ink-950, border ink-800 | `#0b0e15` / `#262d3d` |
| Accents | accent-cyan / accent-teal | `#0891b2` / `#0d9488` |
| Status (tags, HIPAA box) | emerald / amber scales used on ixitek.com | oklch values in `styles.css` |

Also carried over from Ixitek: Plus Jakarta Sans headings, Inter body text, pill buttons with the navy-tinted hover shadow, eyebrow pills, card shadows, the hero's drifting glows, grid, flow lines and film grain.

## 2. Content preservation

- All **181 text items**, **27 links/buttons** and the page title from the original are present, in the same sections and the same order (`docs/CONTENT-INVENTORY.md`).
- Repeated values (e.g. `$0.10` ×3, `Included` ×5, `Plan-dependent` ×3, plan features ×4) appear at least as often as in the original.
- Pricing figures, page allowances, plan names, block table, competitor table, HIPAA/BAA text, FAQ answers, CTA and footer text are unchanged.
- The `plans` object (names, blocks, pages, prices) is unchanged; three wording bugs in the generated card text were fixed in round 2 (section 5).
- Checked automatically by `tests/check_site.py` (a mutation test — changing one FAQ word, one table cell, one plan price and one email — made it fail as expected).

### Presentation-only changes
- Chip bullets `●` → CSS dots; benefit emoji → line icons; FAQ `▼` → chevron icon. ✓/✗ marks kept.
- Benefit headings changed from `h4` to `h3` (heading order); wording unchanged.
- All contact actions open the Contact Sales form (section 3); **Get Started** opens it with the 14-day trial pre-selected.

## 3. Contact Sales — now a working form

**Root cause of "Contact Sales not working":** the buttons opened `mailto:sales@ixitek.com`, which (a) does nothing on computers without a mail app set up and (b) pointed at a mailbox that did not exist — the ixitek.com mail plan only had rguru@ and sanjay@. The sales@ixitek.com mailbox was created by the owner on 11 Dec 2026.

Now every Contact Sales, Select Plan and Get Started button opens **/contact/**, a form that posts to `api/contact.php`, which:
- validates every field (in the browser and again on the server) and shows clear errors;
- blocks spam: hidden honeypot field, 2-second timer, 5 enquiries per 15 minutes per IP, same-site check;
- **emails the enquiry to sales@ixitek.com** with Reply-To set to the customer (PHP `mail()` by default; authenticated SMTP when `fixifax-private/config.php` exists — see README);
- **saves every enquiry** to `fixifax-private/enquiries.csv` outside the web root, with the email result, so nothing is lost if email fails;
- returns a reference number (e.g. `FX-261211-A1B2C3`) shown to the visitor.

The plan clicked is pre-selected on the form (`/contact/?plan=professional`), "Get Started" pre-selects the 14-day trial. The page also shows sales@ixitek.com with a **Copy** button, for people who prefer their own mail app.

## 4. Pages built (footer links that were `#`)

| Page | What it does |
|---|---|
| `/privacy/` | Privacy Policy based on how the site and service actually work (no cookies or analytics; enquiries stored and emailed; fax data handled per the HIPAA/BAA text) |
| `/terms/` | Terms of Service using the published pricing, trial, BYO-carrier and BAA terms |
| `/integrations/webhook-api/` | Delivery flow, endpoint requirements, security checklist; receivers in Node.js, PHP and Python — **each run and tested** (raw PDF and multipart → 200, wrong token → 404, non-PDF → 400) |
| `/integrations/crm-connectors/` | How to file faxes in Salesforce, HubSpot, Zoho CRM, Dynamics 365 via the webhook; no claim of pre-built native connectors |
| `/integrations/spreadsheet-import/` | CSV template download and an in-browser checker (number format, https-only URLs, duplicates) that downloads a cleaned file |
| `/status/` | Status page driven by `status/status.json`, plus a live check of the website/contact system |
| `/integrations/` | Overview of the four pages above |
| `/#savings-calculator` | Savings calculator using $150 per 10,000-page block and the comparison-table prices; honestly shows when FixiFax costs more at low volume |

## 5. Bugs fixed in this round

1. Contact actions relied on `mailto:` and an address with no mailbox → working form + created mailbox.
2. Six footer links went nowhere → real pages.
3. "Savings Calculator" link went to Pricing → working calculator.
4. Plan cards read "10,000 pages fax pages/mo" → "10,000 fax pages/mo (1 block)".
5. Enterprise card showed "Custom/mo" → "Custom".
6. Comparison subtitle said "telemetry" → "telephony".
7. (Found in testing) elements with a `display` style ignored the `hidden` attribute — the form's thank-you panel would have shown before sending → global fix + tests.
8. (Found in testing) wide code samples pushed the Webhook guide wider than phone screens → layout fixed; the overflow test now checks every element on every page at 7 widths.

## 5a. Header tagline

"An Ixitek.com Offer" is shown next to the FixiFax logo in the header and footer of every page (tested on all 11 pages).

## 6. Still needs your decision

- **Legal review:** Privacy Policy and Terms name Ixitek Solutions LLP (Bangalore) and Ixitek Solutions LLC (Sacramento) as operator and set Indian law / Bengaluru courts. Please have them reviewed before relying on them.
- **FAQ vs pricing:** the FAQ says outbound faxes carry "a per-page service fee", while pricing says there is no per-page charge. Kept as written.
- **Status page:** components show "Operational" from `status/status.json`. Keep that file accurate (or connect real monitoring); only the website row is checked automatically.
- **Email delivery — action needed:** on the live server Hostinger refuses PHP `mail()` from this site (`mail() returned false` in the error log for the test enquiry FX-261211-5ED270 and for FX-261211-789A93). Both enquiries were saved to `fixifax-private/enquiries.csv`, so nothing is lost, but no email goes out until SMTP is set up. A diagnostic on the live server showed Hostinger's `hsendmail` refuses every PHP `mail()` call from this hosting account, whatever the sender (the account hosts 20+ sites and Hostinger caps PHP mail per account). Fix: open https://fixifax.com/api/setup-email.php once and enter the sales@ixitek.com password — it verifies the login with smtp.hostinger.com, sends a confirmation email and saves the settings privately (tested end to end against a TLS mail server). `/api/health.php` then shows `"mail_transport": "smtp"` and the result of the latest email.
- **Competitor prices** in the comparison table and calculator are from the original page and may be out of date.

## 6a. Test results (local build, 11 Dec 2026)

`python3 tests/check_site.py` — **82 checks, all passing**, covering: build up to date; 181 original text items and 27 links; 11 pages × 7 screen widths with no overflow, console errors or failed requests; all 71 internal links and #anchors; FAQ; mobile menu; pricing cards; calculator maths; contact form end to end (field errors, success + reference, saved to CSV, email to sales@ixitek.com with Reply-To); spreadsheet checker and download; status page; code tabs.

Accessibility (axe-core 4.14, WCAG 2.2 AA + best practice): **0 violations on all 11 pages, desktop and mobile.**

## 7. Deployment

| Item | Status |
|---|---|
| Before | fixifax.com was a parked domain (Hostinger parking page). No hosting site, so nothing to back up. |
| Hosting | Hostinger Business plan 54477466 (same plan as ixitek.com), account u935782097, document root `domains/fixifax.com/public_html` |
| Deploy method | Hostinger Git deployment: clone of `https://github.com/tharunn08/fixifax.git`, branch `main`, into the document root |
| DNS | Set by Hostinger when the site was added: `@` ALIAS and `www` CNAME → Hostinger CDN, `ftp` A record added. MX, SPF and DMARC records unchanged. Nameservers unchanged. |
| SSL | Active — Hostinger lifetime SSL, HTTPS redirect on |
| CDN | On |

### Live verification (https://fixifax.com, 11 Dec 2026)

| Check | Result |
|---|---|
| `http://fixifax.com` → `https://fixifax.com` | Redirects |
| `https://www.fixifax.com` → `https://fixifax.com` | Redirects |
| Live `index.html`, `styles.css`, `main.js`, `boot.js` identical to the tested build (SHA-256) | Match |
| Fonts, favicons, social image, robots, sitemap, manifest, 404 page | All 200 |
| Unknown URL | Branded 404 page |
| `README.md`, `docs/`, `tests/`, `.github/`, `.gitignore` | 404 (blocked) · `.git/` 403 |
| Security headers (CSP, HSTS, nosniff, frame, referrer) | Present |
| Title, 4 pricing cards with original prices, 9 mailto links all `sales@ixitek.com`, old address absent, all anchors resolve | Pass |
| Fonts load; no failed resources on page load | Pass |
| Phone size (375 px): FAQ opens/closes, mobile menu works | Pass |

### Updating the live site
Pushes to `main` are not deployed automatically yet. To redeploy, pull the repository again from hPanel (Websites → fixifax.com → Advanced → Git → Deploy). For automatic deploys on every push, give the Hostinger GitHub app access to `tharunn08/fixifax` (GitHub → Settings → Applications → Hostinger → Configure → Repository access).
