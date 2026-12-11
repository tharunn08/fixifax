# FixiFax — content inventory

Built from the original FixiFax HTML supplied on 11 Dec 2026 (the source of truth for wording, figures and links).
The same list is stored as `tests/content-inventory.json`; `tests/check_site.py` fails if any item is missing from the home page, appears fewer times than in the original, or sits in a different section.

Page title (unchanged): **FixiFax — White-Label Internet Fax, Bring Your Own VoIP Carrier**

**181 text items** · **27 links/buttons** · **9 decorative glyphs**

## Approved wording fixes (11 Dec 2026)

| Before | After |
|---|---|
| 10,000 pages fax pages/mo (1 block) | 10,000 fax pages/mo (1 block) |
| 50,000 pages fax pages/mo (5 blocks) | 50,000 fax pages/mo (5 blocks) |
| 200,000 pages fax pages/mo (20 blocks) | 200,000 fax pages/mo (20 blocks) |
| Custom/mo | Custom |
| Custom volume fax pages/mo (custom block) | Custom fax page volume (custom blocks) |
| Published retail pricing (as researched). All competitors below bundle phone numbers and telemetry into the price — we do not. | Published retail pricing (as researched). All competitors below bundle phone numbers and telephony into the price — we do not. |

## Header / navigation — 8 items

- FX
- FixiFax
- How It Works
- Pricing
- Providers
- FAQ
- Get Started
- Contact Sales

## Hero — 13 items

- White Label
- Bring Your Own Carrier
- No Telephony Fees
- Inbound → PDF Webhook
- Outbound via Your Carrier
- Internet Fax, Your Brand. You Keep the Carrier.
- A white-label fax infrastructure for businesses that already have a VoIP carrier. You own the fax numbers and the carrier account — we receive faxes as PDFs and POST them to your HTTPS endpoint, and send outbound faxes through your carrier.
- View Pricing
- How It Works
- Inbound fax received: +1 (555) 010-2020
- Converted to PDF → POST to https://api.yourapp.com/fax/inbound
- Delivery confirmed: 200 OK
- Outbound fax queued via your carrier trunk

## How It Works (#how-it-works) — 15 items

- How it works
- Four steps to live faxing
- You bring the carrier and the numbers. We handle the fax protocol, PDF conversion, and webhook delivery.
- 1
- Set up your carrier account
- You hold an account with your VoIP carrier and purchase your own fax telephone numbers (DIDs). Telephony costs are billed by your carrier — not by us.
- 2
- Route calls to our fax servers
- Configure your carrier account to forward all incoming calls to our fax server endpoints. We answer using T.38/IP fax and demodulate the signal.
- 3
- Upload your number → URL map
- Upload a spreadsheet listing each fax telephone number and the HTTPS URL where we POST the received fax as a PDF file. One row per number.
- 4
- Send and receive faxes
- Inbound faxes arrive as PDFs via HTTPS POST to your endpoint. Outbound faxes are placed through your carrier account and billed by them.

## Pricing (#pricing) — 58 items

