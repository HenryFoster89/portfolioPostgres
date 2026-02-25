# portfolioPostgres

Business analytics portfolio backed by a **PostgreSQL database** hosted on [Neon](https://neon.tech) (serverless Postgres).

The project ingests ~1 M rows of commercial data (orders, shipments, budgets, forecasts, inventory) and exposes analytical views for KPI monitoring.

---

## Project structure

```
portfolioPostgres/
├── data/                   # Raw CSV source files (~54 MB)
│   ├── MasterCustomer.csv
│   ├── MasterMaterial.csv
│   ├── Budget.csv
│   ├── Forecast.csv
│   ├── Ordinato.csv
│   ├── Venduto.csv
│   └── Inventario.csv
├── sql/
│   └── views/              # Analytical views (CREATE OR REPLACE VIEW)
│       ├── v_sales.sql
│       ├── v_budget_vs_actual.sql
│       ├── v_forecast_vs_actual.sql
│       └── v_kpi_otif_by_month.sql
├── push_to_neon.py         # Creates schema and bulk-loads CSV data
├── apply_views.py          # Deploys all SQL views from sql/views/
├── query_views.py          # Interactive CLI to query views
└── .env                    # Connection string (not committed)
```

---

## Database schema

| Table | Rows | Description |
|---|---|---|
| `MasterCustomer` | 1 454 | Customer registry (region, payment terms, type) |
| `MasterMaterial` | 375 | Product/material catalogue (category, cost, price) |
| `Budget` | 13 465 | Monthly budget by material |
| `Forecast` | 201 961 | Rolling forecast by material and horizon |
| `Ordinato` | 288 482 | Customer orders |
| `Venduto` | 245 261 | Shipments / actual sales |
| `Inventario` | 273 395 | Daily inventory movements |

Foreign keys: `Budget`, `Forecast`, `Ordinato`, `Venduto`, `Inventario` all reference `MasterMaterial.MaterialID`; `Ordinato` and `Venduto` also reference `MasterCustomer.CustomerID`.

---

## Analytical views

| View | Description |
|---|---|
| `v_sales` | Sales enriched with material and customer data, gross margin |
| `v_budget_vs_actual` | Monthly budget vs. actual quantity/value with variance % |
| `v_forecast_vs_actual` | Forecast (horizon 1) vs. actual with accuracy % |
| `v_kpi_otif_by_month` | OTIF (On-Time In-Full) KPI by month |

---

## Setup

### Prerequisites

- Python 3.10+
- A [Neon](https://neon.tech) project (free tier is enough)
- `psql` installed locally (for manual operations)

### Install Python dependencies

```bash
pip install psycopg2-binary python-dotenv
```

### Configure the connection string

Create a `.env` file in the project root:

```
NEON_DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require
```

Copy the connection string from the Neon dashboard (Settings → Connection string).

---

## Usage

### 1 — Load data into Neon

Drops existing tables, recreates the schema, and bulk-loads all CSV files:

```bash
python push_to_neon.py
```

### 2 — Deploy analytical views

Executes all `.sql` files in `sql/views/` in alphabetical order:

```bash
python apply_views.py
```

### 3 — Query views interactively

```bash
python query_views.py              # interactive menu
python query_views.py v_sales 50   # specific view, 50 rows
```

### Manual access via psql

```bash
psql "$NEON_DATABASE_URL"
\dv          -- list views
\d v_sales   -- describe a view
SELECT * FROM v_sales LIMIT 10;
```

---

## Notes

- All table and column names are **case-sensitive** and must be quoted with double quotes in SQL (e.g. `"OrderDate"`). See [postgresSql.md](postgresSql.md) for details.
- Month columns (`BudgetMonth`, `ForecastMonth`, etc.) are stored as `VARCHAR(7)` in `YYYY-MM` format.
- Date columns are stored as `DATE`.
- Monetary/quantity columns use `NUMERIC(15,2)` or `NUMERIC(15,4)`.
