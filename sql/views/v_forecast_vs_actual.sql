-- v_forecast_vs_actual: forecast a orizzonte 1 vs vendite reali per mese e materiale
CREATE OR REPLACE VIEW v_forecast_vs_actual AS
SELECT
    f."ForecastMonth",
    f."MaterialID",
    m."MaterialName",
    m."Category",
    SUM(f."ForecastQty")                                AS "ForecastQty",
    ROUND(SUM(f."ForecastValue"), 2)                    AS "ForecastValue",
    COALESCE(SUM(v."QuantitySold"), 0)                  AS "ActualQty",
    COALESCE(ROUND(SUM(v."SaleValue"), 2), 0)           AS "ActualValue",
    SUM(f."ForecastQty") - COALESCE(SUM(v."QuantitySold"), 0)  AS "QtyDeviation",
    CASE
        WHEN SUM(f."ForecastQty") > 0
        THEN ROUND(COALESCE(SUM(v."QuantitySold"), 0)::NUMERIC
                   / SUM(f."ForecastQty") * 100, 1)
        ELSE NULL
    END AS "AccuracyPct"
FROM "Forecast"       f
JOIN "MasterMaterial" m ON m."MaterialID" = f."MaterialID"
LEFT JOIN "Venduto"   v ON  v."MaterialID" = f."MaterialID"
                        AND to_char(v."ShipmentDate", 'YYYY-MM') = f."ForecastMonth"
WHERE f."Horizon" = 1   -- solo previsione immediata per misurare l'accuracy
GROUP BY
    f."ForecastMonth", f."MaterialID", m."MaterialName", m."Category";
