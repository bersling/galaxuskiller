---
name: galaxuskiller
description: Deep-research the cheapest way to get a product delivered in Switzerland (optionally via Germany). Covers Swiss shops, price comparison sites, Ricardo/tutti/anibis auctions and classifieds, refurbished, and German shops, then ranks every offer by true landed cost in CHF (import VAT, carrier clearance fees, FX, shipping). Use when someone wants the best price for an exact product ("find the cheapest Philips Avent SCD891") or for a kind of product ("I need a babyphone"), or asks whether an offer abroad is really cheaper than Galaxus/Digitec.
---

# galaxuskiller

Find the lowest **landed** price in Switzerland: the total the buyer actually pays until the
item is in their hands, not the sticker price. Galaxus/Digitec is the benchmark to beat.

You do the research. The helper script does the arithmetic. Never do import-VAT or
clearance-fee math in your head.

```bash
GK="python3 <this skill's directory>/scripts/gk.py"   # stdlib only, Python 3.9+
$GK urls "<query>" [--de] [--no-used] [--no-new] [--reviews] [--tips]
$GK landed 189 --currency EUR --shipping 9.90 --route post
$GK compare offers.json --out <slug>-table.md
```

Read `references/swiss-import.md` before you rank anything bought abroad, and
`references/sources.md` for per-site tactics.

## 1. Intake

Work out the request. Don't interrogate the user: state your assumptions and go.

| Setting | Default | Notes |
|---|---|---|
| Mode | exact product if a model is named, otherwise category | |
| Delivery | Switzerland only | **Germany is off by default.** Turn it on when the user says so: it allows offers shipped to a German address or parcel station near the border (route `border`). |
| New | on | Swiss shops, comparison sites, Amazon.de |
| Used / auctions | on | Ricardo, tutti, anibis, eBay, refurbished. Turn off if the user wants new only (gifts, hygiene items, warranty-critical). |
| Pickup | unknown | For classifieds, ask for or assume a region (e.g. "Zürich, 30 km"). |
| Payment | card without FX fee | If they pay foreign currency by a Swiss credit card, pass `--card-fee 1.75`. |
| Logged-in browser | on if available | If you drive the user's own browser (Claude in Chrome), use the add-on below. |

Ask a question only when the answer changes the search, such as the budget and must-have
features in category mode. One short round of questions at most.

## 2. Category mode: shortlist first

For "a babyphone", "a robot vacuum" and the like, don't hunt prices for 200 products.

1. Name the 3-5 criteria that matter for this category and pick defaults if the user gave none
   (babyphone: audio vs video, range, battery, DECT/FHSS vs Wi-Fi/app, no subscription).
2. Find tested models: `$GK urls "<category>" --reviews`, plus Toppreise/Galaxus ratings
   and Reddit. Prefer independent tests (K-Tipp/Saldo, Stiftung Warentest, RTINGS) over
   affiliate "best of" lists.
3. Shortlist 3-5 concrete models with exact model numbers and EAN/GTIN where you can find
   them. Note the variants: regional suffixes (`/26`, `/10`), EU vs UK plugs, colour codes.
4. Show the shortlist in one line per model with why it made the cut, then price-hunt each.

## 3. Price hunt

Run `$GK urls "<exact model>" --tips` (`--de` if Germany is on) to get every search URL.

**Access:** these sites block plain HTTP clients (curl, WebFetch, most fetch tools get a 403
or a bot challenge). Use a real browser tool if you have one (Claude in Chrome, a Playwright
MCP, the built-in browser). Otherwise use web search with `site:` queries and say in the
report that prices come from search snippets. If a site shows a captcha, do not try to solve
or bypass it. Skip the site, or ask the user to solve it in their own browser.

Cover these in order. If you can run subagents, run the three tracks in parallel and give
each one the offer schema below.