- What we do NOT charge for: fax telephone numbers, toll-free numbers, number porting, long-distance, or carrier minutes. Those remain between you and your VoIP carrier.
- What we DO charge for: the fax service — receiving faxes as PDFs, webhook delivery, outbound fax placement, API access, and concurrent channels beyond your plan.
- Billing: $150 per 10,000-page block per month, billed in whole blocks. No per-page overage — you buy the blocks you need.
- Simple, usage-based pricing
- Pay for the fax service, not the phone line
- We charge only for the fax service (pages + features). Your telephony and phone numbers stay with your carrier — we never mark them up.
- Starter
- Low-volume teams
- $150/mo
- 1 block (10,000 pages)
- 10,000 fax pages/mo (1 block)
- No per-page overage — buy whole blocks ×4
- Webhook PDF delivery ×4
- API access ×4
- Bring your own carrier ×4
- HIPAA / BAA (Enterprise) ×3
- Select Plan ×3
- Most Popular
- Professional
- Growing businesses
- $750/mo
- 5 blocks (50,000 pages)
- 50,000 fax pages/mo (5 blocks)
- Business
- High-volume ops
- $3,000/mo
- 20 blocks (200,000 pages)
- 200,000 fax pages/mo (20 blocks)
- Enterprise
- Custom blocks & SLA
- Custom
- Custom blocks
- Custom fax page volume (custom blocks)
- HIPAA / BAA
- Contact Sales
- Block-based pricing
- FixiFax sells fax capacity in blocks of 10,000 pages per month. Each block is $150/mo. You purchase whole blocks only — there is no per-page overage charge. Unused pages within a block do not roll over; simply buy the number of blocks that matches your expected volume.
- Pages per month
- Blocks
- Price per month
- 10,000 pages
- 1 block
- 50,000 pages
- 5 blocks
- 100,000 pages
- 10 blocks
- $1,500/mo
- 200,000 pages
- 20 blocks
- 500,000 pages
- 50 blocks
- $7,500/mo
- Custom volume
- Contact sales
- White-label advantage
- Competitors bundle phone numbers and telephony into a single monthly fee. Because you bring your own carrier, you avoid those markups entirely. Your fax numbers are yours — port them in or out at any time, and you only ever pay us for fax pages and features.
- HIPAA Compliance & BAA
- FixiFax supports HIPAA-compliant faxing. All received faxes are delivered over HTTPS with TLS 1.2+ encryption, stored at rest with AES-256 encryption, and access is logged with full audit trails. A signed Business Associate Agreement (BAA) is available on the Enterprise plan, so healthcare providers, insurers, and their business associates can handle protected health information (PHI) with confidence.

## Provider comparison (#comparison) — 49 items

- Market comparison
- How we compare to top internet fax providers
- Published retail pricing (as researched). All competitors below bundle phone numbers and telephony into the price — we do not.
- Provider
- Entry Plan
- Pages Included
- Overage Model
- Phone Number
- Telephony Cost
- Best For
- eFax
- $18.99/mo (Personal)
- 200/mo ×2
- $0.10 ×3
- Included ×5
- Bundled ×5
- Individuals / small biz
- Fax.Plus
- $6.99/mo (Basic)
- Low-volume users
- MyFax
- $12/mo (Home Office)
- 100 send + 100 recv
- Home office
- MetroFax
- Low-cost monthly (no activation)
- Plan-dependent ×3
- Small business
- RingCentral Fax
- ~$15–30/mo (bundled in phone plan)
- ~$0.07–0.10
- Unified communications
- FixiFax (us)
- $150 per 10k-page block/mo
- Block-based
- None (whole blocks)
- You bring it
- Your carrier
- White-label / BYO carrier
- Your numbers
- You purchase and own fax DIDs from your carrier. We never hold your numbers hostage.
- No telephony markup
- Carrier minutes, long-distance, and number fees stay between you and your carrier.
- Webhook-first
- Every received fax POSTs as a PDF to your HTTPS endpoint — easy to integrate into your app.
- Outbound via your trunk
- We place outbound faxes using your carrier account; they bill the usage, we bill the service.
- Why the math favors BYO carrier
- Bundled providers charge you for the phone number and the fax pages in one fee, and mark up overages. With our model, telephony is a separate line item between you and your carrier, so your fax bill scales only with pages and features — not with how many numbers you hold.

## FAQ (#faq) — 14 items

