"""Checks for the RQ1 promotion analysis.   python -m unittest tests.test_promotions -v"""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import promotions as P  # noqa: E402

ITEM = dict(basket_id="B1", item="Soap", category="personal_care", pack_size="100g", monthly_qty=2.0, must_contain=["soap"],
            must_not_contain=["dish"], must_contain_any=[], name_regex="", unsized_ok=False)


def raw(rows):
    cols = ["scrape_date", "store", "source_stream", "category", "item_name", "price", "mrp"]
    return pd.DataFrame(rows, columns=cols).assign(unit=None, uom=None)


class Promotions(unittest.TestCase):
    def setUp(self):
        self.d = P.product_days(raw([
            ["2026-12-01", "keells", "basket", "B1", "A Soap 100g", 80.0, 100.0],     # 20% off
            ["2026-12-01", "keells", "basket", "B1", "B Soap 100g", 90.0, None],      # no regular price shown
            ["2026-12-01", "keells", "basket", "B1", "C Soap 50g", 60.0, 0.0],        # MRP 0 = no promotion
            ["2026-12-01", "keells", "basket", "B1", "Dish Soap 100g", 10.0, 20.0],   # not the basket item
            ["2026-12-01", "keells", "basket", "B1", "D Soap 5kg", 10.0, 20.0],       # pack size not comparable
        ]), [ITEM])

    def test_only_comparable_products_and_real_discounts(self):
        self.assertEqual(sorted(self.d.item_name), ["A Soap 100g", "B Soap 100g", "C Soap 50g"])
        self.assertEqual(list(self.d[self.d.promo].item_name), ["A Soap 100g"])
        self.assertAlmostEqual(self.d.depth.max(), 0.20)

    def test_basket_effect_rechooses_the_cheapest(self):
        # with promo: A at 80 ; without: B at 90 (not A at 100)  -> 1 - 80/90
        self.assertAlmostEqual(P.basket_effect(self.d).saving_pct.iloc[0], (1 - 80 / 90) * 100)

    def test_items_seen_on_few_days_are_dropped(self):
        rows = [[f"2026-12-{i:02d}", "keells", "basket", "B1", "A Soap 100g", 90.0, None] for i in range(1, 11)]
        rows += [["2026-12-01", "arpico", "basket", "B1", "Z Soap 100g", 50.0, 100.0]]
        sh = P.item_shares(P.product_days(raw(rows), [ITEM]))
        self.assertEqual(list(sh.store), ["keells"])

    def test_bundles(self):
        self.assertEqual(P.bundle_kind("Dettol Soap 100G Buy2 Get 1 Free Las"), "buy N get M free")
        self.assertEqual(P.bundle_kind("Kohomba Soap 90G Buy 2 Save Rs 30"), "multi-buy saving")
        self.assertEqual(P.bundle_kind("Goldi Chicken Sausages 1Kg + 500G Free"), "free gift / extra pack")
        self.assertIsNone(P.bundle_kind("Freelan Chilli Powder"))
        self.assertIsNone(P.bundle_kind("Mentos Sugar Free Gum"))


if __name__ == "__main__":
    unittest.main()
