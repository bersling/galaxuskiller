"""Run with: python3 -m unittest discover -s tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "galaxuskiller", "scripts"))

import gk  # noqa: E402


class LandedCost(unittest.TestCase):
    def test_swiss_shop_is_price_plus_shipping(self):
        r = gk.landed_cost(100, shipping=8.9)
        self.assertEqual(r["total_chf"], 108.9)

    def test_post_adds_vat_and_post_fee(self):
        # EUR 200 + 10 shipping @ 0.95 -> goods 190, shipping 9.50
        r = gk.landed_cost(200, "EUR", shipping=10, route="post", fx=0.95)
        vat = round(199.5 * 0.081, 2)  # 16.16
        fee = round(13 + 190 * 0.03, 2)  # 18.70
        self.assertAlmostEqual(r["total_chf"], round(190 + 9.5 + vat + fee, 2), places=2)

    def test_small_amounts_are_not_collected(self):
        r = gk.landed_cost(40, "EUR", route="post", fx=1.0)
        self.assertEqual(r["total_chf"], 40.0)
        self.assertTrue(any("not collected" in n for n in r["notes"]))

    def test_non_eu_post_fee(self):
        r = gk.landed_cost(100, "USD", route="post", fx=1.0, origin="other")
        labels = {line["label"]: line["chf"] for line in r["lines"]}
        self.assertIn(19.0, labels.values())  # 16 + 3%

    def test_courier_flat_fee(self):
        r = gk.landed_cost(300, "EUR", route="dhl-express", fx=1.0)
        self.assertAlmostEqual(r["total_chf"], 300 + 24.3 + 19.0, places=2)

    def test_strip_german_vat(self):
        r = gk.landed_cost(119, "EUR", route="prepaid", fx=1.0, strip_vat_pct=19)
        self.assertEqual(r["total_chf"], 100.0)

    def test_card_fee_only_for_foreign_currency(self):
        self.assertEqual(gk.landed_cost(100, card_fee_pct=2)["total_chf"], 100.0)
        self.assertEqual(gk.landed_cost(100, "EUR", route="prepaid", fx=1.0, card_fee_pct=2)["total_chf"], 102.0)

    def test_border_under_allowance(self):
        r = gk.landed_cost(119, "EUR", route="border", fx=1.0, station_fee=4)
        self.assertEqual(r["total_chf"], 104.0)  # 100 net + 4 station

    def test_border_over_allowance_pays_swiss_vat_on_full_value(self):
        r = gk.landed_cost(238, "EUR", route="border", fx=1.0)
        self.assertAlmostEqual(r["total_chf"], 200 + 16.2, places=2)

    def test_border_below_refund_minimum(self):
        r = gk.landed_cost(40, "EUR", route="border", fx=1.0)
        self.assertEqual(r["total_chf"], 40.0)

    def test_unknown_route(self):
        with self.assertRaises(ValueError):
            gk.landed_cost(1, route="teleport")


class Compare(unittest.TestCase):
    OFFERS = [
        {"title": "A", "shop": "Galaxus", "price": 120},
        {"title": "B", "shop": "ricardo", "price": "79.-", "shipping": 9, "condition": "used", "auction": True},
        {"title": "C", "shop": "amazon.de", "price": 95, "currency": "EUR", "route": "prepaid"},
    ]

    def test_ranking_and_benchmark(self):
        rows = gk.evaluate_offers(self.OFFERS, {"EUR": 1.0})
        self.assertEqual([r["offer"]["title"] for r in rows], ["B", "C", "A"])
        table = gk.render_table(rows)
        self.assertIn("vs Galaxus", table)
        self.assertIn("-32.00", table)
        self.assertIn("beats Galaxus/Digitec by **CHF 32.00**", table)
        self.assertIn("AUCTION", table)

    def test_default_route_for_foreign_currency_is_post(self):
        rows = gk.evaluate_offers([{"title": "X", "price": 300, "currency": "EUR"}], {"*": 1.0})
        self.assertEqual(rows[0]["result"]["route"], "post")


class Urls(unittest.TestCase):
    def test_encoding_and_filters(self):
        items = gk.build_urls("philips avent", {"CH"}, {"used"})
        by_id = {s["id"]: s["search_url"] for s in items}
        self.assertEqual(by_id["ricardo"], "https://www.ricardo.ch/de/s/philips%20avent")
        self.assertIn("query=philips+avent", by_id["tutti"])
        self.assertNotIn("idealo", by_id)

    def test_german_slug(self):
        items = gk.build_urls("Philips Avent SCD891", {"DE"}, {"used"})
        by_id = {s["id"]: s["search_url"] for s in items}
        self.assertEqual(by_id["kleinanzeigen"], "https://www.kleinanzeigen.de/s-philips-avent-scd891/k0")


class Report(unittest.TestCase):
    FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "research.json")

    def setUp(self):
        import json
        import report
        self.report = report
        with open(self.FIXTURE) as f:
            self.research = json.load(f)
        self.rows = gk.evaluate_offers(self.research["offers"], {"EUR": 1.0})
        self.items = self.research["items"]

    def required(self):
        return [it for it in self.items if not it.get("optional")]

    def test_basket_prefers_kit_and_skips_unverified_and_auctions(self):
        b = self.report.best_basket(self.required(), self.rows)
        self.assertEqual(b["total"], 300.0)
        self.assertEqual([r["offer"]["title"] for r in b["offers"]], ["Drill kit"])

    def test_benchmark_basket(self):
        b = self.report.best_basket(self.required(), self.rows, keep=self.report.is_benchmark)
        self.assertEqual(b["total"], 340.0)

    def test_full_basket_with_optional_import(self):
        b = self.report.best_basket(self.items, self.rows)
        # scanner from DE: 100 + 8.10 VAT + 13 + 3 Post fee = 124.10 > Galaxus 120
        self.assertEqual(b["total"], 420.0)

    def test_render_escapes_and_drops_unsafe_urls(self):
        page = self.report.render(self.research, self.rows, [], "2026-12-11", "test")
        self.assertIn("CHF 40.00 (12%) less than Galaxus", page)
        self.assertNotIn("<b>not bold</b>", page)
        self.assertNotIn("javascript:", page)
        self.assertIn("unverified", page)
        self.assertIn("auction: current bid", page)


if __name__ == "__main__":
    unittest.main()
