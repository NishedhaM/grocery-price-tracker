"""CI helper: integrity-check db/grocery_prices.db, then commit and push it.

Replaces the bash steps that used to live in the workflow, so the same
step works on a Windows self-hosted runner as well as on Linux.

A run can crash mid-write and leave the database truncated or corrupted.
It is checked BEFORE committing: a corrupted file must never overwrite the
last good commit, so in that case it is restored with `git checkout`.
The commit runs even when a scraper failed, so the stores that did work
still get saved (run_daily.py reports a failing store with exit code 1).

If the push is rejected because someone else pushed to master while this
run was scraping (a second queued run, or a push from the owner's PC), the
newer database from origin is taken as the base and this run's rows are
merged into it, then the push is retried. Rows are matched on the tables'
natural keys, so merging the same run twice never creates duplicates.
"""
import datetime as dt
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

DB = "db/grocery_prices.db"
BRANCH = "master"
MAX_PUSH_ATTEMPTS = 4

# table -> columns that identify a row (NULLs compared with IS, so they match)
KEYS = {
    "price_snapshots": ["scrape_date", "store", "source_stream", "category", "item_name", "sku"],
    "credit_card_promos": ["logged_date", "bank", "merchant", "title"],
    "run_log": ["run_at", "store"],
}


def run(*cmd, check=True):
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, check=check)


def db_ok(path: str = DB) -> bool:
    try:
        conn = sqlite3.connect(path)
        try:
            result = conn.execute("PRAGMA integrity_check").fetchall()
        finally:
            conn.close()
        return result == [("ok",)]
    except sqlite3.Error as exc:
        print(f"integrity check could not run: {exc}")
        return False


def merge_into(base_db: str, ours_db: str) -> None:
    """Copy rows that exist in ours_db but not in base_db into base_db."""
    conn = sqlite3.connect(base_db)
    try:
        conn.execute("ATTACH DATABASE ? AS ours", (ours_db,))
        for table, keys in KEYS.items():
            cols = [r[1] for r in conn.execute(f"PRAGMA main.table_info({table})") if r[1] != "id"]
            ours_cols = {r[1] for r in conn.execute(f"PRAGMA ours.table_info({table})")}
            cols = [c for c in cols if c in ours_cols]
            col_list = ", ".join(cols)
            same = " AND ".join(f"m.{k} IS o.{k}" for k in keys)
            cur = conn.execute(
                f"INSERT INTO main.{table} ({col_list}) "
                f"SELECT {', '.join('o.' + c for c in cols)} FROM ours.{table} o "
                f"WHERE NOT EXISTS (SELECT 1 FROM main.{table} m WHERE {same})"
            )
            print(f"merged {cur.rowcount} new row(s) into {table}", flush=True)
        conn.commit()
        conn.execute("DETACH DATABASE ours")
    finally:
        conn.close()


def rebase_onto_origin() -> None:
    """Re-base our DB commit onto origin's newest commit, merging the rows."""
    run("git", "fetch", "origin", BRANCH)
    tmp_dir = tempfile.mkdtemp(prefix="grocery-merge-")
    ours = os.path.join(tmp_dir, "ours.db")
    try:
        shutil.copyfile(DB, ours)
        run("git", "reset", "--hard", f"origin/{BRANCH}")
        merge_into(DB, ours)
        if not db_ok():
            raise RuntimeError("merged database failed integrity_check")
        run("git", "add", DB)
        if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode != 0:
            today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
            run("git", "commit", "-m", f"Daily scrape: {today} (merged)")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def push_with_retry() -> int:
    for attempt in range(1, MAX_PUSH_ATTEMPTS + 1):
        if run("git", "push", check=False).returncode == 0:
            return 0
        if attempt == MAX_PUSH_ATTEMPTS:
            break
        print(f"push rejected (attempt {attempt}); merging with origin and retrying", flush=True)
        rebase_onto_origin()
    print("::error::could not push the database after several attempts")
    return 1


def main() -> int:
    run("git", "config", "user.name", "grocery-price-bot")
    run("git", "config", "user.email", "actions@users.noreply.github.com")

    if not db_ok():
        print(f"::warning::{DB} failed PRAGMA integrity_check after this run. "
              "This run's changes are discarded so a corrupted database is never "
              "committed; the last good commit is kept.")
        run("git", "checkout", "--", DB)

    run("git", "add", DB)
    has_changes = subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode != 0
    if has_changes:
        today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        run("git", "commit", "-m", f"Daily scrape: {today}")
    return push_with_retry()


if __name__ == "__main__":
    sys.exit(main())
