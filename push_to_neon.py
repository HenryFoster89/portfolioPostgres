"""
push_to_neon.py
---------------
Connects to a Neon (PostgreSQL) database and loads all tables
directly from the CSV files in data/, using psycopg2's copy_expert()
for fast bulk ingestion.

Requirements:
    pip install psycopg2-binary python-dotenv

Setup:
    Create a .env file in the project root with:
        NEON_DATABASE_URL=postgres://user:pass@host/dbname?sslmode=require

Usage:
    python push_to_neon.py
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
    pass  # python-dotenv optional; set NEON_DATABASE_URL manually

DATA_DIR = pathlib.Path(__file__).parent / "data"

# ──────────────────────────────────────────────────────────────────────────────
# SCHEMA  (same as create_postgres_db.py — single source kept here for clarity)
# ──────────────────────────────────────────────────────────────────────────────

DROP_TABLES = [
    "Venduto", "Ordinato", "Inventario",
    "Forecast", "Budget",
    "MasterMaterial", "MasterCustomer",
]

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS "MasterCustomer" (
    "CustomerID"    TEXT        PRIMARY KEY,
    "CustomerName"  TEXT        NOT NULL,
    "CustomerType"  TEXT        NOT NULL,
    "Region"        TEXT        NOT NULL,
    "PaymentTerms"  INTEGER     NOT NULL
);

CREATE TABLE IF NOT EXISTS "MasterMaterial" (
    "MaterialID"     TEXT           PRIMARY KEY,
    "MaterialName"   TEXT           NOT NULL,
    "Category"       TEXT           NOT NULL,
    "UnitOfMeasure"  TEXT           NOT NULL,
    "UnitCost"       NUMERIC(15,4)  NOT NULL,
    "Importance"     TEXT           NOT NULL,
    "LeadTimeDays"   INTEGER        NOT NULL,
    "UnitPrice"      NUMERIC(15,4)  NOT NULL
);

CREATE TABLE IF NOT EXISTS "Budget" (
    "BudgetID"     TEXT           PRIMARY KEY,
    "BudgetMonth"  VARCHAR(7)     NOT NULL,
    "MaterialID"   TEXT           NOT NULL REFERENCES "MasterMaterial"("MaterialID"),
    "BudgetQty"    INTEGER        NOT NULL,
    "BudgetValue"  NUMERIC(15,2)  NOT NULL
);

CREATE TABLE IF NOT EXISTS "Forecast" (
    "ForecastID"      TEXT           PRIMARY KEY,
    "ForecastMadeOn"  VARCHAR(7)     NOT NULL,
    "ForecastMonth"   VARCHAR(7)     NOT NULL,
    "MaterialID"      TEXT           NOT NULL REFERENCES "MasterMaterial"("MaterialID"),
    "Horizon"         INTEGER        NOT NULL,
    "ForecastQty"     INTEGER        NOT NULL,
    "ForecastValue"   NUMERIC(15,2)  NOT NULL
);

CREATE TABLE IF NOT EXISTS "Inventario" (
    "InventoryID"   TEXT     PRIMARY KEY,
    "Date"          DATE     NOT NULL,
    "MaterialID"    TEXT     NOT NULL REFERENCES "MasterMaterial"("MaterialID"),
    "OpeningStock"  INTEGER  NOT NULL,
    "DailyInflow"   INTEGER  NOT NULL,
    "DailyOutflow"  INTEGER  NOT NULL,
    "ClosingStock"  INTEGER  NOT NULL
);

CREATE TABLE IF NOT EXISTS "Ordinato" (
    "OrderID"          TEXT           PRIMARY KEY,
    "OrderDate"        DATE           NOT NULL,
    "RequestedDate"    DATE           NOT NULL,
    "MaterialID"       TEXT           NOT NULL REFERENCES "MasterMaterial"("MaterialID"),
    "CustomerID"       TEXT           NOT NULL REFERENCES "MasterCustomer"("CustomerID"),
    "QuantityOrdered"  INTEGER        NOT NULL,
    "OrderValue"       NUMERIC(15,2)  NOT NULL
);

CREATE TABLE IF NOT EXISTS "Venduto" (
    "SaleID"           TEXT           PRIMARY KEY,
    "OrderID"          TEXT           NOT NULL,
    "OrderDate"        DATE           NOT NULL,
    "ShipmentDate"     DATE           NOT NULL,
    "MaterialID"       TEXT           NOT NULL REFERENCES "MasterMaterial"("MaterialID"),
    "CustomerID"       TEXT           NOT NULL REFERENCES "MasterCustomer"("CustomerID"),
    "QuantityOrdered"  INTEGER        NOT NULL,
    "QuantitySold"     INTEGER        NOT NULL,
    "SaleValue"        NUMERIC(15,2)  NOT NULL
);
"""

# CSV file → (table name, ordered columns matching the CSV header)
TABLES = [
    ("MasterCustomer", "MasterCustomer.csv",
     ["CustomerID", "CustomerName", "CustomerType", "Region", "PaymentTerms"]),

    ("MasterMaterial", "MasterMaterial.csv",
     ["MaterialID", "MaterialName", "Category", "UnitOfMeasure",
      "UnitCost", "Importance", "LeadTimeDays", "UnitPrice"]),

    ("Budget", "Budget.csv",
     ["BudgetID", "BudgetMonth", "MaterialID", "BudgetQty", "BudgetValue"]),

    ("Forecast", "Forecast.csv",
     ["ForecastID", "ForecastMadeOn", "ForecastMonth", "MaterialID",
      "Horizon", "ForecastQty", "ForecastValue"]),

    ("Inventario", "Inventario.csv",
     ["InventoryID", "Date", "MaterialID", "OpeningStock",
      "DailyInflow", "DailyOutflow", "ClosingStock"]),

    ("Ordinato", "Ordinato.csv",
     ["OrderID", "OrderDate", "RequestedDate", "MaterialID",
      "CustomerID", "QuantityOrdered", "OrderValue"]),

    ("Venduto", "Venduto.csv",
     ["SaleID", "OrderID", "OrderDate", "ShipmentDate", "MaterialID",
      "CustomerID", "QuantityOrdered", "QuantitySold", "SaleValue"]),
]


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def get_connection_string() -> str:
    url = os.environ.get("NEON_DATABASE_URL", "").strip()
    if not url:
        raise SystemExit(
            "NEON_DATABASE_URL not set.\n"
            "Add it to a .env file or export it as an environment variable:\n"
            "  NEON_DATABASE_URL=postgres://user:pass@host/dbname?sslmode=require"
        )
    return url


def drop_all_tables(cur) -> None:
    """Drop tables in reverse FK order so constraints don't block."""
    for table in DROP_TABLES:
        cur.execute(f'DROP TABLE IF EXISTS "{table}" CASCADE')
    print("  Existing tables dropped.")


def create_schema(cur) -> None:
    cur.execute(SCHEMA_SQL)
    print("  Schema created.")


def load_table(cur, table: str, csv_path: pathlib.Path, columns: list[str]) -> int:
    """Bulk-load one CSV into table using COPY FROM STDIN."""
    col_list = ", ".join(f'"{c}"' for c in columns)
    sql = (
        f'COPY "{table}" ({col_list}) '
        f"FROM STDIN WITH (FORMAT CSV, HEADER TRUE, NULL '')"
    )
    with open(csv_path, encoding="utf-8") as fh:
        cur.copy_expert(sql, fh)
    return cur.rowcount


# ──────────────────────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────────────────────

def main() -> None:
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
            csv_path = DATA_DIR / csv_name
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
