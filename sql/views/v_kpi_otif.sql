DROP VIEW IF EXISTS v_kpi_otif;
CREATE OR REPLACE VIEW v_kpi_otif AS
SELECT
    
    -- Data (VARCHAR)
    to_char("Ordinato"."RequestedDate", 'YYYY-MM')        AS "Month",
    -- Data (DATE YYYY-MM)
    date_trunc('month', "Ordinato"."RequestedDate")::DATE AS "MonthDate",
    -- OrderID
    "Ordinato"."OrderID",
    --
    "Ordinato"."CustomerID",
    --
    "Ordinato"."MaterialID",
    -- OnTime (0/1)
    CASE
        WHEN "Venduto"."ShipmentDate" <= "Ordinato"."RequestedDate"
        THEN 1 ELSE 0
    END                                                   AS "OnTime",
    -- InFull (0/1)
    CASE
        WHEN "Venduto"."QuantitySold" >= "Ordinato"."QuantityOrdered"
        THEN 1 ELSE 0
    END                                                   AS "InFull",
    -- OTIF (0/1)
    CASE
        WHEN "Venduto"."ShipmentDate" <= "Ordinato"."RequestedDate"
         AND "Venduto"."QuantitySold" >= "Ordinato"."QuantityOrdered"
        THEN 1 ELSE 0
    END                                                   AS "OTIF"

FROM      "Ordinato"
LEFT JOIN "Venduto" ON "Ordinato"."OrderID" = "Venduto"."OrderID";