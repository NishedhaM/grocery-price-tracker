"""CI helper: integrity-check db/grocery_prices.db, then commit and push it.

Replaces the bash steps that used to live in the workflow, so the same
step works on a Windows self-hosted runner as well as on Linux.

A run can crash mid-write and leave the database truncated or corrupted.
It is checked BEFORE committing: a corrupted file must never overwrite the
last good commit, so in that case it is restored with `git checkout`.
The commit runs even when a scraper failed, so the stores that did work
still get saved (run_daily.py reports a failing store with exit code 1).
"""
import datetime as dt
import sqlite3
import subprocess
import sys

DB = "db/grocery_prices.db"


def run(*cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def db_ok() -> bool:
    try:
        conn = sqlite3.connect(DB)
        try:
            result = conn.execute("PRAGMA integrity_check").fetchall()
        finally:
            conn.close()
        return result == [("ok",)]
    except sqlite3.Error as exc:
        print(f"integrity check could not run: {exc}")
        return False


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
    run("git", "push")
    return 0


if __name__ == "__main__":
    sys.exit(main())
