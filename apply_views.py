"""
apply_views.py
--------------
Reads all .sql files from sql/views/ (alphabetical order) and executes
them against the Neon database.  Run this after push_to_neon.py.

Usage:
    python apply_views.py
"""

import os
import pathlib
import time

try:
    import psycopg2
except ImportError:
    raise SystemExit("psycopg2 not found — run: pip install psycopg2-binary")

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

VIEWS_DIR = pathlib.Path(__file__).parent / "sql" / "views"


def get_connection_string() -> str:
    url = os.environ.get("NEON_DATABASE_URL", "").strip()
    if not url:
        raise SystemExit(
            "NEON_DATABASE_URL not set.\n"
            "Add it to a .env file or export it as an environment variable."
        )
    return url


def apply_views(cur, views_dir: pathlib.Path) -> None:
    sql_files = sorted(views_dir.glob("*.sql"))
    if not sql_files:
        raise SystemExit(f"No .sql files found in {views_dir}")

    for path in sql_files:
        t0 = time.time()
        sql = path.read_text(encoding="utf-8")
        cur.execute(sql)
        elapsed = time.time() - t0
        print(f"  {path.name:<40} ({elapsed:.2f}s)")


def main() -> None:
    url = get_connection_string()

    print("Connecting to Neon …")
    conn = psycopg2.connect(url)
    conn.autocommit = False
    cur = conn.cursor()

    try:
        print(f"\nApplying views from {VIEWS_DIR} …")
        apply_views(cur, VIEWS_DIR)
        conn.commit()
        print("\nDone — all views created/replaced.")

    except Exception as exc:
        conn.rollback()
        raise SystemExit(f"\nError — rolled back.\n{exc}") from exc
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
