"""Rebuild a full SQLite database from the daily files in data/daily.

    python scripts/import_daily.py --db db/grocery_prices_rebuilt.db

Safe to run on an existing database: a row that is already there (identical in
every column) is skipped, so running it twice adds nothing.
"""
import argparse
import csv
import gzip
import io
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_daily import NULL, TABLES  # noqa: E402

def read_rows(path):
    with gzip.open(path, "rb") as f:
        reader = csv.reader(io.StringIO(f.read().decode("utf-8"), newline=""))
        header = next(reader)
        for row in reader:
            yield header, [None if v == NULL else v for v in row]


def import_file(conn, table, path):
    """Add the rows of one file. Returns the number of rows added.

    A day that is not in the database yet is inserted exactly as exported
    (re-runs of a day can legitimately leave several rows with the same name
    and NULL sku, so nothing is merged). A day that is already there is only
    topped up: a row is skipped when an identical row (every column) exists.
    """
    header, rows = None, []
    for header, row in read_rows(path):
        rows.append(row)
    if not rows:
        return 0
    cols = ", ".join(header)
    insert = f"INSERT INTO {table} ({cols}) VALUES ({', '.join('?' * len(header))})"
    day_col = {"price_snapshots": "scrape_date", "credit_card_promos": "logged_date",
               "run_log": "substr(run_at, 1, 10)"}[table]
    day = path.name[:10]
    if conn.execute(f"SELECT 1 FROM {table} WHERE {day_col} = ? LIMIT 1", (day,)).fetchone() is None:
        conn.executemany(insert, rows)
        return len(rows)
    same = " AND ".join(f"{c} IS ?" for c in header)
    exists = f"SELECT 1 FROM {table} WHERE {day_col} = ? AND {same} LIMIT 1"
    added = 0
    for row in rows:
        if conn.execute(exists, [day, *row]).fetchone() is None:
            conn.execute(insert, row)
            added += 1
    return added


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", required=True)
    ap.add_argument("--dir", default=str(ROOT / "data" / "daily"))
    args = ap.parse_args()
    conn = sqlite3.connect(args.db)
    conn.executescript((ROOT / "db" / "schema.sql").read_text(encoding="utf-8"))
    totals = {t: 0 for t in TABLES}
    files = sorted(Path(args.dir).glob("*.csv.gz"))
    for path in files:
        table = path.name[len("0000-00-00_"):-len(".csv.gz")]
        if table in TABLES:
            totals[table] += import_file(conn, table, path)
    conn.commit()
    print(f"read {len(files)} files; rows added: {totals}")
    print("integrity_check:", conn.execute("PRAGMA integrity_check").fetchone()[0])


if __name__ == "__main__":
    main()
