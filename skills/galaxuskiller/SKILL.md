---
name: galaxuskiller
description: Deep-research the cheapest way to get a product, and its accessories, delivered in Switzerland (optionally via Germany). Covers Swiss shops, price comparison sites, Ricardo/tutti/anibis auctions and classifieds, refurbished, and German shops, then ranks every offer by true landed cost in CHF (import VAT, carrier clearance fees, FX, shipping) and writes a self-contained HTML report. Use when someone wants the best price for an exact product ("find the cheapest Bosch GBH 18V-22 with a battery and bits"), for a kind of product ("I need a babyphone"), or asks whether an offer abroad is really cheaper than Galaxus/Digitec.
---

# galaxuskiller

Find the lowest **landed** price in Switzerland: the total the buyer actually pays until the
item is in their hands, not the sticker price. Galaxus/Digitec is the benchmark to beat.

You do the research. The helper script does the arithmetic and the report. Never do
import-VAT or clearance-fee math in your head.

```bash
GK="python3 <this skill's directory>/scripts/gk.py"   # stdlib only, Python 3.9+
$GK urls "<query>" [--de] [--no-used] [--no-new] [--reviews] [--tips]
$GK landed 189 --currency EUR --shipping 9.90 --route post     # one offer
$GK report research.json --out galaxuskiller-<slug>.html       # the deliverable
```

Read `references/swiss-import.md` before you rank anything bought abroad,
`references/sources.md` for per-site tactics, and `references/research-schema.md` before you
write `research.json`.

## 1. Intake

Work out the request. State your assumptions and go. Ask only when the answer changes the
search (budget and must-haves in category mode), one short round at most. If nobody can
answer (a headless run), assume and list the assumptions as caveats.

| Setting | Default | Notes |
|---|---|---|
| Mode | exact product if a model or product link is given, otherwise category | A shop link (even a Galaxus link) names the exact product: open it to read the model number and variant. |
| Delivery | Switzerland only | **Germany is off by default.** When on, it also allows offers shipped to a German address or parcel station near the border (route `border`). |
| New | on | Swiss shops, comparison sites, Amazon.de |
| Used / auctions | on | Ricardo, tutti, anibis, eBay, refurbished. Off for new-only requests (gifts, hygiene items, warranty-critical). |
| Pickup | unknown | For classifieds, assume a region (e.g. "Zürich, 30 km") unless given. |
| Payment | card without FX fee | If paying foreign currency with a Swiss credit card, use `card_fee_pct` 1.75. |

## 2. Items: product, accessories, kits

Turn the request into a list of **items** (see `research-schema.md`). One product is one item.
With accessories, each one is an item:

- **Check what's in the box first.** Tools often come "solo" (no battery, no charger) or as
  a kit. Electronics may lack a power supply. Add the missing parts as items.
- **Compatibility decides the item, not the category.** Battery platform (e.g. Bosch
  Professional 18V vs the green Bosch DIY 18V), chuck system (SDS-plus vs round shank),
  mounts, connectors. Write the requirement into the item name.
- **Kits and bundles** are offers that cover several items (`covers`). Always look for them:
  a kit with batteries and a charger often costs less than the parts. The report picks the
  cheapest combination on its own.
- **Suggestions:** if the user asks what else they need, add up to 3 items with
  `optional: true` and a one-line `why`. Only add things that make the main purchase safer
  or work better, not upsells.

## 3. Category mode: shortlist first

For "a babyphone" or "a robot vacuum", don't hunt prices for 200 products.

1. Name the 3-5 criteria that matter and choose defaults if none were given.
2. Find tested models: `$GK urls "<category>" --reviews`, plus Toppreise/Galaxus ratings and
   Reddit. Prefer independent tests (K-Tipp/Saldo, Stiftung Warentest, RTINGS) over affiliate lists.
3. Shortlist 3-5 concrete models with exact model numbers (and EAN where you can find it),
   noting variants: regional suffixes, EU vs UK plugs, colours. Put them in `shortlist`.
4. Price-hunt each one.

## 4. Price hunt

