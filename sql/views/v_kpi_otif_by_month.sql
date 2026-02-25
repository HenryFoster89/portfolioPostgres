DROP VIEW IF EXISTS v_kpi_otif_by_month;
CREATE OR REPLACE VIEW v_kpi_otif_by_month AS
SELECT
    
    -- Data (VARCHAR)
    to_char("Ordinato"."RequestedDate", 'YYYY-MM')  AS "Month",
    -- Data (STR YYYY-MM)
    date_trunc('month', "Ordinato"."RequestedDate")::DATE AS "MonthDate",
    -- TotalOrders (INT)
    COUNT(DISTINCT "Ordinato"."OrderID")             AS "TotalOrders",
    -- OnTimeOrders (BIGINT): nel confronto (case) basta che uno dei due valori sia null per restituire null!
    COUNT(DISTINCT CASE
        WHEN "Venduto"."ShipmentDate" <= "Ordinato"."RequestedDate"
        THEN "Ordinato"."OrderID"
    END)                                             AS "OnTimeOrders",
    -- InFullOrders (BIGINT): nel confronto (case) basta che uno dei due valori sia null per restituire null!
    COUNT(DISTINCT CASE
        WHEN "Venduto"."QuantitySold" >= "Ordinato"."QuantityOrdered"
        THEN "Ordinato"."OrderID"
    END)                                             AS "InFullOrders",
    -- OtifOrders (BIGINT): 
    COUNT(DISTINCT CASE
        WHEN "Venduto"."ShipmentDate"  <= "Ordinato"."RequestedDate"
         AND "Venduto"."QuantitySold"  >= "Ordinato"."QuantityOrdered"
        THEN "Ordinato"."OrderID"
    END)                                             AS "OTIFOrders",
    -- 
    -- Percentuali (NULLIF evita divisione per zero su mesi vuoti)
    ROUND(100.0 * COUNT(DISTINCT CASE
        WHEN "Venduto"."ShipmentDate" <= "Ordinato"."RequestedDate"
        THEN "Ordinato"."OrderID" END)
        / NULLIF(COUNT(DISTINCT "Ordinato"."OrderID"), 0), 1) AS "OnTimePct",

    ROUND(100.0 * COUNT(DISTINCT CASE
        WHEN "Venduto"."QuantitySold" >= "Ordinato"."QuantityOrdered"
        THEN "Ordinato"."OrderID" END)
        / NULLIF(COUNT(DISTINCT "Ordinato"."OrderID"), 0), 1) AS "InFullPct",

    ROUND(100.0 * COUNT(DISTINCT CASE
        WHEN "Venduto"."ShipmentDate"  <= "Ordinato"."RequestedDate"
         AND "Venduto"."QuantitySold"  >= "Ordinato"."QuantityOrdered"
        THEN "Ordinato"."OrderID" END)
        / NULLIF(COUNT(DISTINCT "Ordinato"."OrderID"), 0), 1) AS "OTIFPct"

-- CORREZIONE ERRORE 1: virgolette doppie su tutti i nomi di tabella e colonna
FROM      "Ordinato"
LEFT JOIN "Venduto" ON "Ordinato"."OrderID" = "Venduto"."OrderID"
-- LEFT JOIN mantiene gli ordini non ancora spediti (contati come KO)

-- CORREZIONE ERRORE 3: raggruppamento per mese
GROUP BY to_char("Ordinato"."RequestedDate", 'YYYY-MM'),
         date_trunc('month', "Ordinato"."RequestedDate")
ORDER BY "Month";
