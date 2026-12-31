"""Make the shelf-check sheet for a Kadawatha visit (Stream B of the research).

    python scripts/make_shelf_sheet.py --round 1 --visit-date 2027-01-05

Picks 7 basket items per store (21 store/item pairs, spread over different categories, mostly packaged
goods plus 2 fresh items) from the latest cost table, and writes an Excel sheet with the ONLINE price of
the exact product already filled in. At the shop you find the same product, write the shelf price, and the
sheet works out whether online and shelf prices agree (target: at least 90% agree).

Re-run it the day before each visit so the online prices are fresh (after rebuilding the cost table with
scripts/build_cost_table.py). The same items are chosen every time for the same --seed, so rounds 1-3
can be compared.
"""
import argparse
import csv
import random
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
STORES = ("keells", "cargills", "arpico")
PRODUCE = ("vegetables", "fruits")
PER_STORE = 7
FRESH_PER_STORE = 2
FONT = "Arial"


def pick_items(rows, store, k, seed):
    """Deterministic spread of items for one store: FRESH_PER_STORE fresh + the rest packaged, one per category."""
    rnd = random.Random(f"{seed}-{store}")
    mine = [r for r in rows if r["store"] == store and not r["flag"]]
    by_cat = {}
    for r in mine:
        by_cat.setdefault(r["category"], []).append(r)
    chosen = []
    fresh_cats = [c for c in PRODUCE if c in by_cat]
    fresh_pool = [r for c in fresh_cats for r in by_cat[c]]
    rnd.shuffle(fresh_pool)
    used_cats = set()
    for r in fresh_pool:
        if len([x for x in chosen if x["category"] in PRODUCE]) >= FRESH_PER_STORE:
            break
        chosen.append(r)
    other = sorted(c for c in by_cat if c not in PRODUCE)
    rnd.shuffle(other)
    for c in other:
        if len(chosen) >= k:
            break
        chosen.append(rnd.choice(sorted(by_cat[c], key=lambda r: r["basket_id"])))
    return chosen


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--visit-date", default="")
    ap.add_argument("--date", default=None, help="date of the online prices (default: latest in the cost table)")
    ap.add_argument("--seed", default="shelf-check")
    ap.add_argument("--cost-table", default=str(ROOT / "data" / "cost_table.csv"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    with open(a.cost_table, newline="", encoding="utf-8") as f:
        allrows = list(csv.DictReader(f))
    date = a.date or max(r["scrape_date"] for r in allrows)
    rows = [r for r in allrows if r["scrape_date"] == date]
    if not rows:
        sys.exit(f"No rows for {date}")

    picks = []
    for s in STORES:
        picks += pick_items(rows, s, PER_STORE, a.seed)
    n = len(picks)

    wb = Workbook()
    ws = wb.active
    ws.title = "Read me"
    thin = Side(style="thin", color="BBBBBB")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    f_norm = Font(name=FONT, size=10)
    f_bold = Font(name=FONT, size=10, bold=True)
    f_head = Font(name=FONT, size=10, bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="305496")
    input_fill = PatternFill("solid", fgColor="FFFF99")
    calc_fill = PatternFill("solid", fgColor="F2F2F2")

    lines = [
        (f"Shelf check - round {a.round}", Font(name=FONT, size=14, bold=True)),
        (f"Online prices are from {date}. Use the 'Check list' sheet.", f_norm),
        ("", f_norm),
        ("What to do at the shop", f_bold),
        ("1. Fill the visit date and price tolerance below (yellow cells).", f_norm),
        ("2. In 'Check list', go store by store. Find the product named in column D (same brand and pack size).", f_norm),
        ("3. Write the price on the shelf in column F (the normal price, not a card or member price).", f_norm),
        ("4. In column G choose: Same product / Different pack or product / Not on shelf.", f_norm),
        ("   If the shop only has a different pack or brand, choose 'Different pack or product' and leave F empty (or write its name in column H).", f_norm),
        ("5. Columns I and J work themselves out. The result is on the 'Summary' sheet.", f_norm),
        ("", f_norm),
        ("What counts as agreement", f_bold),
        ("Online and shelf price agree when the difference is within the tolerance (Summary sheet, default 5%).", f_norm),
        ("Agreement % = rows that agree / rows where the same product was found. The research target is 90% or more.", f_norm),
        ("Online price in column E is the price of that exact product pack, as scraped on the date above.", f_norm),
    ]
    for i, (t, ft) in enumerate(lines, 1):
        ws.cell(row=i, column=1, value=t).font = ft
    ws.column_dimensions["A"].width = 120

    cl = wb.create_sheet("Check list")
    heads = ["#", "Store", "Basket item", "Online product to find", "Online price Rs (pack)",
             "Shelf price Rs", "What did you find?", "Shelf product (if different)",
             "Difference %", "Agrees?"]
    for c, h in enumerate(heads, 1):
        x = cl.cell(row=1, column=c, value=h)
        x.font, x.fill, x.border = f_head, head_fill, box
        x.alignment = Alignment(wrap_text=True, vertical="center")
    for i, r in enumerate(picks, 1):
        ratio = float(r["pack_size_ratio"] or 1) or 1.0
        pack_price = round(float(r["price_per_basket_pack"]) / ratio, 2)
        row = i + 1
        vals = [i, r["store"].capitalize(), f"{r['item']} ({r['pack_size']})", r["product"], pack_price]
        for c, v in enumerate(vals, 1):
            x = cl.cell(row=row, column=c, value=v)
            x.font, x.border = f_norm, box
        cl.cell(row=row, column=5).number_format = "#,##0.00"
        for c in (6, 7, 8):
            x = cl.cell(row=row, column=c)
            x.fill, x.font, x.border = input_fill, f_norm, box
        cl.cell(row=row, column=6).number_format = "#,##0.00"
        k = cl.cell(row=row, column=9, value=f'=IF(AND(G{row}="Same product",ISNUMBER(F{row})),(F{row}-E{row})/E{row},"")')
        k.number_format = "0.0%"
        j = cl.cell(row=row, column=10,
                    value=f'=IF(I{row}="","",IF(ABS(I{row})<=Summary!$B$4,"Yes","No"))')
        for x in (k, j):
            x.font, x.fill, x.border = f_norm, calc_fill, box
    last = n + 1
    dv = DataValidation(type="list", formula1='"Same product,Different pack or product,Not on shelf"', allow_blank=True)
    cl.add_data_validation(dv)
    dv.add(f"G2:G{last}")
    cl.conditional_formatting.add(f"J2:J{last}", FormulaRule(formula=[f'J2="No"'], fill=PatternFill("solid", bgColor="F8CBAD")))
    cl.conditional_formatting.add(f"J2:J{last}", FormulaRule(formula=[f'J2="Yes"'], fill=PatternFill("solid", bgColor="C6E0B4")))
    for c, w in zip("ABCDEFGHIJ", (4, 11, 30, 44, 14, 13, 24, 30, 12, 10)):
        cl.column_dimensions[c].width = w
    cl.row_dimensions[1].height = 32
    cl.freeze_panes = "C2"

    sm = wb.create_sheet("Summary")
    rng = lambda col: f"'Check list'!{col}2:{col}{last}"
    data = [
        ("Shelf check summary", None, None),
        ("Visit date", a.visit_date, "input"),
        ("Online prices from", date, None),
        ("Price tolerance (agree if within)", 0.05, "tol"),
        ("", None, None),
        ("Items on the list", f"=COUNTA({rng('C')})", None),
        ("Same product found", f'=COUNTIF({rng("G")},"Same product")', None),
        ("Different pack or product", f'=COUNTIF({rng("G")},"Different pack or product")', None),
        ("Not on shelf", f'=COUNTIF({rng("G")},"Not on shelf")', None),
        ("Prices agreeing", f'=COUNTIF({rng("J")},"Yes")', None),
        ("Prices not agreeing", f'=COUNTIF({rng("J")},"No")', None),
        ("AGREEMENT % (target 90% or more)", '=IF(B7=0,"fill the sheet first",B10/B7)', "pct"),
        ("Target met?", '=IF(ISNUMBER(B12),IF(B12>=0.9,"Yes","No"),"")', None),
        ("Average difference (shelf vs online)", f'=IF(B7=0,"",AVERAGE({rng("I")}))', "pct1"),
    ]
    for i, (lab, val, kind) in enumerate(data, 1):
        a1 = sm.cell(row=i, column=1, value=lab)
        a1.font = f_bold if i == 1 or "AGREEMENT" in lab else f_norm
        if val is not None:
            b = sm.cell(row=i, column=2, value=val)
            b.font = f_bold if "AGREEMENT" in lab else f_norm
            if kind in ("input", "tol"):
                b.fill = input_fill
            if kind in ("tol", "pct"):
                b.number_format = "0.0%"
            if kind == "pct1":
                b.number_format = "0.0%"
    sm["A1"].font = Font(name=FONT, size=14, bold=True)
    sm.column_dimensions["A"].width = 40
    sm.column_dimensions["B"].width = 20

    wb.move_sheet("Summary", offset=-1)
    out = Path(a.out or ROOT / "data" / f"shelf_check_round{a.round}.xlsx")
    wb.save(out)
    print(f"{n} store/item pairs for the shelf check ({date} prices) -> {out}")
    for s in STORES:
        print(f"  {s}: " + ", ".join(r["item"] for r in picks if r["store"] == s))


if __name__ == "__main__":
    main()