- **Track A: new in CH.** Toppreise product page (price incl. shipping, top 3 shops,
  price history), then Galaxus/Digitec (always record it: it's the benchmark), Brack,
  Interdiscount, MediaMarkt, plus any specialist shop Toppreise lists. Then Amazon.de
  with Swiss delivery (route `prepaid`).
- **Track B: used and auctions in CH.** Ricardo (sort by ending soon; "Sofort kaufen";
  also new items from shops), tutti, anibis, eBay.ch, refurbished (Revendo, Galaxus
  second-hand). Record the condition, pickup vs shipping, seller rating, and the auction end time.
  On Ricardo, "0 Ergebnisse mit Standardsuche" means no exact match: everything below it is
  a looser search, so confirm the model on each item page.
- **Track C: Germany (only when on).** idealo / Geizhals for the best DE price, then check
  that shop's delivery to CH. If it ships to CH: route `post` (or the courier) with the
  CH-checkout price. If it doesn't: route `border`. Add eBay.de / Kleinanzeigen when used
  items are on.

Stop a track when more searching won't change the answer: the same model, the same price
band, and the last 3 sources found nothing cheaper.

## 4. Verify the finalists

For the 5 cheapest candidates, open the actual offer page and confirm:

- exact model and variant (plug type, region, language, bundle contents)
- price **including shipping to CH**, stock, delivery time
- for foreign shops: does the checkout show Swiss VAT already (route `prepaid`) or not, and which carrier
- return policy and warranty: who handles it, how long, who pays return shipping. Galaxus
  refusing a return is why this tool exists, so this is a ranking factor, not a footnote.
- used items: seller rating and history, photos of the actual item, the scam checklist in `references/sources.md`
- auctions: current bid, number of bids, end time. Estimate a realistic final price from
  comparable ended or "Sofort kaufen" listings, and say that it's an estimate.

Drop offers you could not verify, or mark them `unverified` in the notes.

## 5. Rank

Write every verified offer to `offers.json` (a list) and run
`$GK compare offers.json --out <slug>-table.md`. Offer fields:

```json
{
  "title": "Philips Avent SCD891/26",
  "shop": "Brack",
  "url": "https://...",
  "price": 179.0,
  "currency": "CHF",
  "shipping": 0,
  "route": "ch",
  "condition": "new",
  "auction": false,
  "ends": "",
  "returns": "30 days, free",
  "notes": "in stock, 1-2 days"
}
```

`route`: `ch` (Swiss seller), `prepaid` (Swiss VAT collected at checkout), `post` / `dhl-express` /
`ups` / `fedex` / `dpd` / `gls` (VAT + clearance fee at the door), `border` (German address,
you carry it home). Optional per offer: `strip_vat` (19 if the shop removes German VAT at
the CH checkout and you only saw the German price), `reduced_vat` (books, food, medicines),
`duty_chf`, `station_fee`, `travel_chf`, `card_fee_pct`, `origin` (`eu`/`other`).
`gk.py landed --help` explains each route.

## 6. Report

Save `galaxuskiller-<slug>.md` in the working directory, using `references/report-template.md`.
Then reply with the shortest useful summary: the top pick, its landed price, the saving vs Galaxus,
and the link. Then one line per runner-up with why it might still be the better choice
(new vs used, returns, delivery time).

## Add-on: the user's own logged-in browser

If you drive the user's own browser, with their sessions (for example Claude with the Claude
in Chrome extension), read `references/logged-in-browser.md`. It covers:

- reading Ricardo reliably: pacing to avoid the bot check, the silent wider search, pickup-only listings
- account actions when the user is logged in to Ricardo: favourites, saved-search email alerts,
  questions to sellers, and a recommended maximum bid. Each one only after the user says yes
  to that specific action.

## Ground rules

- **Never buy, bid, message a seller or log in** without an explicit go from the user for that
  specific action. Never enter payment data. Finding the deal is your job; pulling the
  trigger is theirs.
- Every price in the report comes from a page you (or a subagent) actually saw, with the
  date. No prices from memory. Search snippets are marked as such.
- Prices and fees change. `data/fees.json` records when each fee was last checked. If a
  fee looks stale or a carrier is marked `estimate`, say so in the report.
- Prefer a slightly more expensive offer with a real return policy over a cheaper one with
  none, and say why. The user decides.
