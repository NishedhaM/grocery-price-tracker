"""One-off: shrink db/grocery_prices.db below GitHub's 100 MB file limit.

Run from the project folder:   python scripts/shrink_db.py

- Makes a full backup first (one folder above the project, so it is never committed).
- Clears raw_json on every row EXCEPT old Keells rows whose uom/promo fields
  exist only inside raw_json (scripts/build_ilp_dataset.py still needs those)
  and the June-July 2026 rows imported from spreadsheets (their extra columns live there).
- VACUUMs the file so the space is really released, then runs an integrity check.
"""
import os
import shutil
import sqlite3
import sys

DB = os.path.join("db", "grocery_prices.db")
BACKUP = os.path.join("..", "grocery_prices_backup_before_shrink.db")

if not os.path.exists(DB):
    sys.exit(f"{DB} not found - run this from the project folder")

before = os.path.getsize(DB)
if not os.path.exists(BACKUP):
    shutil.copy2(DB, BACKUP)
    print(f"Backup written: {os.path.abspath(BACKUP)}")

conn = sqlite3.connect(DB)
conn.execute("UPDATE price_snapshots SET raw_json = NULL "
             "WHERE NOT (store = 'keells' AND uom IS NULL) "
             "AND (raw_json IS NULL OR raw_json NOT LIKE '%_imported_from%')")
conn.commit()
conn.execute("VACUUM")
ok = conn.execute("PRAGMA integrity_check").fetchall()
conn.close()

after = os.path.getsize(DB)
print(f"Size: {before/1e6:.1f} MB -> {after/1e6:.1f} MB   integrity_check: {ok}")
