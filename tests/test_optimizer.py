"""Checks for the optimiser: hand-solved cases and a brute-force comparison.

    python -m unittest tests.test_optimizer -v
"""
import datetime as dt
import itertools
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import optimizer as O  # noqa: E402

D = dt.date


def offer(oid="O1", bank="peoples", store="keells", pct=25, applies=("vegetables",), min_bill=0.0,
          max_disc=None, weekdays=(), only=(), excl=(), vfrom=None, vto=None):
    return dict(offer_id=oid, bank=bank, bank_name=bank, store=store, pct=pct / 100.0,
                applies_to={a.lower() for a in applies}, min_bill=min_bill, max_disc=max_disc,
                weekdays=set(weekdays), only_dates=set(only), excluded=set(excl),
                valid_from=vfrom, valid_to=vto, verified=True)


def item(i, cat, qty=1.0):
    return dict(id=i, name=i, category=cat, qty=qty)


# Hand-solved toy basket: veg (A=1000, B=900), rice (A=500, B=450); store A = keells, B = cargills
ITEMS = [item("V", "vegetables"), item("R", "rice_cereals")]
PRICE = {("keells", "V"): 1000, ("cargills", "V"): 900, ("keells", "R"): 500, ("cargills", "R"): 450}
WEEK = [D(2026, 12, d) for d in range(1, 8)]                 # Tue 1 Dec ... Mon 7 Dec


class HandSolved(unittest.TestCase):
    def total(self, offers, days=WEEK, **kw):
        return O.solve(ITEMS, PRICE, offers, days, **kw)["total"]

    def test_no_offers_all_cheapest(self):
        self.assertAlmostEqual(self.total([]), 1350)          # everything at cargills

    def test_offer_makes_expensive_store_win(self):
        # options: all keells 1500-250=1250 ; all cargills 1350 ; veg@keells + rice@cargills 1000-250+450=1200
        # (best: a split, keells bill is only the veg) ; veg@cargills + rice@keells 1400.  Valid on Monday 7 Dec.
        r = O.solve(ITEMS, PRICE, [offer(weekdays=[0])], WEEK)
        self.assertAlmostEqual(r["total"], 1200)
        self.assertEqual(r["assign"], {"V": "keells", "R": "cargills"})
        self.assertEqual(r["stores"]["keells"]["day"], D(2026, 12, 7))
        self.assertEqual(r["stores"]["keells"]["offer"], "O1")

    def test_min_bill_counts_whole_bill(self):
        # min 1500: split bill at keells is 1000 (no discount) = 1450 ; all keells 1500-250 = 1250 ; all cargills 1350
        self.assertAlmostEqual(self.total([offer(weekdays=[0], min_bill=1500)]), 1250)
        # min 1600: even all-keells (1500) does not reach it -> best is all cargills
        self.assertAlmostEqual(self.total([offer(weekdays=[0], min_bill=1600)]), 1350)

    def test_cap(self):
        self.assertAlmostEqual(self.total([offer(weekdays=[0], max_disc=100)]), 1350)    # split 1000-100+450 = 1350
        self.assertAlmostEqual(self.total([offer(weekdays=[0], max_disc=200)]), 1250)    # split 1000-200+450 = 1250

    def test_offer_not_valid_in_window(self):
        self.assertAlmostEqual(self.total([offer(weekdays=[0])], days=WEEK[:-1]), 1350)  # no Monday in window

    def test_card_not_held_is_ignored(self):
        self.assertAlmostEqual(self.total([offer(weekdays=[0])], cards=["hnb"]), 1350)
        self.assertAlmostEqual(self.total([offer(weekdays=[0])], cards=["People's Bank"]), 1200)

    def test_only_one_offer_per_visit(self):
        two = [offer("O1", weekdays=[0], pct=25, min_bill=1500),
               offer("O2", bank="hnb", weekdays=[0], pct=10, applies=("ALL",), min_bill=1500)]
        # all at keells (bill 1500): O1 saves 250, O2 would save 150 ; stacking (1100) is not allowed -> 1250
        self.assertAlmostEqual(self.total(two), 1250)

    def test_visit_cost_prefers_one_store(self):
        # split would be keells veg? no: cheapest is all cargills already; make rice cheaper at keells
        price = dict(PRICE)
        price[("keells", "R")] = 400
        split = O.solve(ITEMS, price, [], WEEK)["total"]
        self.assertAlmostEqual(split, 900 + 400)
        r = O.solve(ITEMS, price, [], WEEK, visit_cost=200)       # splitting costs 2 visits = 400 extra
        self.assertAlmostEqual(r["total"], 1350 + 200)            # all at cargills: 900+450 + 1 visit
        r = O.solve(ITEMS, price, [], WEEK, max_stores=1)
        self.assertAlmostEqual(r["total"], 1350)

    def test_item_sold_at_one_store_only(self):
        price = {k: v for k, v in PRICE.items() if k != ("cargills", "R")}
        self.assertAlmostEqual(O.solve(ITEMS, price, [], WEEK)["total"], 900 + 500)

    def test_offer_date_rules(self):
        o = offer(weekdays=[1], excl=[D(2026, 12, 15)], vto=D(2026, 12, 29))
        self.assertTrue(O.offer_valid_on(o, D(2026, 12, 8)))        # Tuesday
        self.assertFalse(O.offer_valid_on(o, D(2026, 12, 15)))      # excluded Tuesday
        self.assertFalse(O.offer_valid_on(o, D(2026, 12, 9)))       # Wednesday
        self.assertFalse(O.offer_valid_on(o, D(2027, 1, 5)))        # after valid_to
        o2 = offer(only=[D(2026, 12, 7), D(2026, 12, 28)], weekdays=[0])
        self.assertTrue(O.offer_valid_on(o2, D(2026, 12, 28)))
        self.assertFalse(O.offer_valid_on(o2, D(2026, 12, 14)))

    def test_baselines_toy(self):
        b = O.baselines(ITEMS, PRICE, [], WEEK)
        self.assertAlmostEqual(b["B1 average_store"], (1000 + 900) / 2 + (500 + 450) / 2)
        self.assertAlmostEqual(b["B2 best_single_store"], 1350)
        self.assertAlmostEqual(b["B3 greedy_item"], 1350)


