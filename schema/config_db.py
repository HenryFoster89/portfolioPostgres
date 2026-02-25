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