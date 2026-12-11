# research.json

The agent writes this file. `gk.py report research.json --out report.html` turns it into the
HTML report: it computes the landed price of every offer, picks the cheapest basket, and
compares it with Galaxus. Keep prices as you saw them. Don't pre-compute landed prices.

```json
{
  "query": "Bosch GBH 18V-22 + battery, SDS bits, dust extraction",
  "searched_at": "2026-12-11 14:30",
  "agent": "claude-code / codex / ... (optional)",
  "settings": { "germany": false, "new": true, "used": true },

  "items": [
    { "id": "tool",    "name": "Bosch GBH 18V-22 (bare tool)", "why": "the drill you asked for" },
    { "id": "battery", "name": "Bosch 18V battery 4.0 Ah",     "why": "the solo version ships without" },
    { "id": "charger", "name": "Bosch 18V charger" },
    { "id": "scanner", "name": "Wall scanner", "optional": true, "why": "find cables and pipes before drilling" }
  ],

  "offers": [
    {
      "item": "tool",
      "title": "Bosch Professional GBH 18V-22 solo",
      "shop": "Galaxus",
      "url": "https://...",
      "price": 199.0, "currency": "CHF", "shipping": 0, "route": "ch",
      "condition": "new",
      "returns": "30 days",
      "notes": "in stock",
      "seen_at": "2026-12-11 14:05"
    },
    {
      "covers": ["tool", "battery", "charger"],
      "title": "GBH 18V-22 kit with 2x 4.0 Ah, charger, L-BOXX",
      "shop": "Brack",
      "url": "https://...",
      "price": 389.0, "currency": "CHF", "route": "ch"
    },
    {
      "item": "battery",
      "title": "GBA 18V 4.0Ah, used",
      "shop": "Ricardo (private)",
      "url": "https://...",
      "price": 35, "currency": "CHF", "shipping": 9, "route": "ch",
      "condition": "used",
      "auction": true, "ends": "2026-12-14 20:00",
      "verified": false,
      "notes": "current bid; model in title only"
    }
  ],

  "verdict": {
    "headline": "Buy the kit at Brack",
    "text": "Two short paragraphs, separated by a blank line.\n\nThe second paragraph.",
    "picks": ["Cheapest overall: ...", "If you already own Bosch 18V batteries: ..."]
  },

  "shortlist": [ { "model": "...", "why": "...", "source": "K-Tipp 12/2026", "url": "https://..." } ],
  "caveats": ["Amazon.de price seen on Toppreise only", "..."],
  "sources_checked": [
    { "source": "Toppreise", "status": "searched", "note": "5 offers" },
    { "source": "Ricardo", "status": "searched", "note": "0 exact matches, 3 maybes" },
    { "source": "idealo.de", "status": "skipped", "note": "Germany off" }
  ]
}
```

## Fields

**items.** What the user needs, one entry per thing to buy. For a single product, one item
(or leave `items` out). `optional: true` puts an item under "extras": it's shown with its
best offer and a second total, but it's not in the main basket.

**offers.** Every offer you verified, plus interesting ones you couldn't verify.
- `item`: the item id this offer is for, or `covers`: a list of item ids for kits and bundles.
- `price`, `currency`, `shipping`, `route`: as in `gk.py landed` (`ch`, `prepaid`, `post`,
  `dhl-express`, `ups`, `fedex`, `dpd`, `gls`, `border`). Optional: `strip_vat`,
  `reduced_vat`, `duty_chf`, `station_fee`, `travel_chf`, `card_fee_pct`, `origin`.
- `verified: false` for offers you couldn't confirm on the shop page, and `auction: true`
  for running auctions. Both are shown with a badge but never picked for the basket.
- Always include the Galaxus or Digitec offer for each item if there is one: it's the
  benchmark. The shop name must contain "Galaxus" or "Digitec".

**verdict.** Your recommendation in plain words. The page shows the numbers. The verdict says
what to do and why (new vs used, returns, kit vs parts, wait for a sale).
