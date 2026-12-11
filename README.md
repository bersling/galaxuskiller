# galaxuskiller

**Stop overpaying in Switzerland.** Give galaxuskiller a product link, a model, or just a need
("a babyphone with video, under 150 francs"), plus the accessories you want. A coding agent
researches Swiss shops, Ricardo and tutti, refurbished, Amazon.de and (if you want) Germany.
You get an HTML report with the cheapest way to get everything to your door in CHF,
including import VAT, clearance fees and kits, against the Galaxus price.

> Born out of a frustrating return at Galaxus. Not affiliated with Digitec Galaxus AG. Galaxus
> is the benchmark to beat in every report, and sometimes it wins.

Three ways to use it:

| | What | Needs |
|---|---|---|
| **The app** | Local web GUI: type what you want, pick an agent, watch it work, read the report | Python 3.9+ and one agent CLI (Claude Code, Codex, agy, opencode) |
| **The skill** | Ask your coding agent directly; it follows [`SKILL.md`](skills/galaxuskiller/SKILL.md) | Any agent that can read files and run Python |
| **The calculator** | `gk.py` on its own: landed cost, offer ranking, report rendering | Python 3.9+ |

Nothing to install: the standard library is enough.

## The app

```bash
git clone https://github.com/bersling/galaxuskiller.git
cd galaxuskiller
python3 app/server.py          # starts on http://127.0.0.1:8742 and opens your browser
```

Fill in what you want to buy and the accessories, choose where to look (new, used and
auctions, Germany) and an agent, and press **Find the best price**. The app starts the agent
headless in its own folder under `runs/`, shows its progress live, and displays the report
when it's done. Every search stays in the sidebar. `python3 app/server.py stop` stops the
server.

| Agent | How the app runs it | Browser |
|---|---|---|
| Claude Code | `claude -p` in auto permission mode (risky actions are blocked by its classifier) | Your own Chrome via Claude in Chrome: the Ricardo add-on |
| Codex | `codex exec`, sandboxed to the run folder, network on | none, so many shops block it |
| Gemini (agy) | `agy -p` with every tool call auto-approved (the app warns) | none |
| opencode | `opencode run --auto`, every permission auto-approved (the app warns) | none |

The agents live in [`app/agents.json`](app/agents.json): add your own or change the flags.
The server listens on 127.0.0.1 only and rejects requests from other sites.

**The best results come from an agent with a real browser.** Toppreise, Digitec, Brack,
Ricardo, tutti, idealo and Geizhals all block plain HTTP clients with a bot check. In a
real browser they just work.

## What the agent does

```mermaid
flowchart LR
    A[Request<br/>product, link or need<br/>+ accessories] --> B[Items<br/>what's in the box,<br/>compatibility, kits]
    B --> C[Price hunt]
    C --> D[A: new in CH<br/>Toppreise, Galaxus,<br/>Brack, Amazon.de]
    C --> E[B: used and auctions<br/>Ricardo, tutti, anibis,<br/>eBay, refurb]
    C --> F[C: Germany, optional<br/>idealo, Geizhals,<br/>border pickup]
    D & E & F --> G[Verify finalists<br/>variant, shipping,<br/>returns, seller]
    G --> H[research.json] --> I[gk.py report<br/>HTML]
```

- **Items, not just a product.** "GBH 18V-22 with battery, bits and dust extraction" becomes
  a list of items. The agent checks what's in the box (solo or kit), and compatibility (battery
  platform, SDS-plus). If you ask, it suggests up to 3 extras you'll actually need.
- **Kits count.** An offer can cover several items. The report picks the cheapest
  combination of verified offers, so a kit beats batteries bought separately when it should.
- **Landed price.** Import VAT, the CHF 5 small-amount rule, Swiss Post or courier clearance
  fees, German VAT refunds, the CHF 150 traveller allowance, exchange rates, card fees. All
  computed by `gk.py`, never estimated by the model.
- **Honest data.** Every price comes from a page the agent opened, with the date. Unverified
  offers and running auctions get a badge and are never picked for the basket.
- **Hands off your accounts.** The agent never buys, bids, logs in or messages sellers.

## Example: a hammer drill with accessories (real run, 11 Dec 2026)

Input in the app: a Galaxus link to the Bosch Professional GBH 18V-22, plus "battery (and
charger if needed), SDS-plus bits, dust extraction, suggest what else". Claude Code with
Claude in Chrome, 15 minutes, 32 offers from Galaxus, Toppreise, Foletti, getgoods, tutti and
anibis.

