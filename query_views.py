"""
query_views.py
--------------
Lista le viste disponibili su Neon e ne mostra un'anteprima.

Usage:
    python query_views.py              # mostra menu interattivo
    python query_views.py v_sales      # mostra direttamente la vista
    python query_views.py v_sales 50   # prime 50 righe (default: 20)
"""

import os
import sys

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except ImportError:
    raise SystemExit("psycopg2 not found — run: pip install psycopg2-binary")

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def get_connection_string() -> str:
    url = os.environ.get("NEON_DATABASE_URL", "").strip()
    if not url:
        raise SystemExit("NEON_DATABASE_URL not set.")
    return url


def list_views(cur) -> list[str]:
    cur.execute("""
        SELECT table_name
        FROM information_schema.views
        WHERE table_schema = 'public'
        ORDER BY table_name
    """)
    return [row["table_name"] for row in cur.fetchall()]


def print_table(rows: list[dict], limit: int) -> None:
    if not rows:
        print("  (nessun risultato)")
        return

    rows = rows[:limit]
    cols = list(rows[0].keys())

    # calcola larghezza colonne
    widths = {c: len(c) for c in cols}
    for row in rows:
        for c in cols:
            widths[c] = max(widths[c], len(str(row[c]) if row[c] is not None else "NULL"))

    sep  = "+-" + "-+-".join("-" * widths[c] for c in cols) + "-+"
    head = "| " + " | ".join(c.ljust(widths[c]) for c in cols) + " |"

    print(sep)
    print(head)
    print(sep)
    for row in rows:
        line = "| " + " | ".join(
            (str(v) if v is not None else "NULL").ljust(widths[c])
            for c, v in zip(cols, row.values())
        ) + " |"
        print(line)
    print(sep)
    print(f"  {len(rows)} righe mostrate")


def query_view(cur, view_name: str, limit: int) -> None:
    cur.execute(f'SELECT * FROM "{view_name}" LIMIT %s', (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    print(f"\n  Vista: {view_name}\n")
    print_table(rows, limit)


def main() -> None:
    args = sys.argv[1:]
    limit = 20

    if len(args) >= 2:
        limit = int(args[1])

    conn = psycopg2.connect(get_connection_string(), cursor_factory=RealDictCursor)
    cur  = conn.cursor()

    views = list_views(cur)
    if not views:
        raise SystemExit("Nessuna vista trovata nel database.")

    # vista passata come argomento
    if args:
        view_name = args[0]
        if view_name not in views:
            raise SystemExit(f"Vista '{view_name}' non trovata. Disponibili: {views}")
        query_view(cur, view_name, limit)
        cur.close(); conn.close()
        return

    # menu interattivo
    print("\nViste disponibili:")
    for i, v in enumerate(views, 1):
        print(f"  {i}) {v}")

    choice = input("\nScegli il numero (o premi Invio per tutte): ").strip()

    if choice == "":
        for v in views:
            query_view(cur, v, limit)
    elif choice.isdigit() and 1 <= int(choice) <= len(views):
        query_view(cur, views[int(choice) - 1], limit)
    else:
        print("Scelta non valida.")

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
