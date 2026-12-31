"""Checks for the web app's API, using a tiny made-up price table (hand-solved answers).

    python -m unittest tests.test_app -v
"""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import server  # noqa: E402

CT_HEAD = ["scrape_date", "store", "basket_id", "item", "category", "pack_size", "monthly_qty", "product",
           "pack_size_ratio", "price_per_basket_pack", "item_median", "flag"]
OFFER_HEAD = ["offer_id", "bank", "store", "discount_pct", "applies_to", "min_bill_lkr", "max_discount_lkr",
              "max_qty_per_item", "weekdays", "only_dates", "excluded_dates", "valid_from", "valid_to",
              "card_condition", "source_text", "verified"]


def write(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


class AppApi(unittest.TestCase):
    """Toy data: veg V (keells 1000, cargills 900), rice R (keells 500, cargills 450).
    One offer: People's Bank, keells, 25% off vegetables on Mondays.
      Monday : best plan = V at keells (1000-250) + R at cargills (450) = 1200 ; no card 1350.
      Tuesday: no offer applies, so 1350 and no card needed."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        ct = []
        for day in ("2026-12-05", "2026-12-06"):
            for s, v, r in (("keells", 1000, 500), ("cargills", 900, 450)):
                ct.append([day, s, "V", "Veg", "vegetables", "1kg", 1, "Veg", 1, v, v, ""])
                ct.append([day, s, "R", "Rice", "rice_cereals", "5kg", 1, "Rice", 1, r, r, ""])
        write(d / "cost_table.csv", CT_HEAD, ct)
        write(d / "basket.csv", ["basket_id", "category", "item", "pack_size", "monthly_qty"],
              [["V", "vegetables", "Veg", "1kg", 1], ["R", "rice_cereals", "Rice", "5kg", 1]])
        write(d / "card_offers.csv", OFFER_HEAD,
              [["O1", "People's Bank", "Keells", 25, "vegetables", 0, "", "", "Mon", "", "", "2026-11-01", "2026-12-31",
                "Credit card", "25% off veg Mondays", "no"]])
        server.COST_TABLE, server.BASKET, server.OFFERS = d / "cost_table.csv", d / "basket.csv", d / "card_offers.csv"
        server._cache.clear()
        cls.c = server.app.test_client()
        cls.items = [dict(id="V", qty=1), dict(id="R", qty=1)]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def post(self, **kw):
        body = dict(mode="day", items=self.items)
        body.update(kw)
        return self.c.post("/api/optimize", json=body)

    def test_info_and_items(self):
        i = self.c.get("/api/info").json
        self.assertEqual(i["newest_price_date"], "2026-12-06")
        self.assertEqual([b["name"] for b in i["banks"]], ["People's Bank"])
        self.assertEqual([x["id"] for x in self.c.get("/api/items").json["items"]], ["V", "R"])

    def test_monday_recommends_the_card(self):
        j = self.post(day="2026-12-07").json                         # a Monday
        self.assertTrue(j["ok"])
        self.assertEqual(j["selected"]["cards"], ["People's Bank"])
        self.assertAlmostEqual(j["selected"]["total"], 1200)
        self.assertAlmostEqual(j["selected"]["saving"], 150)
        by_store = {s["store"]: s for s in j["selected"]["stores"]}
        self.assertEqual(set(by_store), {"keells", "cargills"})
        self.assertEqual(by_store["keells"]["bank"], "People's Bank")
        self.assertAlmostEqual(by_store["keells"]["discount"], 250)
        self.assertAlmostEqual(by_store["keells"]["pay"], 750)
        self.assertEqual([i["id"] for i in by_store["cargills"]["items"]], ["R"])
        self.assertEqual(j["ranking"][0]["keys"], ["peoples"])
        self.assertTrue(any("not been checked" in w for w in j["warnings"]))     # offer is unverified

    def test_tuesday_no_card_helps(self):
        j = self.post(day="2026-12-08").json                         # a Tuesday
        self.assertEqual(j["selected"]["keys"], [])
        self.assertAlmostEqual(j["selected"]["total"], 1350)
        self.assertIsNone(j["best_single"])

    def test_plan_for_a_chosen_card(self):
        j = self.post(day="2026-12-07", plan_cards="none").json
        self.assertAlmostEqual(j["selected"]["total"], 1350)
        j = self.post(day="2026-12-07", plan_cards=["peoples"]).json
        self.assertAlmostEqual(j["selected"]["total"], 1200)

    def test_quantity_changes_the_answer(self):
        j = self.post(day="2026-12-07", items=[dict(id="V", qty=2)]).json   # veg only: all at keells, 25% off
        self.assertAlmostEqual(j["selected"]["total"], 2000 - 500)
        self.assertEqual([s["store"] for s in j["selected"]["stores"]], ["keells"])

    def test_stale_price_warning_and_month_mode(self):
        j = self.post(day="2026-12-20").json
        self.assertTrue(any("newest prices" in w for w in j["warnings"]))
        j = self.post(mode="month", month="2026-12").json
        self.assertTrue(j["ok"])
        self.assertAlmostEqual(j["selected"]["total"], 1200)          # a Monday exists in December

    def test_bad_requests(self):
        for body in (dict(items=[]), dict(items=[dict(id="V", qty=0)]), dict(items=[dict(id="V", qty="x")]),
                     dict(items=[dict(id="ZZZ", qty=1)]), dict(items=self.items, day="not-a-date")):
            r = self.c.post("/api/optimize", json=dict(mode="day", **body))
            self.assertEqual(r.status_code, 400, body)
            self.assertFalse(r.json["ok"])


if __name__ == "__main__":
    unittest.main()
