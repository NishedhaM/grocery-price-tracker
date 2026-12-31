"""Checks for the simulation module.

    python -m unittest tests.test_simulation -v
"""
import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import optimizer as O  # noqa: E402
from src import simulation as S  # noqa: E402
from tests.test_optimizer import ITEMS, PRICE, WEEK, item, offer  # noqa: E402

D = dt.date


class Pieces(unittest.TestCase):
    def test_weeks_cover_range_monday_to_sunday(self):
        w = S.week_ranges(D(2026, 11, 9), D(2026, 11, 25))
        self.assertEqual(w[0], (D(2026, 11, 9), D(2026, 11, 15)))
        self.assertEqual(len(w), 3)
        self.assertTrue(all(m.weekday() == 0 for m, _ in w))
        # a start in mid-week is moved back to its Monday
        self.assertEqual(S.week_ranges(D(2026, 11, 11), D(2026, 11, 11))[0][0], D(2026, 11, 9))

    def test_household_scaling(self):
        b = S.household_basket([item("A", "rice_cereals", 4)], 2)
        self.assertAlmostEqual(b[0]["qty"], 2.0)
        b = S.household_basket([item("A", "rice_cereals", 4)], 6)
        self.assertAlmostEqual(b[0]["qty"], 6.0)

    def test_portfolios_are_all_subsets_of_size_1_to_3(self):
        p = S.portfolios(["a", "b", "c"])
        self.assertEqual(len(p), 3 + 3 + 1)
        self.assertIn(("a", "b", "c"), p)
        self.assertEqual(len(S.portfolios(["a", "b"])), 3)      # only 2 banks -> no 3-card portfolio


class Baseline2(unittest.TestCase):
    # toy: V keells 1000 / cargills 900 ; R keells 500 / cargills 450.  Monday offer at keells 25% veg
    def test_single_store_with_card_hand_solved(self):
        o = [offer(weekdays=[0])]
        # main store keells: spend 1500 - 250 = 1250 ; main cargills: 1350 (no offer there)  -> 1250
        self.assertAlmostEqual(S.single_store_best_card(ITEMS, PRICE, o, WEEK, ["peoples"]), 1250)

    def test_card_not_held_gives_cash_single_store(self):
        o = [offer(weekdays=[0])]
        self.assertAlmostEqual(S.single_store_best_card(ITEMS, PRICE, o, WEEK, ["hnb"]), 1350)

    def test_missing_item_is_bought_elsewhere_in_cash(self):
        price = dict(PRICE)
        del price[("keells", "R")]                       # keells does not stock rice
        o = [offer(weekdays=[0])]
        # main keells: V 1000 - 250 + rice at cargills 450 = 1200 ; main cargills: 1350
        self.assertAlmostEqual(S.single_store_best_card(ITEMS, price, o, WEEK, ["peoples"]), 1200)


class Ordering(unittest.TestCase):
    """The four baselines must obey  B4 <= B3 <= B1  and  B4 <= B2 <= B1."""

    def fake_loader(self, path, as_of=None, **kw):
        return ITEMS, PRICE, [], as_of.isoformat()      # the real loader returns an ISO date string

    def test_toy_run_ordering(self):
        offers = [offer("O1", bank="peoples", weekdays=[0]), offer("O2", bank="hnb", store="cargills", pct=10,
                                                                     applies=("all",), weekdays=[2])]
        rows = S.run("unused", offers, self.fake_loader, [2, 4], D(2026, 12, 1), D(2026, 12, 14))
        self.assertTrue(rows)
        for r in rows:
            b1, b2, b3, b4 = (r["baseline1_single_cash"], r["baseline2_single_card"],
                              r["baseline3_optimised_cash"], r["baseline4_full_model"])
            self.assertLessEqual(b4, b3 + 1e-6)
            self.assertLessEqual(b3, b1 + 1e-6)
            self.assertLessEqual(b4, b2 + 1e-6)
            self.assertLessEqual(b2, b1 + 1e-6)
            self.assertAlmostEqual(r["card_value"], b3 - b4)

    def test_more_cards_never_cost_more(self):
        offers = [offer("O1", bank="peoples", weekdays=[0]), offer("O2", bank="hnb", store="cargills", pct=10,
                                                                     applies=("all",), weekdays=[2])]
        rows = S.run("unused", offers, self.fake_loader, [4], D(2026, 12, 1), D(2026, 12, 7))
        one = {r["portfolio"]: r["baseline4_full_model"] for r in rows if r["n_cards"] == 1}
        both = next(r["baseline4_full_model"] for r in rows if r["n_cards"] == 2)
        self.assertLessEqual(both, min(one.values()) + 1e-6)

    def test_week_without_fresh_prices_is_skipped(self):
        def stale(path, as_of=None, **kw):
            return ITEMS, PRICE, [], "2026-11-30"           # newest price is older than the week asked for
        skipped = []
        rows = S.run("unused", [offer("O1", weekdays=[0])], stale, [4], D(2026, 12, 7), D(2026, 12, 13), skipped=skipped)
        self.assertEqual(rows, [])
        self.assertEqual(skipped, [("2026-12-07", "2026-11-30")])

    def test_summarise(self):
        rows = [dict(g="a", saving_vs_b1_pct=10.0, card_value_pct=2.0, baseline1_single_cash=100, baseline2_single_card=95,
                     baseline3_optimised_cash=92, baseline4_full_model=90, saving_vs_b1=10),
                dict(g="a", saving_vs_b1_pct=20.0, card_value_pct=4.0, baseline1_single_cash=100, baseline2_single_card=95,
                     baseline3_optimised_cash=82, baseline4_full_model=80, saving_vs_b1=20)]
        s = S.summarise(rows, ["g"])[0]
        self.assertAlmostEqual(s["saving_pct_mean"], 15.0)
        self.assertEqual((s["saving_pct_min"], s["saving_pct_max"], s["n"]), (10.0, 20.0, 2))