Run `$GK urls "<exact model>" --tips` (`--de` if Germany is on) for every search URL.

**Access:** these sites block plain HTTP clients: curl and most fetch tools get a 403 or a bot
check. Use a real browser tool if you have one (a browser extension driving the user's
browser, a Playwright/Puppeteer MCP server, an agent's built-in browser). Without one, use web
search with `site:` queries and mark those prices as "from search snippet" (`verified: false`).
If a site shows a captcha, don't solve or bypass it: skip the site, or ask the user to click
through it if someone is there.

Cover these tracks. If you can run parallel workers or subagents, give each one a track and
the offer fields from `research-schema.md`.

- **A: new in CH.** Toppreise product page (price incl. shipping, top 3 shops, price history),
  then Galaxus/Digitec (always record it: it's the benchmark), Brack, Interdiscount,
  MediaMarkt, specialist shops Toppreise lists, and Amazon.de with Swiss delivery (route `prepaid`).
- **B: used and auctions in CH.** Ricardo (sort by ending soon; "Sofort kaufen"), tutti, anibis,
  eBay.ch, refurbished. Record condition, pickup vs shipping, seller rating, auction end. On
  Ricardo, "0 Ergebnisse mit Standardsuche" means there's no exact match: everything below it
  is a looser search, so confirm the model on each item page.
- **C: Germany (only when on).** idealo / Geizhals for the floor price, then check each shop's
  delivery to CH: route `post` (or the courier) with the CH checkout price if it ships,
  `border` if it doesn't. Add eBay.de / Kleinanzeigen when used is on.

Stop a track when more searching won't change the answer.

## 5. Verify the finalists

For the cheapest 3-5 offers per item, open the actual offer page and confirm:

- exact model and variant (plug, region, language, bundle contents, battery platform)
- price **including shipping to CH**, stock, delivery time
- foreign shops: is Swiss VAT already in the checkout (route `prepaid`) or not, and which carrier
- return policy and warranty: who handles it, how long, who pays return shipping. A refused
  return at Galaxus is why this tool exists, so this is a ranking factor, not a footnote.
- used items: seller rating and history, photos of the actual item, the scam checklist in `references/sources.md`
- auctions: current bid, number of bids, end time, and a realistic final price as an estimate

Offers you couldn't verify stay in the data with `verified: false`. The report shows them but
never picks them.

## 6. Write research.json and render the report

Write `research.json` (items, offers, verdict, caveats, sources_checked, and shortlist in
category mode) as described in `references/research-schema.md`. Then:

```bash
$GK report research.json --out galaxuskiller-<slug>.html
```

The HTML report is the deliverable: one self-contained file with the cheapest basket, the
saving against Galaxus, every offer ranked by landed CHF, and your verdict. Read the numbers
it prints back before writing your final answer, so your summary matches the report.

Then reply with the shortest useful summary: the top pick or basket, its landed total, the
saving against Galaxus, and the report path. Add one line per runner-up that might still be
the better choice (new vs used, returns, delivery time).

`$GK compare offers.json` prints a quick markdown table for a single list of offers, when
you need one in chat.

## Add-on: the user's own logged-in browser

If you drive the user's own browser with their sessions (for example Claude with the Claude
in Chrome extension), read `references/logged-in-browser.md`. It covers reading Ricardo
reliably (pacing, the silent wider search, pickup-only listings) and account actions when the
user is logged in to Ricardo: favourites, saved-search alerts, questions to sellers, and a
recommended maximum bid. Each one only after the user says yes to that specific action.

## Ground rules

- **Never buy, bid, message a seller or log in** without an explicit go from the user for that
  specific action. Never enter payment data or passwords.
- Every price comes from a page you (or a worker) actually saw, with the date. No prices from
  memory. Search snippets are marked `verified: false`.
- Prices and fees change. `data/fees.json` records when each fee was last checked. If a fee
  looks stale or a carrier is marked `estimate`, add a caveat.
- Prefer a slightly more expensive offer with a real return policy over a cheaper one with none,
  and say why in the verdict. The user decides.