- Frequently asked questions
- Questions & answers
- Who pays for the telephone numbers and carrier minutes?
- You do — directly to your VoIP carrier. You buy the fax numbers (DIDs) from your carrier and pay their telephony rates. We only invoice you for the fax service (pages, webhook delivery, outbound placement, and features).
- How do inbound faxes reach my application?
- You upload a spreadsheet mapping each fax number to an HTTPS URL. When a fax arrives, our servers receive it via T.38, convert it to PDF, and POST it to the URL you listed for that number.
- Can I send outbound faxes?
- Yes. We place outbound faxes through your carrier account using your trunk. Your carrier bills the usage; we bill a per-page service fee for the outbound fax.
- Is this white label?
- Yes. The service runs under your brand. Your customers see your numbers and your webhook endpoints — not ours.
- Do you offer a free trial?
- We offer a 14-day trial with up to 300 pages so you can validate the webhook flow and outbound routing with your carrier.
- What formats do you support?
- Inbound is always delivered as PDF. Outbound accepts PDF and common document formats; we rasterize and transmit via your carrier's fax-capable trunk.

## Call to action (#contact) — 4 items

- Ready to launch white-label faxing?
- Bring your carrier, keep your numbers, and pay only for the fax service. No telephony markups, no bundled numbers you don't need.
- Contact Sales
- View Pricing

## Footer — 20 items

- FX
- FixiFax
- White-label internet fax infrastructure. You bring the VoIP carrier; we handle the fax service.
- Product
- How It Works
- Pricing
- Providers
- Savings Calculator
- Company
- FAQ
- Terms of Service
- Privacy Policy
- Contact Sales
- Integrations
- Webhook API
- CRM Connectors
- Spreadsheet Import
- Status Page
- © 2026 FixiFax. All rights reserved.
- Pricing shown is illustrative and subject to change. Competitor pricing researched from public websites and may not reflect current offers or regional variations.

## Links and buttons

| Section | Label | Original target | Now |
|---|---|---|---|
| header | How It Works | `#how-it-works` | `#how-it-works` |
| header | Pricing | `#pricing` | `#pricing` |
| header | Providers | `#comparison` | `#comparison` |
| header | FAQ | `#faq` | `#faq` |
| header | Get Started | `#contact` | `/contact/?topic=trial` |
| header | Contact Sales | `#contact` | `/contact/` |
| hero | View Pricing | `#pricing` | `#pricing` |
| hero | How It Works | `#how-it-works` | `#how-it-works` |
| pricing | Select Plan | `JavaScript onclick → mailto (old address)` | `/contact/?plan=starter` |
| pricing | Select Plan | `JavaScript onclick → mailto (old address)` | `/contact/?plan=professional` |
| pricing | Select Plan | `JavaScript onclick → mailto (old address)` | `/contact/?plan=business` |
| pricing | Contact Sales | `JavaScript onclick → mailto (old address)` | `/contact/?plan=enterprise` |
| pricing | Contact Sales | `mailto:(old address)` | `/contact/?topic=custom-volume` |
| contact | Contact Sales | `mailto:(old address)` | `/contact/` |
| contact | View Pricing | `#pricing` | `#pricing` |
| footer | How It Works | `#how-it-works` | `#how-it-works` |
| footer | Pricing | `#pricing` | `#pricing` |
| footer | Providers | `#comparison` | `#comparison` |
| footer | Savings Calculator | `#pricing` | `#savings-calculator` |
| footer | FAQ | `#faq` | `#faq` |
| footer | Terms of Service | `#` | `/terms/` |
| footer | Privacy Policy | `#` | `/privacy/` |
| footer | Contact Sales | `#` | `/contact/` |
| footer | Webhook API | `#` | `/integrations/webhook-api/` |
| footer | CRM Connectors | `#` | `/integrations/crm-connectors/` |
| footer | Spreadsheet Import | `#` | `/integrations/spreadsheet-import/` |
| footer | Status Page | `#` | `/status/` |

Every contact action now opens the Contact Sales form (`/contact/`), which delivers to sales@ixitek.com; the address is also shown on that page and in the footer.

## Decorative glyphs (presentation only)

- Hero chip bullets `●` → small CSS status dots (wording unchanged).
- Benefit card emoji 📞 💸 🔗 📤 → matching line icons.
- FAQ `▼` → chevron icon that rotates when open.
- Pricing ✓ / ✗ marks kept.
