#!/usr/bin/env python3
"""galaxuskiller helper CLI: search URLs, live FX, Swiss landed cost, offer ranking.

Python 3.9+, standard library only. Examples:

  gk.py urls "philips avent scd891" --de
  gk.py fx EUR
  gk.py landed 189 --currency EUR --shipping 9.90 --route post
  gk.py compare offers.json --out report-table.md
  gk.py report research.json --out report.html
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import urllib.parse
import urllib.request

VERSION = "0.2.0"
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.normpath(os.path.join(HERE, "..", "data"))

BENCHMARK_RE = re.compile(r"galaxus|digitec", re.I)
CARRIER_ROUTES = ("post", "dhl-express", "ups", "fedex", "dpd", "gls")
ROUTES = ("ch", "prepaid", "border") + CARRIER_ROUTES

ROUTE_HELP = """routes:
  ch           Swiss shop or Swiss seller. Price + shipping, nothing else.
  prepaid      Foreign shop that charges Swiss VAT at checkout (Amazon.de 'import fees
               deposit', shops registered for Swiss VAT, 'DDP'). Give the checkout total.
  post         Foreign shop, parcel cleared by Swiss Post (also DHL Paket / Deutsche Post).
               Adds 8.1% import VAT + Post clearance fee, unless VAT <= CHF 5.
  dhl-express | ups | fedex | dpd | gls
               Same, with that courier's clearance fee (some are estimates, see fees.json).
  border       German delivery address / parcel station near the border, you carry it
               home. German VAT refunded with an export certificate; Swiss VAT only if
               the value is above the CHF 150 traveller allowance.
"""


def load_json(name: str) -> dict:
    with open(os.path.join(DATA_DIR, name), encoding="utf-8") as f:
        return json.load(f)


FEES = load_json("fees.json")


# --------------------------------------------------------------------------- FX

_fx_cache: dict = {}


def fx_rate(currency: str, overrides: dict | None = None) -> tuple:
    """Return (rate to CHF, source description)."""
    cur = (currency or "CHF").upper()
    if cur == "CHF":
        return 1.0, "CHF"
    if overrides and cur in overrides:
        return overrides[cur], "given with --fx"
    if cur in _fx_cache:
        return _fx_cache[cur]
    url = f"https://api.frankfurter.dev/v1/latest?base={cur}&symbols=CHF"
    req = urllib.request.Request(url, headers={"User-Agent": "galaxuskiller-cli"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.load(r)
        result = (float(data["rates"]["CHF"]), f"ECB reference rate {data['date']}")
    except Exception as e:  # noqa: BLE001 - any network/parse failure is fatal here
        sys.exit(f"Could not fetch the {cur}->CHF rate ({e}). Pass it yourself, e.g. --fx {cur}=0.93")
    _fx_cache[cur] = result
    return result


def parse_fx_overrides(values: list | None) -> dict:
    """--fx 0.93 (applies to every non-CHF currency) or --fx EUR=0.93 --fx USD=0.80."""
    out: dict = {}
    for v in values or []:
        if "=" in v:
            cur, rate = v.split("=", 1)
            out[cur.strip().upper()] = float(rate)
        else:
            out["*"] = float(v)
    return out


def resolve_fx(currency: str, overrides: dict) -> tuple:
    cur = (currency or "CHF").upper()
    if cur != "CHF" and cur not in overrides and "*" in overrides:
        return overrides["*"], "given with --fx"
    return fx_rate(cur, overrides)


# --------------------------------------------------------------- landed cost


def landed_cost(
    price: float,
    currency: str = "CHF",
    shipping: float = 0.0,
    route: str = "ch",
    fx: float = 1.0,
    card_fee_pct: float = 0.0,
    reduced_vat: bool = False,
    strip_vat_pct: float = 0.0,
    origin: str = "eu",
    duty_chf: float = 0.0,
    refund_de_vat: bool = True,
    refund_fee_pct: float = 0.0,
    station_fee: float = 0.0,
    travel_chf: float = 0.0,
    fees: dict = FEES,
) -> dict:
    """Total cost in CHF to have the item in Switzerland. Returns lines, total, notes."""
    if route not in ROUTES:
        raise ValueError(f"unknown route {route!r}; choose one of {', '.join(ROUTES)}")
    cur = (currency or "CHF").upper()
    lines: list = []
    notes: list = []

    def add(label: str, chf: float) -> None:
        lines.append({"label": label, "chf": round(chf, 2)})

    vat_pct = fees["ch_vat"]["reduced_pct" if reduced_vat else "standard_pct"]

    goods = float(price)
    if strip_vat_pct and route != "border":
        goods = goods / (1 + strip_vat_pct / 100)
        notes.append(
            f"Assumed the shop removes {strip_vat_pct:g}% foreign VAT for delivery to CH. "
            "Confirm the real checkout price."
        )
    goods_chf = goods * fx
    ship_chf = float(shipping) * fx
    fx_label = f" ({cur} {goods:,.2f} @ {fx:.4f})" if cur != "CHF" else ""
    add("Goods" + fx_label, goods_chf)
    if ship_chf:
        add("Shipping", ship_chf)

    if cur != "CHF" and card_fee_pct:
        add(f"Card foreign-currency fee {card_fee_pct:g}%", (goods_chf + ship_chf) * card_fee_pct / 100)

    if duty_chf:
        add("Customs duty", duty_chf)

    if route == "ch":
        if cur != "CHF":
            notes.append("Route 'ch' with a foreign currency: is this really a Swiss seller?")
    elif route == "prepaid":
        notes.append("Swiss VAT paid at checkout, nothing due at the door.")
    elif route in CARRIER_ROUTES:
        vat = (goods_chf + ship_chf + duty_chf) * vat_pct / 100
        if vat <= fees["ch_vat"]["small_amount_chf"]:
            notes.append(f"Import VAT would be CHF {vat:.2f} (<= CHF 5): not collected, no clearance fee.")
        else:
            add(f"Swiss import VAT {vat_pct:g}%", vat)
            c = fees["carriers"][route]
            if "flat_chf" in c:
                fee = c["flat_chf"]
                label = c["label"]
            else:
                base = c["base_eu_chf"] if origin == "eu" else c["base_other_chf"]
                fee = base + goods_chf * c["pct_of_goods"] / 100
                label = f"{c['label'].split(' (')[0]} ({base:g} + {c['pct_of_goods']:g}% of goods)"
            add(label, fee)
            if c.get("estimate"):
                notes.append(f"{route} clearance fee is an estimate: {c.get('note', '')}".strip())
    elif route == "border":
        de = fees["de"]
        if cur == "EUR" and refund_de_vat:
            if goods >= de["export_refund_min_eur"]:
                refund = goods - goods / (1 + de["vat_pct"] / 100)
                add(f"German VAT refund ({de['vat_pct']:g}%, export certificate)", -refund * fx)
                if refund_fee_pct:
                    add(f"Refund handling fee {refund_fee_pct:g}%", refund * fx * refund_fee_pct / 100)
                goods_chf -= refund * fx
            else:
                notes.append(
                    f"Below EUR {de['export_refund_min_eur']} per receipt: no German VAT refund "
                    "(check whether the minimum has been dropped)."
                )
        allowance = fees["traveller"]["allowance_chf"]
        if goods_chf > allowance:
            add(f"Swiss VAT {vat_pct:g}% (value above CHF {allowance} allowance)", goods_chf * vat_pct / 100)
            notes.append("Declare it at the border or in the QuickZoll app before crossing.")
        else:
            notes.append(f"Under the CHF {allowance}/person/day traveller allowance.")
        if station_fee:
            add("Parcel station fee", station_fee * fx)
        if travel_chf:
            add("Travel to the border", travel_chf)

    total = round(sum(line["chf"] for line in lines), 2)
    return {"route": route, "currency": cur, "fx": fx, "lines": lines, "total_chf": total, "notes": notes}


def format_breakdown(res: dict, fx_source: str = "") -> str:
    out = [f"Landed cost in Switzerland (route: {res['route']})"]
    if res["currency"] != "CHF":
        out.append(f"  FX {res['currency']}->CHF {res['fx']:.4f} ({fx_source})")
    width = max([len(line["label"]) for line in res["lines"]] + [12])
    for line in res["lines"]:
        out.append(f"  {line['label']:<{width}}  CHF {line['chf']:>9,.2f}")
    out.append("  " + "-" * (width + 15))
    out.append(f"  {'Total landed':<{width}}  CHF {res['total_chf']:>9,.2f}")
    for n in res["notes"]:
        out.append(f"  note: {n}")
    return "\n".join(out)


# ------------------------------------------------------------------ offers


def read_offers(path: str) -> list:
    if path == "-":
        text = sys.stdin.read()
        name = "stdin.json"
    else:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        name = path
    if name.lower().endswith(".csv"):
        return [dict(row) for row in csv.DictReader(text.splitlines())]
    data = json.loads(text)
    return data["offers"] if isinstance(data, dict) else data


def _num(v, default=0.0) -> float:
    if v is None or v == "":
        return default
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace("'", "").replace("’", "").replace("CHF", "").replace("EUR", "")
    s = s.replace("€", "").replace(".-", "").replace(".–", "").replace(",", ".").strip()
    return float(s)


def _flag(v) -> bool:
    return str(v).strip().lower() in ("1", "true", "yes", "y", "ja")


def evaluate_offers(offers: list, fx_overrides: dict, card_fee_pct: float = 0.0) -> list:
    rows = []
    for o in offers:
        cur = (o.get("currency") or "CHF").upper()
        route = o.get("route") or ("ch" if cur == "CHF" else "post")
        fx, fx_src = resolve_fx(cur, fx_overrides)
        strip = o.get("strip_vat")
        strip_pct = 0.0
        if strip not in (None, "", False, "false", "no", "0"):
            strip_pct = 19.0 if str(strip).lower() in ("true", "yes", "1") else _num(strip)
        res = landed_cost(
            price=_num(o.get("price")),
            currency=cur,
            shipping=_num(o.get("shipping")),
            route=route,
            fx=fx,
            card_fee_pct=_num(o.get("card_fee_pct"), card_fee_pct),
            reduced_vat=_flag(o.get("reduced_vat")),
            strip_vat_pct=strip_pct,
            origin=o.get("origin") or "eu",
            duty_chf=_num(o.get("duty_chf")),
            refund_de_vat=not _flag(o.get("no_refund")),
            station_fee=_num(o.get("station_fee")),
            travel_chf=_num(o.get("travel_chf")),
        )
        rows.append({"offer": o, "result": res, "fx_source": fx_src})
    rows.sort(key=lambda r: r["result"]["total_chf"])
    return rows


def _cell(s) -> str:
    return str(s or "").replace("|", "/").replace("\n", " ").strip()


def render_table(rows: list) -> str:
    bench = next((r for r in rows if BENCHMARK_RE.search(str(r["offer"].get("shop", "")))), None)
    head = ["#", "Landed CHF", "Offer", "Shop", "Condition", "Route"]
    if bench:
        head.append("vs Galaxus")
    head += ["Returns / warranty", "Notes"]
    out = ["| " + " | ".join(head) + " |", "|" + "|".join(["---"] * len(head)) + "|"]
    for i, r in enumerate(rows, 1):
        o, res = r["offer"], r["result"]
        title = _cell(o.get("title")) or "(untitled)"
        offer = f"[{title}]({o['url']})" if o.get("url") else title
        cond = _cell(o.get("condition") or "new")
        if o.get("auction") and _flag(o.get("auction")):
            cond += " - AUCTION, current bid"
            if o.get("ends"):
                cond += f", ends {_cell(o['ends'])}"
        cells = [str(i), f"**{res['total_chf']:,.2f}**", offer, _cell(o.get("shop")), cond, res["route"]]
        if bench:
            delta = res["total_chf"] - bench["result"]["total_chf"]
            cells.append("benchmark" if r is bench else f"{delta:+,.2f}")
        notes = [_cell(o.get("notes"))] + [_cell(n) for n in res["notes"] if "Route 'ch'" not in n]
        cells += [_cell(o.get("returns")), "; ".join(n for n in notes if n)]
        out.append("| " + " | ".join(cells) + " |")
    if bench and rows and rows[0] is not bench:
        best, b = rows[0]["result"]["total_chf"], bench["result"]["total_chf"]
        out.append("")
        out.append(f"Best offer beats Galaxus/Digitec by **CHF {b - best:,.2f}** ({(b - best) / b * 100:.0f}%).")
    elif bench and rows and rows[0] is bench:
        out.append("")
        out.append("Galaxus/Digitec is the cheapest offer found. Respect.")
    return "\n".join(out)


# ------------------------------------------------------------------ sources


def build_urls(query: str, regions: set, kinds: set) -> list:
    q = urllib.parse.quote_plus(query)
    q_path = urllib.parse.quote(query)
    q_slug = urllib.parse.quote(re.sub(r"[^\w]+", "-", query.lower()).strip("-"))
    out = []
    for s in load_json("sources.json")["sources"]:
        if s["region"] not in regions or s["kind"] not in kinds:
            continue
        url = s["url"].replace("{q_path}", q_path).replace("{q_slug}", q_slug).replace("{q}", q)
        out.append({**s, "search_url": url})
    return out


KIND_ORDER = ["compare", "shop", "used", "refurb", "deals", "reviews"]


# --------------------------------------------------------------------- CLI


def cmd_urls(a) -> None:
    regions = {"CH", "DE"} if a.de else {"CH"}
    kinds = set(KIND_ORDER)
    if a.no_used:
        kinds -= {"used", "refurb"}
    if a.no_new:
        kinds -= {"shop", "compare"}
    if not a.reviews:
        kinds -= {"reviews"}
    items = build_urls(a.query, regions, kinds)
    if a.json:
        print(json.dumps(items, indent=2, ensure_ascii=False))
        return
    for kind in KIND_ORDER:
        group = [s for s in items if s["kind"] == kind]
        if not group:
            continue
        print(f"\n## {kind}")
        for s in group:
            print(f"- {s['name']} [{s['region']}]: {s['search_url']}")
            if a.tips:
                print(f"    tip: {s['tip']}")


def cmd_sources(a) -> None:
    for s in load_json("sources.json")["sources"]:
        v = s["verified"] or "unverified"
        print(f"{s['id']:<22} {s['kind']:<8} {s['region']}  {v:<10}  {s['name']}")


def cmd_fx(a) -> None:
    rate, src = fx_rate(a.currency)
    print(f"1 {a.currency.upper()} = {rate:.4f} CHF ({src})")


def cmd_landed(a) -> None:
    overrides = parse_fx_overrides(a.fx)
    fx, src = resolve_fx(a.currency, overrides)
    res = landed_cost(
        price=a.price,
        currency=a.currency,
        shipping=a.shipping,
        route=a.route,
        fx=fx,
        card_fee_pct=a.card_fee,
        reduced_vat=a.reduced_vat,
        strip_vat_pct=a.strip_vat,
        origin=a.origin,
        duty_chf=a.duty,
        refund_de_vat=not a.no_refund,
        refund_fee_pct=a.refund_fee,
        station_fee=a.station_fee,
        travel_chf=a.travel,
    )
    if a.json:
        print(json.dumps({**res, "fx_source": src}, indent=2))
    else:
        print(format_breakdown(res, src))


def cmd_compare(a) -> None:
    rows = evaluate_offers(read_offers(a.offers), parse_fx_overrides(a.fx), a.card_fee)
    if a.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return
    fx_used = sorted({f"{r['result']['currency']} {r['result']['fx']:.4f} ({r['fx_source']})"
                      for r in rows if r["result"]["currency"] != "CHF"})
    text = render_table(rows)
    if fx_used:
        text += "\n\nExchange rates: " + "; ".join(fx_used)
    text += f"\nFees as of {FEES['verified']} (see data/fees.json)."
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print(f"wrote {a.out}")
    print(text)


def cmd_report(a) -> None:
    if HERE not in sys.path:
        sys.path.insert(0, HERE)  # report.py lives next to this file
    import report as _report

    with open(a.research, encoding="utf-8") as f:
        research = json.load(f)
    rows = evaluate_offers(research.get("offers") or [], parse_fx_overrides(a.fx), a.card_fee)
    fx_used = sorted({f"{r['result']['currency']} {r['result']['fx']:.4f} ({r['fx_source']})"
                      for r in rows if r["result"]["currency"] != "CHF"})
    page = _report.render(research, rows, fx_used, FEES["verified"], VERSION)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"wrote {a.out} ({len(rows)} offers)")


def main(argv: list | None = None) -> None:
    p = argparse.ArgumentParser(prog="gk.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    u = sub.add_parser("urls", help="search URLs for a query on every source")
    u.add_argument("query")
    u.add_argument("--de", action="store_true", help="include German sources")
    u.add_argument("--no-used", action="store_true", help="skip used, auction and refurbished sources")
    u.add_argument("--no-new", action="store_true", help="skip shops and price comparison")
    u.add_argument("--reviews", action="store_true", help="include review and test sources")
    u.add_argument("--tips", action="store_true", help="print a usage tip per source")
    u.add_argument("--json", action="store_true")
    u.set_defaults(func=cmd_urls)

    s = sub.add_parser("sources", help="list the source catalog")
    s.set_defaults(func=cmd_sources)

    f = sub.add_parser("fx", help="current ECB rate to CHF")
    f.add_argument("currency")
    f.set_defaults(func=cmd_fx)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--fx", action="append", metavar="RATE|CUR=RATE", help="fixed rate(s) instead of the live ECB rate")
    common.add_argument("--card-fee", type=float, default=0.0, metavar="PCT",
                        help="card surcharge on foreign-currency payments in %% (Swiss cards: often 1.5-2.5)")
    common.add_argument("--json", action="store_true")

    l = sub.add_parser("landed", parents=[common], help="landed cost of one offer in CHF",
                       epilog=ROUTE_HELP, formatter_class=argparse.RawDescriptionHelpFormatter)
    l.add_argument("price", type=float)
    l.add_argument("--currency", default="CHF")
    l.add_argument("--shipping", type=float, default=0.0)
    l.add_argument("--route", choices=ROUTES, default="ch")
    l.add_argument("--reduced-vat", action="store_true", help="2.6%% rate (books, food, medicines)")
    l.add_argument("--strip-vat", type=float, default=0.0, metavar="PCT",
                   help="price includes foreign VAT that the shop removes for export (e.g. 19)")
    l.add_argument("--origin", choices=("eu", "other"), default="eu", help="for the Swiss Post fee")
    l.add_argument("--duty", type=float, default=0.0, metavar="CHF", help="customs duty (food/agri only)")
    l.add_argument("--no-refund", action="store_true", help="border: no German VAT refund")
    l.add_argument("--refund-fee", type=float, default=0.0, metavar="PCT", help="border: shop's cut of the VAT refund")
    l.add_argument("--station-fee", type=float, default=0.0, metavar="AMOUNT", help="border: parcel station fee (offer currency)")
    l.add_argument("--travel", type=float, default=0.0, metavar="CHF", help="border: travel cost")
    l.set_defaults(func=cmd_landed)

    c = sub.add_parser("compare", parents=[common], help="rank offers (JSON or CSV) by landed CHF",
                       epilog=ROUTE_HELP, formatter_class=argparse.RawDescriptionHelpFormatter)
    c.add_argument("offers", help="offers.json / offers.csv, or - for stdin")
    c.add_argument("--out", help="also write the markdown table to this file")
    c.set_defaults(func=cmd_compare)

    r = sub.add_parser("report", parents=[common], help="render research.json as a self-contained HTML report")
    r.add_argument("research", help="research.json written by the agent (see references/research-schema.md)")
    r.add_argument("--out", default="report.html")
    r.set_defaults(func=cmd_report)

    a = p.parse_args(argv)
    a.func(a)


if __name__ == "__main__":
    main()
