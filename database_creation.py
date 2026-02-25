#=====================
# IMPORT
#=====================
import os
import time
import pathlib
import psycopg2
from dotenv import load_dotenv
load_dotenv() # Add NEON_DATABASE_URL to environment
#=====================
# LOCAL IMPORT
#=====================
from src.config import DATA_DIR
from schema.config_db import TABLES
from src.db.db_create import get_connection_string, drop_all_tables, create_schema, load_table
#─────────────────────────────────────────────────────────────────────────────────────────────────────────────────
#=====================
# MAIN
#=====================

def main() -> None:
    """
    Connects to a Neon (PostgreSQL) database and loads all tables
    directly from the CSV files in data/, using psycopg2's copy_expert()
    for fast bulk ingestion.

    Requirements:
        pip install psycopg2-binary python-dotenv

    Setup:
        Create a .env file in the project root with:
            NEON_DATABASE_URL=postgres://user:pass@host/dbname?sslmode=require

    Usage:
        python database_creation.py
    """
    url = get_connection_string()

    print("Connecting to Neon …")
    conn = psycopg2.connect(url)
    conn.autocommit = False
    cur = conn.cursor()

    try:
        print("\n[1/2] Setting up schema …")
        drop_all_tables(cur)
        create_schema(cur)

        print("\n[2/2] Loading data …")
        total_rows = 0
        for table, csv_name, columns in TABLES:
            csv_path = os.path.join(DATA_DIR, csv_name)
            t0 = time.time()
            rows = load_table(cur, table, csv_path, columns)
            elapsed = time.time() - t0
            print(f"  {table:<18} {rows:>9,} rows  ({elapsed:.1f}s)")
            total_rows += rows

        conn.commit()
        print(f"\nDone — {total_rows:,} rows loaded successfully.")

    except Exception as exc:
        conn.rollback()
        raise SystemExit(f"\nError — rolled back.\n{exc}") from exc
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
