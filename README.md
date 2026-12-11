# galaxuskiller

**Stop overpaying in Switzerland.** galaxuskiller is an agent skill that deep-researches the
cheapest way to get a product delivered in Switzerland: Swiss shops, Ricardo and tutti
auctions, refurbished, Amazon.de, and (if you want) Germany. Then it ranks every offer by what
you actually pay once the item is at your door, in CHF.

Give your agent an exact product ("Philips Avent SCD891/26") or just a need ("a babyphone
with video, under 150 francs"). It shortlists models, hunts prices, checks the finalists, and
writes you a ranked report with the saving against Galaxus.

> Born out of a frustrating return at Galaxus. Not affiliated with Digitec Galaxus AG. Galaxus
> is the benchmark to beat in every report, and sometimes it wins.

## Why a skill and not a scraper

Every useful Swiss price source (Toppreise, Digitec/Galaxus, Brack, Ricardo, tutti, idealo,
Geizhals) blocks plain HTTP clients with a bot check. A scraper breaks within a week. An
agent with a real browser just reads the page like you would. So galaxuskiller gives the
agent three things:

1. **A research playbook** ([`SKILL.md`](skills/galaxuskiller/SKILL.md)): intake, shortlisting
   for category searches, three price-hunting tracks, verifying the finalists, a scam checklist,
   and the report format.
2. **A source catalog** ([`sources.json`](skills/galaxuskiller/data/sources.json)): search URL
   templates tested in a real browser, with tips for each site.
3. **A landed-cost calculator** ([`gk.py`](skills/galaxuskiller/scripts/gk.py), Python standard
   library only): Swiss import VAT, the CHF 5 small-amount rule, Swiss Post and courier
   clearance fees, German VAT refunds, the CHF 150 traveller allowance, live ECB exchange
   rates and card fees. Agents are bad at this math, so they don't do it.

```mermaid
flowchart LR
    A[Request<br/>exact product or category] --> B{Category?}
    B -- yes --> C[Shortlist 3-5 models<br/>K-Tipp, Warentest, RTINGS]
    B -- no --> D
    C --> D[Price hunt]
    D --> E[A: new in CH<br/>Toppreise, Galaxus, Brack, Amazon.de]
    D --> F[B: used and auctions<br/>Ricardo, tutti, anibis, eBay, refurb]
    D --> G[C: Germany, optional<br/>idealo, Geizhals, border pickup]
    E & F & G --> H[Verify finalists<br/>variant, shipping, returns, seller]
    H --> I[gk.py compare<br/>landed CHF, vs Galaxus]
    I --> J[Report]
```

## Example (real run, 11 Dec 2026)

"Find the cheapest Philips Avent SCD891/26." Output of `gk.py compare` on the offers found:

| # | Landed CHF | Offer | Shop | Condition | Route | vs Galaxus | Notes |
|---|---|---|---|---|---|---|---|
| 1 | **85.00** | Philips Avent Video-Babyphone | Ricardo (private) | used | ch | -38.00 | Sofort-kaufen price. UNVERIFIED: the item page showed a captcha, so model and shipping are not confirmed |
| 2 | **97.75** | Philips Avent SCD891/26 | cheapest on idealo.de | new | border | -25.25 | EUR 119.99 minus German VAT, under the CHF 150 allowance. German shipping and the trip to the border not included |
| 3 | **101.49** | Philips Avent SCD891/26 | Amazon.de (via Toppreise) | new | prepaid | -21.51 | Swiss VAT paid at checkout, nothing due at the door |
| 4 | **123.00** | Philips Avent SCD891/26 | Galaxus | new | ch | benchmark | |
| 5 | **171.10** | Philips Avent SCD891/26 | Foletti Computer | new | ch | +48.10 | |

Verdict: unless you're at the border anyway, Amazon.de at CHF 101.49 delivered is the best
verified new offer, 17% under Galaxus. The Ricardo listing is worth a look in your own
browser. The offers file is in [`examples/`](skills/galaxuskiller/examples/offers.babyphone.json).

## Install

### Claude Code (plugin)

```
/plugin marketplace add bersling/galaxuskiller
/plugin install galaxuskiller@galaxuskiller
```

### Claude Code (plain skill)

```bash
git clone https://github.com/bersling/galaxuskiller.git
cp -r galaxuskiller/skills/galaxuskiller ~/.claude/skills/
```

### Other agents

The skill follows the [Agent Skills](https://agentskills.io) format: a `SKILL.md` with
`references/`, `scripts/` and `data/` next to it. Agents that load skills can use the folder
as is. With any other agent, tell it to read `skills/galaxuskiller/SKILL.md` and follow it.

**Give the agent a browser.** It works best with a real browser tool (Claude in Chrome, a
Playwright MCP server, or the desktop app's built-in browser). Without one, it falls back
to web search snippets and says so in the report.

## Use it

Just ask:

- *Find me the cheapest Philips Avent SCD891/26, new or used.*
- *I need a babyphone with video, budget CHF 150, new only.*
- *Look for a used Sony WH-1000XM5 near Zürich. Germany is fine too, I'm in Konstanz next week.*
- *Is this amazon.de offer at EUR 189 really cheaper than Galaxus at CHF 215?*

Defaults: delivery to Switzerland only, new and used both on. Say "Germany on" to include
German shops and pickup at a parcel station across the border, and "new only" to skip
Ricardo and friends.

The agent never buys, bids, logs in or messages sellers on its own. It finds the deal and
you decide.

## The calculator on its own

`gk.py` works without an agent. Python 3.9+, no dependencies.

```console
$ python3 skills/galaxuskiller/scripts/gk.py landed 189 --currency EUR --shipping 9.90 --route post
Landed cost in Switzerland (route: post)
  FX EUR->CHF 0.9324 (ECB reference rate 2026-12-10)
  Goods (EUR 189.00 @ 0.9324)              CHF    176.22
  Shipping                                 CHF      9.23
  Swiss import VAT 8.1%                    CHF     15.02
  Swiss Post clearance (13 + 3% of goods)  CHF     18.29
  ------------------------------------------------------
  Total landed                             CHF    218.76
```

That "EUR 189" offer costs CHF 218.76 at your door. A Swiss shop at CHF 215 wins.

| Command | What it does |
|---|---|
| `gk.py urls "<query>" [--de] [--no-used] [--no-new] [--reviews] [--tips]` | Search URLs for every source |
| `gk.py landed PRICE --currency EUR --route post` | Landed cost of one offer, with a line-by-line breakdown |
| `gk.py compare offers.json [--out table.md]` | Rank many offers (JSON or CSV) by landed CHF, with the delta to Galaxus |
| `gk.py fx EUR` | Today's ECB rate to CHF |
| `gk.py sources` | The source catalog, with the date each template was last tested |

Routes: `ch` (Swiss seller), `prepaid` (foreign shop that charges Swiss VAT at checkout, e.g.
Amazon.de), `post` / `dhl-express` / `ups` / `fedex` / `dpd` / `gls` (import VAT and
clearance fee at the door), `border` (German address, you carry it home). Options include
`--card-fee` for Swiss credit cards that charge 1.5-2.5% on foreign currency, `--strip-vat 19`,
`--reduced-vat`, `--station-fee` and `--travel`. Run `gk.py landed --help` for all of them.

## Swiss import cheat sheet

| Rule | Value | Source |
|---|---|---|
| Import VAT | 8.1% (2.6% books, food, medicines) on goods + shipping | [BAZG](https://www.bazg.admin.ch/de/interneteinkauf-postsendungen-einfuhr) |
| Small-amount rule | VAT of CHF 5 or less is not collected (about CHF 62 of goods at 8.1%) | [BAZG](https://www.bazg.admin.ch/de/interneteinkauf-postsendungen-einfuhr) |
| Customs duty | None on industrial goods since 1 Jan 2024 (food/agri still can) | BAZG |
| Swiss Post clearance | CHF 13 + 3% of goods value (EU), CHF 16 + 3% (elsewhere) | [Post](https://www.post.ch/de/empfangen/importverzollung) |
| DHL Express clearance | CHF 19 without a DHL import account | [DHL](https://mydhl.express.dhl/ch/de/ship/customs-services.html) |
| UPS / FedEx / DPD / GLS | estimates, often CHF 20-40: check the carrier | |
| Traveller allowance | CHF 150 per person per day, VAT on the full value above it (since 1 Jan 2025) | [BAZG](https://www.bazg.admin.ch/de/wertfreigrenze-mehrwertsteuer-einreise-150-franken) |
| German VAT refund | 19% back with an export certificate, min. EUR 50.01 per receipt (being dropped in 2026) | zoll.de |

Last checked 11 Dec 2026. Fees change: the values live in
[`fees.json`](skills/galaxuskiller/data/fees.json), each with its source. The details, plus the
costs no calculator sees (Schuko plugs, region-locked warranties, return shipping across the
border), are in [`swiss-import.md`](skills/galaxuskiller/references/swiss-import.md).

## Limits

- Prices come from pages the agent actually opened, with the date. Toppreise and Google
  Shopping data can lag the shop by hours: the skill tells the agent to confirm the
  finalists on the shop page.
- Some pages (like Ricardo item pages) sometimes show a captcha. The agent doesn't solve or
  bypass captchas. It skips the page, or asks you to open it.
- Courier clearance fees for UPS, FedEx, DPD and GLS are estimates until someone adds the
  real tariffs.
- Not legal or tax advice. If the numbers matter, check them with the carrier or the BAZG.

## Contributing

PRs welcome, especially:

- new sources or fixed URL templates in `sources.json` (set `verified` to the date you tested it in a browser)
- updated fees in `fees.json` with a source link
- French and Italian shops for Romandie and Ticino

Run the tests with `python3 -m unittest discover -s tests`.

## License

MIT
