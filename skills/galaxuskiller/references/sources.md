# Sources and how to work them

`gk.py urls "<query>" --tips` prints every search URL with a one-line tip. The catalog is
`../data/sources.json`. Add sources there, not here.

## Access

Toppreise, Digitec/Galaxus, Brack, Ricardo, tutti, idealo and Geizhals all answer plain
HTTP clients with a 403 or a bot check ("Kurze Prüfung", "Ricardo Captcha"). They work
in a normal browser. So:

1. **Browser tool available** (a browser extension, a Playwright MCP server, a built-in browser): open the
   search URL, read the page text, open product pages for the finalists. Use small, targeted
   page reads (page text, or a short script returning title + prices) rather than screenshots.
2. **No browser:** use web search with `site:toppreise.ch <model>`, `site:ricardo.ch <model>`
   and so on. Snippet prices are often stale: label them "from search snippet, unverified".
3. **Never** solve, bypass or farm out captchas. If a site challenges you, skip it or ask
   the user to open it themselves.

## Per-site tactics

**Toppreise.ch.** Search, open the product (not the category) page, switch on "inkl.
Versand". The top of the list is the cheapest delivered Swiss price. The price history chart
tells you whether today's price is good or whether to wait (Black Friday, Singles Day).

**Galaxus / Digitec.** Always record the price: it's the benchmark. The product page may
also list second-hand or "returned" offers that are cheaper. The ratings and the Q&A are
useful for category shortlists.

**Brack, Interdiscount, MediaMarkt.** Check the basket: shipping thresholds, promo codes
(search "<shop> Gutschein" on deal communities), store pickup.

**Amazon.de.** Enter a Swiss delivery address. The checkout shows the import fees deposit:
use that total with route `prepaid`. "Not deliverable to CH" is common for big items and
batteries.

**Ricardo.** First read the line at the top of the results: "0 Ergebnisse mit Standardsuche"
means there is no exact match, and everything below is a looser search Ricardo ran on its own.
Two kinds of listings: auctions (the current bid is NOT the price; sort by "Bald
endend") and "Sofort kaufen" (fixed price, often professional sellers with new items and
warranty). Read the seller's ratings, the shipping options and costs, and whether pickup
is mandatory ("Abholung durch Käufer in <PLZ>"). More in `logged-in-browser.md`. Look for the same item in ended or fixed-price listings to estimate where an
auction will end.

**tutti / anibis.** Classifieds, no ratings, no buyer protection. Prices are negotiable:
note "VB"/"Verhandlungsbasis". Filter by region if pickup is needed.

**eBay.ch / eBay.de.** Check the item location. From abroad, add import VAT and clearance
(eBay sometimes collects Swiss VAT at checkout: then it's `prepaid`).

**idealo / Geizhals.** Great for the floor price in Germany. Most listed shops don't ship to
CH, so open the cheapest 3-5 and check their delivery countries. If none ship, it's the
`border` route or nothing.

**Deal communities** (mydealz, preispirat, deinedeals). The best price people actually got
in the last months, live coupon codes, cashback.

## Scam checklist for used and classified offers

Flag an offer (and don't rank it first) if any of these apply:

- price far below every comparable listing
- seller insists on prepayment by bank transfer to someone they've never met, or wants to move to WhatsApp/email
- "I'm abroad, I'll ship it" for a high-value item
- stock photos only, no photo of the actual item and serial number
- brand-new account, no ratings, many high-value listings at once
- payment links sent by chat (fake TWINT/Post/Ricardo pages are common in CH)

Safest for expensive used items: pickup, test it, pay on the spot. Second best: the
platform's own payment with buyer protection.
