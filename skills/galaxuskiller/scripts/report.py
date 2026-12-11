"""Render a galaxuskiller research.json into one self-contained HTML report.

Used by `gk.py report research.json --out report.html`. Standard library only.
The schema is documented in ../references/research-schema.md.
"""
from __future__ import annotations

import datetime as _dt
import html
import re

BENCHMARK_RE = re.compile(r"galaxus|digitec", re.I)


def esc(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def safe_url(u) -> str:
    u = str(u or "").strip()
    return u if re.match(r"^https?://", u, re.I) else ""


def chf(v: float) -> str:
    return f"{v:,.2f}".replace(",", "’")


def is_benchmark(row) -> bool:
    return bool(BENCHMARK_RE.search(str(row["offer"].get("shop", ""))))


def _flag(v) -> bool:
    return str(v).strip().lower() in ("1", "true", "yes", "y", "ja")


def eligible(row) -> bool:
    """Offers the basket may pick: verified and with a fixed price."""
    o = row["offer"]
    if o.get("verified") is not None and not _flag(o.get("verified")):
        return False
    return not _flag(o.get("auction"))


def covers(row, items) -> list:
    o = row["offer"]
    c = o.get("covers") or ([o["item"]] if o.get("item") else [])
    if not c and len(items) == 1:
        c = [items[0]["id"]]
    return [x for x in c if x in {it["id"] for it in items}]


def best_basket(items: list, rows: list, keep=lambda r: True):
    """Cheapest set of offers that covers every item (set-cover DP over item bitmasks)."""
    if not items:
        return None
    idx = {it["id"]: i for i, it in enumerate(items)}
    full = (1 << len(items)) - 1
    cands = []
    for r in rows:
        if not (eligible(r) and keep(r)):
            continue
        m = 0
        for c in covers(r, items):
            m |= 1 << idx[c]
        if m:
            cands.append((m, r))
    dp = {0: (0.0, [])}
    for mask in range(full + 1):
        if mask not in dp:
            continue
        cost, chosen = dp[mask]
        for m, r in cands:
            if m & ~mask == 0:
                continue
            nm, nc = mask | m, cost + r["result"]["total_chf"]
            if nm not in dp or nc < dp[nm][0] - 1e-9:
                dp[nm] = (nc, chosen + [r])
    if full not in dp:
        return None
    return {"total": round(dp[full][0], 2), "offers": dp[full][1]}


CSS = """
:root{--bg:#f6f5f2;--card:#fff;--ink:#16161a;--muted:#6b6b76;--line:#e4e2dc;--accent:#d7263d;--good:#137a4b;--good-bg:#e6f4ec;--warn:#8a5a00;--warn-bg:#fff4d6;--chip:#efede8}
@media (prefers-color-scheme:dark){:root{--bg:#121215;--card:#1b1b20;--ink:#ececf1;--muted:#9a9aa6;--line:#2c2c34;--accent:#ff4d63;--good:#4cd18f;--good-bg:#173226;--warn:#f3c460;--warn-bg:#332a12;--chip:#26262d}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:1120px;margin:0 auto;padding:28px 20px 60px}
.brand{font-weight:800;letter-spacing:-.02em;font-size:14px;text-transform:uppercase;color:var(--accent)}
.brand span{color:var(--muted);font-weight:600;text-transform:none;letter-spacing:0;margin-left:8px}
h1{font-size:30px;line-height:1.15;margin:6px 0 4px;letter-spacing:-.02em}
h2{font-size:19px;margin:34px 0 10px;letter-spacing:-.01em}
h3{font-size:16px;margin:24px 0 4px}
.meta{color:var(--muted);font-size:13px}
.chip{display:inline-block;background:var(--chip);border-radius:99px;padding:1px 9px;font-size:12px;margin:2px 4px 2px 0;color:var(--ink)}
.chip.on{background:var(--good-bg);color:var(--good)}
.hero{display:grid;grid-template-columns:1.1fr 1fr;gap:16px;margin-top:20px}
@media (max-width:820px){.hero{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}
.big{font-size:40px;font-weight:800;letter-spacing:-.03em;line-height:1}
.big small{font-size:16px;font-weight:600;color:var(--muted);margin-left:4px}
.save{display:inline-block;margin-top:10px;background:var(--good-bg);color:var(--good);font-weight:700;border-radius:8px;padding:4px 10px}
.lose{display:inline-block;margin-top:10px;background:var(--warn-bg);color:var(--warn);font-weight:700;border-radius:8px;padding:4px 10px}
.label{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:700;margin-bottom:6px}
.verdict h3{margin-top:0;font-size:18px}
.verdict p{margin:6px 0}
.tbl{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:14px}
table{border-collapse:collapse;width:100%;font-size:14px}
th{text-align:left;font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);font-weight:700;padding:10px 12px;border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top}
tr:last-child td{border-bottom:0}
td.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;font-weight:700}
td.delta{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.neg{color:var(--good)}.pos{color:var(--accent)}
tr.best td{background:var(--good-bg)}
a{color:inherit;text-decoration-color:var(--accent);text-underline-offset:2px}
.badge{display:inline-block;font-size:11px;font-weight:700;border-radius:6px;padding:0 6px;margin-left:4px;vertical-align:1px;white-space:nowrap}
.b-warn{background:var(--warn-bg);color:var(--warn)}.b-good{background:var(--good-bg);color:var(--good)}.b-gray{background:var(--chip);color:var(--muted)}
.why{color:var(--muted);font-size:14px;margin:0 0 8px}
.note{color:var(--muted);font-size:13px}
ul.clean{padding-left:18px;margin:6px 0}
ul.clean li{margin:3px 0}
footer{margin-top:40px;color:var(--muted);font-size:12px;border-top:1px solid var(--line);padding-top:14px}
@media print{body{background:#fff}.card,.tbl{border-color:#ccc}}
"""


def _offer_cell(o) -> str:
    title = esc(o.get("title") or "(untitled)")
    url = safe_url(o.get("url"))
    s = f'<a href="{esc(url)}" target="_blank" rel="noopener">{title}</a>' if url else title
    badges = []
    if o.get("verified") is not None and not _flag(o.get("verified")):
        badges.append('<span class="badge b-warn">unverified</span>')
    if _flag(o.get("auction")):
        end = f", ends {esc(o['ends'])}" if o.get("ends") else ""
        badges.append(f'<span class="badge b-warn">auction: current bid{end}</span>')
    return s + "".join(badges)


def _route_label(route: str) -> str:
    return {"ch": "Swiss seller", "prepaid": "import, VAT prepaid", "border": "German address",
            "post": "import via Post"}.get(route, f"import via {route}")


def _offers_table(rows, items, bench_total=None, best_row=None) -> str:
    names = {it["id"]: it.get("name", it["id"]) for it in items}
    head = ["Landed CHF", "Offer", "Shop", "Condition", "Delivery"]
    if bench_total is not None:
        head.append("vs Galaxus")
    head += ["Returns", "Notes"]
    out = ['<div class="tbl"><table><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>"]
    for r in rows:
        o, res = r["offer"], r["result"]
        cls = ' class="best"' if r is best_row else ""
        cov = covers(r, items)
        kit = ""
        if len(cov) > 1:
            kit = '<div class="note">covers: ' + esc(", ".join(names[c] for c in cov)) + "</div>"
        cells = [f'<td class="num">{chf(res["total_chf"])}</td>', f"<td>{_offer_cell(o)}{kit}</td>",
                 f"<td>{esc(o.get('shop'))}</td>", f"<td>{esc(o.get('condition') or 'new')}</td>",
                 f"<td>{esc(_route_label(res['route']))}</td>"]
        if bench_total is not None:
            if is_benchmark(r):
                cells.append('<td class="delta"><span class="badge b-gray">benchmark</span></td>')
            else:
                d = res["total_chf"] - bench_total
                cells.append(f'<td class="delta {"neg" if d < 0 else "pos"}">{"+" if d > 0 else ""}{chf(d)}</td>')
        notes = [esc(o.get("notes"))] + [esc(n) for n in res["notes"] if "Route 'ch'" not in n]
        if o.get("seen_at"):
            notes.append(f"seen {esc(o['seen_at'])}")
        cells += [f"<td>{esc(o.get('returns'))}</td>", f'<td class="note">{"<br>".join(n for n in notes if n)}</td>']
        out.append(f"<tr{cls}>" + "".join(cells) + "</tr>")
    out.append("</tbody></table></div>")
    return "\n".join(out)


def render(research: dict, rows: list, fx_info: list, fees_verified: str, version: str) -> str:
    items = research.get("items") or [{"id": "main", "name": research.get("query", "Product")}]
    required = [it for it in items if not _flag(it.get("optional"))]
    optional = [it for it in items if _flag(it.get("optional"))]
    names = {it["id"]: it.get("name", it["id"]) for it in items}

    basket = best_basket(required, rows)
    bench = best_basket(required, rows, keep=is_benchmark)
    full_basket = best_basket(items, rows) if optional else None
    full_bench = best_basket(items, rows, keep=is_benchmark) if optional else None

    s = research.get("settings") or {}
    chips = [("Delivery CH", True), ("Germany", _flag(s.get("germany"))), ("New", s.get("new", True) is not False),
             ("Used & auctions", s.get("used", True) is not False)]
    when = research.get("searched_at") or _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    agent = f" · researched by {esc(research['agent'])}" if research.get("agent") else ""

    h = ["<!doctype html><html lang='en'><head><meta charset='utf-8'>",
         "<meta name='viewport' content='width=device-width,initial-scale=1'>",
         f"<title>galaxuskiller: {esc(research.get('query', 'report'))}</title><style>{CSS}</style></head><body><div class='wrap'>",
         "<div class='brand'>galaxuskiller<span>landed-price report for Switzerland</span></div>",
         f"<h1>{esc(research.get('query', 'Price research'))}</h1>",
         f"<div class='meta'>Searched {esc(when)}{agent}</div><div style='margin-top:8px'>"
         + "".join(f"<span class='chip{' on' if on else ''}'>{esc(n)}: {'on' if on else 'off'}</span>" for n, on in chips)
         + "</div>"]

    # hero
    h.append("<div class='hero'><div class='card'>")
    h.append("<div class='label'>Cheapest way to get " + ("everything" if len(required) > 1 else "it") + "</div>")
    if basket:
        h.append(f"<div class='big'>CHF {chf(basket['total'])}<small>delivered</small></div>")
        if bench:
            d = bench["total"] - basket["total"]
            if d > 0.005:
                h.append(f"<div class='save'>CHF {chf(d)} ({d / bench['total'] * 100:.0f}%) less than Galaxus at CHF {chf(bench['total'])}</div>")
            else:
                h.append(f"<div class='lose'>Galaxus is the cheapest at CHF {chf(bench['total'])}. Respect.</div>")
        else:
            h.append("<div class='note' style='margin-top:10px'>No Galaxus/Digitec price for the full basket was recorded.</div>")
        if full_basket and optional:
            extra = f"With the extras: CHF {chf(full_basket['total'])}"
            if full_bench:
                extra += f" (Galaxus: CHF {chf(full_bench['total'])})"
            h.append(f"<div class='note' style='margin-top:10px'>{extra}</div>")
    else:
        h.append("<div class='big'>-</div><div class='note'>No verified fixed-price offer covers every item yet.</div>")
    h.append("</div><div class='card verdict'><div class='label'>Verdict</div>")
    v = research.get("verdict") or {}
    if v.get("headline"):
        h.append(f"<h3>{esc(v['headline'])}</h3>")
    for para in str(v.get("text") or "").split("\n\n"):
        if para.strip():
            h.append(f"<p>{esc(para.strip())}</p>")
    if v.get("picks"):
        h.append("<ul class='clean'>" + "".join(f"<li>{esc(p)}</li>" for p in v["picks"]) + "</ul>")
    h.append("</div></div>")

    # basket
    if basket and (len(required) > 1 or optional):
        h.append("<h2>The basket</h2><div class='tbl'><table><thead><tr><th>Covers</th><th>Offer</th><th>Shop</th><th>Condition</th><th>Landed CHF</th></tr></thead><tbody>")
        for r in basket["offers"]:
            h.append(f"<tr><td>{esc(', '.join(names[c] for c in covers(r, required)))}</td><td>{_offer_cell(r['offer'])}</td>"
                     f"<td>{esc(r['offer'].get('shop'))}</td><td>{esc(r['offer'].get('condition') or 'new')}</td>"
                     f"<td class='num'>{chf(r['result']['total_chf'])}</td></tr>")
        h.append(f"<tr><td colspan='4'><b>Total</b></td><td class='num'>{chf(basket['total'])}</td></tr></tbody></table></div>")
        h.append("<p class='note'>Picked automatically: the cheapest combination of verified fixed-price offers (kits included) that covers every required item. Unverified offers and running auctions are shown below but never picked.</p>")

    # per item
    multi = [r for r in rows if len(covers(r, items)) > 1]
    h.append("<h2>All offers</h2>")
    for it in items:
        item_rows = [r for r in rows if covers(r, items) == [it["id"]]]
        if not item_rows:
            continue
        b = next((r for r in item_rows if is_benchmark(r)), None)
        best = next((r for r in item_rows if eligible(r)), None)
        tag = " <span class='badge b-gray'>optional</span>" if _flag(it.get("optional")) else ""
        h.append(f"<h3>{esc(it.get('name', it['id']))}{tag}</h3>")
        if it.get("why"):
            h.append(f"<p class='why'>{esc(it['why'])}</p>")
        h.append(_offers_table(item_rows, items, b["result"]["total_chf"] if b else None, best))
    if multi:
        h.append("<h3>Kits and bundles</h3><p class='why'>Offers that cover more than one item. The basket uses them when they beat buying the parts separately.</p>")
        h.append(_offers_table(multi, items))

    if research.get("shortlist"):
        h.append("<h2>Shortlist</h2><div class='tbl'><table><thead><tr><th>Model</th><th>Why</th><th>Source</th></tr></thead><tbody>")
        for m in research["shortlist"]:
            src = safe_url(m.get("url"))
            src_cell = f"<a href='{esc(src)}' target='_blank' rel='noopener'>{esc(m.get('source') or 'link')}</a>" if src else esc(m.get("source"))
            h.append(f"<tr><td><b>{esc(m.get('model'))}</b></td><td>{esc(m.get('why'))}</td><td>{src_cell}</td></tr>")
        h.append("</tbody></table></div>")

    if research.get("caveats"):
        h.append("<h2>Caveats</h2><ul class='clean'>" + "".join(f"<li>{esc(c)}</li>" for c in research["caveats"]) + "</ul>")

    if research.get("sources_checked"):
        h.append("<h2>Sources checked</h2><ul class='clean'>")
        for sc in research["sources_checked"]:
            h.append(f"<li><b>{esc(sc.get('source'))}</b>: {esc(sc.get('status'))}" + (f" <span class='note'>{esc(sc.get('note'))}</span>" if sc.get("note") else "") + "</li>")
        h.append("</ul>")

    fx = "; ".join(fx_info) if fx_info else "all prices in CHF"
    h.append(f"<footer>Landed CHF = price + shipping + Swiss import VAT + carrier clearance fee (+ card fee, travel) as computed by gk.py. "
             f"Exchange rates: {esc(fx)}. Fees as of {esc(fees_verified)}. Prices change: check the shop before buying. "
             f"galaxuskiller {esc(version)}, not affiliated with Digitec Galaxus AG.</footer>")
    h.append("</div></body></html>")
    return "\n".join(h)
