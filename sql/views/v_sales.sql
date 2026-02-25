-- v_sales: vendite arricchite con dati materiale e cliente
CREATE OR REPLACE VIEW v_sales AS
SELECT
    v."SaleID",
    v."OrderID",
    v."OrderDate",
    to_char(v."OrderDate",    'YYYY-MM') AS "OrderMonth",
    v."ShipmentDate",
    to_char(v."ShipmentDate", 'YYYY-MM') AS "ShipmentMonth",
    v."MaterialID",
    m."MaterialName",
    m."Category",
    m."UnitOfMeasure",
    m."UnitCost",
    m."UnitPrice",
    v."CustomerID",
    c."CustomerName",
    c."CustomerType",
    c."Region",
    v."QuantityOrdered",
    v."QuantitySold",
    v."SaleValue",
    ROUND(v."SaleValue" - v."QuantitySold" * m."UnitCost", 2) AS "GrossMargin"
FROM "Venduto"        v
JOIN "MasterMaterial" m ON m."MaterialID" = v."MaterialID"
JOIN "MasterCustomer" c ON c."CustomerID" = v."CustomerID";
