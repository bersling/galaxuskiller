# Buying from abroad: what it really costs in Switzerland

The numbers live in `../data/fees.json` (with sources and the date they were last checked).
`gk.py` applies them. This page explains the rules so you can choose the right `route` and
spot when a "cheaper" foreign offer isn't.

## The rules in one screen

- **Import VAT** is 8.1% (2.6% for books, food, medicines) on goods + shipping, in CHF.
- **Small amounts:** if the import VAT is CHF 5 or less, nothing is collected. That is a
  value up to about CHF 62 at 8.1%. Below that line, imports are cheap: no VAT, no fee.
- **Customs duty:** none on industrial goods since 1 January 2024. Food and agricultural
  products can still carry duty (`--duty`).
- **Clearance fee:** the carrier charges you for doing the customs paperwork. Swiss Post:
  CHF 13 + 3% of the goods value for parcels from the EU (CHF 16 + 3% from elsewhere).
  Couriers (DHL Express, UPS, FedEx, DPD, GLS) charge their own fees, often more. This fee
  is what makes cheap foreign offers expensive.
- **Foreign VAT:** a German price includes 19% VAT. A German shop that ships to Switzerland
  should remove it at checkout (it's an export). Amazon.de does this and charges Swiss VAT
  instead ("import fees deposit"). Some smaller shops don't remove it, and then you pay VAT
  twice. Check the checkout with a Swiss address before you trust any German price.
- **Shops that charge Swiss VAT themselves:** large foreign shops that sell a lot into
  Switzerland are registered for Swiss VAT and collect it at checkout. No fees at the door.
  Use route `prepaid` with the checkout total.

## Picking the route

| Situation | Route |
|---|---|
| Swiss shop, or Swiss private seller | `ch` |
| Foreign shop, checkout shows Swiss VAT / "inkl. Einfuhrabgaben" / DDP | `prepaid` |
| Foreign shop, checkout shows no Swiss VAT, ships with DHL Paket / Deutsche Post / Post | `post` |
| Same, but with DHL Express / UPS / FedEx / DPD / GLS | that carrier |
| Shop only delivers in Germany; you use a German address or parcel station near the border and carry the item home | `border` |

If you only saw the German price (incl. 19%) and the shop removes German VAT for CH delivery, add
`"strip_vat": 19`. If you aren't sure it does, compute both and report the range.

## The border route (Germany option)

Classic Swiss move: have it delivered to a parcel station just across the border
(Konstanz, Weil am Rhein, Lörrach, Waldshut, ...), pick it up, carry it home.

- You pay the German price incl. 19% VAT, then get the German VAT back with an export
  certificate (Ausfuhrschein / Ausfuhrkassenzettel). Minimum EUR 50.01 per receipt; Germany
  announced it would drop this minimum and digitise the certificate during 2026, so check
  the current rule. Online shops don't always issue one: check before you order.
- Swiss VAT is due only if the total value you bring in that day is above **CHF 150 per
  person**. Above that it's due on the full value, not just the excess. Declare it with the
  QuickZoll app before crossing.
- Costs to include: parcel station fee (`station_fee`, often a few euros) and travel
  (`travel_chf`). The trip is only worth it if you combine it, or the saving is large.

## Hidden costs gk.py can't see (mention them in the report)

- **Plugs:** German Schuko (type F) plugs do not fit Swiss sockets. Plan for an adapter or a
  cable swap. Thin Euro plugs (type C) do fit.
- **Variants:** keyboard layout (CH vs DE), regional firmware, app/region locks, a missing
  Swiss-language manual, different bundle contents.
- **Warranty:** a manufacturer warranty can be region-limited. A foreign shop's warranty
  means shipping the item back abroad.
- **Returns:** Swiss law gives no general right to return items bought online. Returns depend
  on the shop's own policy. Many German/EU shops extend their 14-day withdrawal right to
  Swiss customers (check their terms), but return shipping across the border is your cost,
  and getting import VAT back after a return takes paperwork with the carrier. For cheap
  items, assume a return from abroad isn't worth it.
- **Statutory warranty in CH:** 2 years by law, but Swiss shops may limit or replace it in
  their terms (often with "go to the manufacturer"). Read the terms of the finalists.
- **Card fees:** Swiss credit cards often add 1.5-2.5% on foreign-currency payments, plus a
  poor exchange rate. Use `--card-fee` or `card_fee_pct` when it applies.

## Worked examples (rates from 10 Dec 2026, EUR->CHF 0.9324)

EUR 189 + EUR 9.90 shipping, German shop, Swiss Post clearance:

```
$ gk.py landed 189 --currency EUR --shipping 9.90 --route post
  Goods (EUR 189.00 @ 0.9324)              CHF    176.22
  Shipping                                 CHF      9.23
  Swiss import VAT 8.1%                    CHF     15.02
  Swiss Post clearance (13 + 3% of goods)  CHF     18.29
  Total landed                             CHF    218.76
```

So a Swiss shop at CHF 215 beats a German price that looks CHF 30 cheaper.

EUR 260 (German price incl. VAT), parcel station at the border:

```
$ gk.py landed 260 --currency EUR --route border --station-fee 4
  Goods (EUR 260.00 @ 0.9324)                     CHF    242.42
  German VAT refund (19%, export certificate)     CHF    -38.71
  Swiss VAT 8.1% (value above CHF 150 allowance)  CHF     16.50
  Parcel station fee                              CHF      3.73
  Total landed                                    CHF    223.94
```