class CardRecommendation(unittest.TestCase):
    OFFERS = [offer("O1", bank="peoples", store="keells", pct=25, weekdays=[0]),
              offer("O2", bank="hnb", store="cargills", pct=10, applies=("ALL",), weekdays=[0])]

    def test_ranking_hand_solved(self):
        # none 1350 ; peoples (veg@keells -250, rice@cargills) 1200 ; hnb (all cargills 1350-135) 1215 ;
        # both (veg@keells -250 + rice@cargills 450-45) 1155
        r = O.recommend_cards(ITEMS, PRICE, self.OFFERS, WEEK)
        got = {tuple(x["keys"]): round(x["total"], 6) for x in r}
        self.assertEqual(got, {(): 1350, ("peoples",): 1200, ("hnb",): 1215, ("hnb", "peoples"): 1155})
        self.assertEqual(r[0]["keys"], ["hnb", "peoples"])           # cheapest overall
        singles = [x for x in r if len(x["keys"]) == 1]
        self.assertEqual(min(singles, key=lambda x: x["total"])["keys"], ["peoples"])
        self.assertAlmostEqual(r[0]["saving"], 195)
        for x in r:                                                   # no empty store visits in any plan
            self.assertTrue(all(d["n_items"] > 0 for d in x["plan"]["stores"].values()))

    def test_redundant_combinations_hidden(self):
        # hnb offer only at cargills on Monday, but with only the peoples offer present hnb adds nothing
        r = O.recommend_cards(ITEMS, PRICE, self.OFFERS[:1] + [offer("O3", bank="hnb", store="arpico", weekdays=[0])], WEEK)
        self.assertEqual(sorted(tuple(x["keys"]) for x in r), [(), ("peoples",)])

    def test_select_items(self):
        chosen, missing = O.select_items(ITEMS, {"v": 3.0, "rice_cereals_x": None, "r": None})
        self.assertEqual([(c["id"], c["qty"]) for c in chosen], [("V", 3.0), ("R", 1.0)])
        self.assertEqual(missing, ["rice_cereals_x"])


