import os
import pathlib
from schema.config_db import DROP_TABLES, SCHEMA_SQL

#=========================
# HELPERS FOR DB CREATION
#=========================
def get_connection_string() -> str:
    """Return the Neon db connection string, from ".env" or from the system.

    Returns:
        str: PostgreSQL connection string.
    
    Raises:
        SystemExit: If NEON_DATABASE_URL is missing or empty. 
    """
    url = os.environ.get("NEON_DATABASE_URL", "").strip()
    if not url:
        raise SystemExit(
            "NEON_DATABASE_URL not set.\n"
            "Add it to a .env file or export it as an environment variable:\n"
            "  NEON_DATABASE_URL=postgres://user:pass@host/dbname?sslmode=require"
        )
    return url

def drop_all_tables(cur) -> None:
    """Drop all tables in DROP_TABLES, CASCADE handles FK dependencies automatically, order doesn't matter."""
    for table in DROP_TABLES:
        cur.execute(f'DROP TABLE IF EXISTS "{table}" CASCADE')
    print("  Existing tables dropped.")


def create_schema(cur) -> None:
    """Execute SQL to create the DB schema."""
    cur.execute(SCHEMA_SQL)
    print("  Schema created.")


def load_table(cur, table: str, csv_path: pathlib.Path, columns: list[str]) -> int:
    """Bulk-load into table using COPY FROM STDIN."""
    # Built a str with columns name for SQL code
    col_list = ", ".join(f'"{c}"' for c in columns)
    sql = (
        f'COPY "{table}" ({col_list}) '
        # STDIN => PostgreSQL receive data from python
        f"FROM STDIN WITH (FORMAT CSV, HEADER TRUE, NULL '')"
    )
    with open(csv_path, encoding="utf-8") as fh:
        cur.copy_expert(sql, fh)
    return cur.rowcount