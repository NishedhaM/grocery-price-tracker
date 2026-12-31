"""CI helper for the daily job. Two modes:

    python scripts/ci_commit_db.py backup   # before the scrape
    python scripts/ci_commit_db.py commit   # after the scrape (default)

The live database stays on the runner's PC (path in GROCERY_DB_PATH, default
db/grocery_prices.db) and is NOT committed: it would pass GitHub's 100 MB file
limit within weeks. What goes to GitHub instead is a small compressed export of
each day's rows (data/daily/, see scripts/export_daily.py), from which
scripts/import_daily.py can rebuild the whole database at any time.

backup  copies the database to <database>.bak if it passes PRAGMA integrity_check.
commit  checks the database (a run that crashed mid-write can leave it corrupted:
        in that case the backup is put back), exports the days that are missing
        or may have changed, commits data/daily and pushes. A rejected push
        (someone pushed meanwhile) is retried after `git pull --rebase`; the
        daily files are separate per day, so this does not conflict.
The commit step runs even when a scraper failed (run_daily.py reports that with
exit code 1) so the stores that did work are still saved.
"""
import datetime as dt
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_daily  # noqa: E402

DB = Path(os.environ.get("GROCERY_DB_PATH") or "db/grocery_prices.db")
BAK = DB.with_name(DB.name + ".bak")
MAX_PUSH_ATTEMPTS = 4


def run(*cmd, check=True):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run(cmd, check=check)


def db_ok(path: Path = DB) -> bool:
    try:
        conn = sqlite3.connect(path)
        try:
            return conn.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        finally:
            conn.close()
    except sqlite3.Error as exc:
        print(f"integrity check could not run: {exc}")
        return False


def backup() -> int:
    if not DB.exists():
        print(f"no database at {DB} yet; nothing to back up")
        return 0
    if not db_ok():
        print(f"::warning::{DB} is not healthy; the previous backup {BAK} is kept")
        return 0
    src = sqlite3.connect(DB)
    dst = sqlite3.connect(BAK)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    print(f"backup written: {BAK}")
    return 0


def push_with_retry() -> int:
    for attempt in range(1, MAX_PUSH_ATTEMPTS + 1):
        if run("git", "push", check=False).returncode == 0:
            return 0
        if attempt == MAX_PUSH_ATTEMPTS:
            break
        print(f"push rejected (attempt {attempt}); pulling and retrying", flush=True)
        if run("git", "pull", "--rebase", "-X", "theirs", check=False).returncode != 0:
            run("git", "rebase", "--abort", check=False)
    print("::error::could not push the daily export after several attempts")
    return 1


def commit() -> int:
    run("git", "config", "user.name", "grocery-price-bot")
    run("git", "config", "user.email", "actions@users.noreply.github.com")

    if not db_ok():
        if BAK.exists():
            print(f"::warning::{DB} failed PRAGMA integrity_check after this run. "
                  f"This run's data is lost; the backup from before the run is restored.")
            shutil.copyfile(BAK, DB)
        else:
            print(f"::error::{DB} is corrupted and there is no backup")
            return 1

    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        days = export_daily.export_missing(conn)
    finally:
        conn.close()
    print(f"exported days: {', '.join(days) if days else 'none'}")

    run("git", "add", "data/daily")
    if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode != 0:
        today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        run("git", "commit", "-m", f"Daily scrape export: {today}")
    return push_with_retry()


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "commit"
    sys.exit(backup() if mode == "backup" else commit())
