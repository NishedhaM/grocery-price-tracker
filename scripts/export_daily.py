"""Write the database's rows to small compressed files, one set per day.

    python scripts/export_daily.py --db <database> --all        # every day in the database
    python scripts/export_daily.py --db <database> 2026-12-24   # one day (or several)

Files go to data/daily/<date>_<table>.csv.gz. Together they hold the complete
dataset, so the live database can stay on the owner's PC while GitHub keeps
the data (about 0.1-0.2 MB per day). scripts/import_daily.py rebuilds a full
database from them.

File format: UTF-8 CSV inside gzip, header row = column names (the id column is
not exported), a NULL is written as \\N (an empty cell is an empty string).
The gzip header carries no timestamp and rows are sorted, so a day that did not
change produces a byte-identical file and git sees no change.
"""
import argparse
import csv
import gzip
import io
import sqlite3
import sys
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "daily"
NULL = r"\N"

# table -> (SQL expression giving the day a row belongs to, columns the rows are sorted by)
TABLES = {
    "price_snapshots": ("scrape_date",
                        ["scrape_date", "store", "source_stream", "category", "item_name", "sku", "scraped_at"]),
    "credit_card_promos": ("logged_date", ["logged_date", "bank", "merchant", "title"]),
    "run_log": ("substr(run_at, 1, 10)", ["run_at", "store", "status"]),
}


def columns_of(conn, table):
    return [r[1] for r in conn.execute(f"PRAGMA table_info({table})") if r[1] != "id"]


def days_in(conn):
    days = set()
    for table, (expr, _) in TABLES.items():
        days.update(r[0] for r in conn.execute(f"SELECT DISTINCT {expr} FROM {table}") if r[0])
    return sorted(days)


def export_day(conn, day, out_dir=OUT_DIR):
    """Write the files for one day; returns the number of rows written."""
    out_dir.mkdir(parents=True, exist_ok=True)
    total = 0
    for table, (expr, order) in TABLES.items():
        cols = columns_of(conn, table)
        rows = conn.execute(f"SELECT {', '.join(cols)} FROM {table} WHERE {expr} = ? "
                            f"ORDER BY {', '.join(order)}", (day,)).fetchall()
        path = out_dir / f"{day}_{table}.csv.gz"
        if not rows:
            path.unlink(missing_ok=True)
            continue
        buf = io.StringIO(newline="")
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerow(cols)
        for row in rows:
            writer.writerow([NULL if v is None else v for v in row])
        with open(path, "wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as gz:
                gz.write(buf.getvalue().encode("utf-8"))
        total += len(rows)
    return total


def export_missing(conn, out_dir=OUT_DIR, always_last=2):
    """Export every day that has no file yet, plus the newest days again (a day
    can be run twice, which adds rows to it). Returns the days written."""
    days = days_in(conn)
    todo = [d for d in days if not (out_dir / f"{d}_price_snapshots.csv.gz").exists()
            and not (out_dir / f"{d}_credit_card_promos.csv.gz").exists()]
    todo = sorted(set(todo) | set(days[-always_last:]))
    for d in todo:
        export_day(conn, d, out_dir)
    return todo


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", required=True)
    ap.add_argument("--out", default=str(OUT_DIR))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("days", nargs="*")
    args = ap.parse_args()
    conn = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    out = Path(args.out)
    days = days_in(conn) if args.all else args.days
    if not days:
        sys.exit("give --all or at least one date (YYYY-MM-DD)")
    n = 0
    for d in days:
        n += export_day(conn, d, out)
    print(f"exported {n} rows for {len(days)} day(s) to {out}")


if __name__ == "__main__":
    main()