class LoadPrices(unittest.TestCase):
    def test_as_of_takes_latest_and_skips_outliers(self):
        import tempfile, os
        head = "scrape_date,store,basket_id,item,category,pack_size,monthly_qty,product,pack_size_ratio,price_per_basket_pack,item_median,flag\n"
        rows = ["2026-12-20,keells,B1,Rice,rice_cereals,5kg,1,x,1,1000,1000,",
                "2026-12-28,keells,B1,Rice,rice_cereals,5kg,1,x,1,1100,1000,",
                "2026-12-29,keells,B1,Rice,rice_cereals,5kg,1,x,1,300,1000,outlier",   # glitch: ignored
                "2026-12-10,cargills,B1,Rice,rice_cereals,5kg,1,x,1,900,1000,",         # older than 7 days: ignored
                "2026-12-27,arpico,B1,Rice,rice_cereals,5kg,1,x,1,1200,1000,"]
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
            f.write(head + "\n".join(rows) + "\n")
        try:
            items, price, dropped, newest = O.load_prices(f.name, as_of=D(2026, 12, 29))
            self.assertEqual(price, {("keells", "B1"): 1100.0, ("arpico", "B1"): 1200.0})
            self.assertEqual(newest, "2026-12-28")
            _, mprice, _, _ = O.load_prices(f.name, month="2026-12")                     # month mode = median
            self.assertAlmostEqual(mprice[("keells", "B1")], 1050.0)
        finally:
            os.unlink(f.name)


class BruteForce(unittest.TestCase):
    """Random small cases: the ILP must equal full enumeration of every assignment, day and offer."""

    def brute(self, items, price, offers, days, visit_cost, max_stores):
        stores = [s for s in O.STORES if any((s, it["id"]) in price for it in items)]
        opts = [[s for s in stores if (s, it["id"]) in price] for it in items]
        best = float("inf")
        for combo in itertools.product(*opts):
            used = set(combo)
            if max_stores and len(used) > max_stores:
                continue
            total = 0.0
            for s in used:
                mine = [it for it, c in zip(items, combo) if c == s]
                spend = sum(price[(s, it["id"])] * it["qty"] for it in mine)
                bestd = 0.0
                for d in days:
                    for o in offers:
                        if o["store"] != s or not O.offer_valid_on(o, d) or spend < o["min_bill"]:
                            continue
                        elig = sum(price[(s, it["id"])] * it["qty"] for it in mine if O.offer_covers(o, it))
                        disc = o["pct"] * elig
                        if o["max_disc"] is not None:
                            disc = min(disc, o["max_disc"])
                        bestd = max(bestd, disc)
                total += spend - bestd + visit_cost
            best = min(best, total)
        return best

    def test_random(self):
        rnd = random.Random(7)
        cats = ["vegetables", "dairy", "rice_cereals"]
        days = [D(2026, 12, d) for d in range(1, 15)]
        for trial in range(40):
            n = rnd.randint(3, 7)
            items = [item(f"B{i}", rnd.choice(cats), rnd.choice([1, 2, 3])) for i in range(n)]
            price = {}
            for it in items:
                for s in O.STORES:
                    if rnd.random() < 0.8:
                        price[(s, it["id"])] = rnd.randint(100, 1500)
                if not any((s, it["id"]) in price for s in O.STORES):
                    price[("keells", it["id"])] = rnd.randint(100, 1500)
            offers = []
            for k in range(rnd.randint(0, 4)):
                offers.append(offer(f"O{k}", bank=rnd.choice(["peoples", "hnb"]), store=rnd.choice(list(O.STORES)),
                                    pct=rnd.choice([10, 20, 25]), applies=rnd.choice([("vegetables",), ("dairy", "vegetables"), ("ALL",)]),
                                    min_bill=rnd.choice([0, 1000, 3000]), max_disc=rnd.choice([None, 150, 500]),
                                    weekdays=rnd.sample(range(7), rnd.randint(1, 3))))
            vc = rnd.choice([0, 0, 50, 300])
            ms = rnd.choice([None, None, 2])
            r = O.solve(items, price, offers, days, visit_cost=vc, max_stores=ms)
            ref = self.brute(items, price, offers, days, vc, ms)
            self.assertEqual(r["status"], "Optimal")
            self.assertAlmostEqual(r["total"], ref, places=4, msg=f"trial {trial}")
            # the plan the solver reports must also cost what it says when re-evaluated independently
            again, _ = O.plan_cost(r["assign"], price, items, offers, days, vc)
            self.assertAlmostEqual(r["total"], again, places=4, msg=f"re-evaluation, trial {trial}")


if __name__ == "__main__":
    unittest.main()