class Coverage(unittest.TestCase):
    def test_week_with_one_thin_store_is_flagged(self):
        import csv as _csv
        import os
        import tempfile
        rows = []
        for day, n_cargills in (("2026-12-01", 8), ("2026-12-08", 2)):
            for store, n in (("keells", 10), ("arpico", 9), ("cargills", n_cargills)):
                rows += [[day, store, f"B{i}", ""] for i in range(n)]
        rows += [["2026-12-08", "cargills", f"B{i}", "outlier"] for i in range(2, 8)]   # outliers do not count
        fd, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(fd, "w", newline="") as f:
            w = _csv.writer(f)
            w.writerow(["scrape_date", "store", "basket_id", "flag"])
            w.writerows(rows)
        try:
            bad = S.incomplete_weeks(path, D(2026, 12, 1), D(2026, 12, 13))
        finally:
            os.remove(path)
        self.assertEqual(list(bad), [D(2026, 12, 7)])
        self.assertEqual(bad[D(2026, 12, 7)]["cargills"], 2)


if __name__ == "__main__":
    unittest.main()


class SensitivityTests(unittest.TestCase):
    OFFERS = [offer("O1", weekdays=[0], max_disc=200, min_bill=800), offer("O2", bank="hnb", store="cargills", pct=10,
                                                                          applies=("all",), weekdays=[2], min_bill=500)]

    def test_scale_offers(self):
        s = S.scale_offers(self.OFFERS, rate=2.0, cap=0.5, min_bill=1.5)
        self.assertAlmostEqual(s[0]["pct"], 0.5)
        self.assertAlmostEqual(s[0]["max_disc"], 100)
        self.assertAlmostEqual(s[0]["min_bill"], 1200)
        self.assertIsNone(S.scale_offers([offer(max_disc=None)])[0]["max_disc"])
        self.assertAlmostEqual(self.OFFERS[0]["pct"], 0.25)              # the input is not modified

    def test_better_offers_never_cost_more(self):
        rows = S.sensitivity(ITEMS, PRICE, self.OFFERS, WEEK, ["peoples", "hnb"])
        for p, direction in (("rate", +1), ("cap", +1), ("min_bill", -1)):
            vals = [r["total"] for r in rows if r["parameter"] == p]
            if direction > 0:
                self.assertEqual(vals, sorted(vals, reverse=True), p)      # larger factor -> cost falls
            else:
                self.assertEqual(vals, sorted(vals), p)                    # larger minimum bill -> cost rises
        base = [r for r in rows if r["factor"] == 1.0]
        self.assertEqual(len({round(r["total"], 6) for r in base}), 1)    # factor 1 is the same for every parameter

    def test_benchmark_shape(self):
        rows = S.benchmark(ITEMS, PRICE, self.OFFERS, WEEK, item_counts=(2,), payment_options=(1, 2, 3), reps=2)
        self.assertEqual(len(rows), 6)
        self.assertTrue(all(r["status"] == "Optimal" and r["seconds"] >= 0 for r in rows))
        self.assertEqual(rows[0]["cards"], "cash only")