<img src="docs/report-bosch.jpg" alt="galaxuskiller report for the Bosch GBH 18V-22" width="460">

What the agent found out on its own:

- The Galaxus link is the **bare tool**, so it added a battery and the GAL 18V-40 charger
  as items, and noted that only blue Bosch Professional 18V packs fit.
- The **cheapest split order is CHF 280.65**, CHF 19 under Galaxus (CHF 299.65). It still
  recommends Galaxus: one order, delivery tomorrow and 30-day returns, while the cheaper
  tool and battery ship from an EU warehouse with **no right of return**.
- **Kits don't pay off** here (the 2-battery kit costs as much as the parts), but the Galaxus
  starter set gives you a second battery for CHF 16.
- It **flagged identical "Gratis Versand" ads** on tutti and anibis in five cities as a scam
  pattern, and suggested a wall scanner, an SDS-plus keyless chuck and ear defenders as extras.

Full report: [`report.html`](skills/galaxuskiller/examples/bosch-gbh-18v-22/report.html)
(download it and open it in a browser) and its
[`research.json`](skills/galaxuskiller/examples/bosch-gbh-18v-22/research.json).

## The skill in your own agent

**Claude Code (plugin)**

```
/plugin marketplace add bersling/galaxuskiller
/plugin install galaxuskiller@galaxuskiller
```

**Any other agent** (Codex, Gemini/agy, opencode, Cursor, ...): clone the repo and tell it to
follow [`AGENTS.md`](AGENTS.md), or copy `skills/galaxuskiller` wherever your agent loads
skills from ([Agent Skills](https://agentskills.io) format). Then just ask:

- *Find me the cheapest Philips Avent SCD891/26, new or used.*
- *https://www.galaxus.ch/de/s4/product/... plus a battery, SDS bits and dust extraction. What else do I need?*
- *I need a babyphone with video, budget CHF 150, new only.*
- *Is this amazon.de offer at EUR 189 really cheaper than Galaxus at CHF 215?*

Defaults: delivery to Switzerland only, new and used both on. Say "Germany on" to include
German shops and pickup across the border, and "new only" to skip Ricardo and friends.

## Add-on: your own logged-in Chrome (Claude only)

With Claude Code and the [Claude in Chrome](https://claude.com/chrome) extension, the agent
works in your real Chrome with your sessions. In the app, tick **Use my Chrome**. Log in to
ricardo.ch there and, in an interactive session, the skill can also:

- read Ricardo item pages reliably: it paces itself and checks delivery, payment method, seller rating and the actual model
- add the finalists to your Ricardo **favourites**, so Ricardo reminds you before auctions end
- **save the search** as an email alert when nothing good is listed today
- draft a **question to the seller** (model number, defects, shipping instead of pickup)
- tell you a sensible **maximum bid**, which you place yourself

Each account action needs your yes in chat, one at a time, so app runs (which are headless)
only read and suggest. For those, stay logged out of Ricardo: reading needs no login, and in
our test, agent browsing on a logged-in session triggered Ricardo's "unusual activity" SMS check. Details are in
[`logged-in-browser.md`](skills/galaxuskiller/references/logged-in-browser.md). You log in
yourself: the agent never types passwords.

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
| `gk.py report research.json --out report.html` | The HTML report: cheapest basket (kits included), every offer ranked, saving against Galaxus |
| `gk.py compare offers.json [--out table.md]` | Quick markdown table for one list of offers |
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

- Prices come from pages the agent actually opened. Toppreise and Google Shopping can lag the
  shop by hours: the skill tells the agent to confirm the finalists on the shop page.
- Ricardo shows a bot check if many pages are opened in quick succession. The agent paces
  itself and never solves or bypasses captchas.
- Without a browser, agents fall back to web search snippets. The report marks those offers
  unverified.
- Courier clearance fees for UPS, FedEx, DPD and GLS are estimates until someone adds the real tariffs.
- Not legal or tax advice. If the numbers matter, check them with the carrier or the BAZG.

## Contributing

PRs welcome, especially:

- new sources or fixed URL templates in `sources.json` (set `verified` to the date you tested it in a browser)
- updated fees in `fees.json` with a source link
- presets for more agent CLIs in `app/agents.json`
- French and Italian shops for Romandie and Ticino

Run `./preflight.sh` (tests, including an end-to-end app run with a fake agent) before opening a PR.

## License

MIT
