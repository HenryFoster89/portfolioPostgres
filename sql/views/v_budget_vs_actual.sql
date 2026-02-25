-- v_budget_vs_actual: budget mensile vs vendite reali per materiale
CREATE OR REPLACE VIEW v_budget_vs_actual AS
SELECT
    b."BudgetMonth",
    b."MaterialID",
    m."MaterialName",
    m."Category",
    b."BudgetQty",
    b."BudgetValue",
    COALESCE(SUM(v."QuantitySold"), 0)              AS "ActualQty",
    COALESCE(ROUND(SUM(v."SaleValue"), 2), 0)       AS "ActualValue",
    b."BudgetQty" - COALESCE(SUM(v."QuantitySold"), 0)              AS "QtyVariance",
    b."BudgetValue" - COALESCE(ROUND(SUM(v."SaleValue"), 2), 0)     AS "ValueVariance",
    CASE
        WHEN b."BudgetQty" > 0
        THEN ROUND(COALESCE(SUM(v."QuantitySold"), 0)::NUMERIC
                   / b."BudgetQty" * 100, 1)
        ELSE NULL
    END AS "AchievementPct"
FROM "Budget"         b
JOIN "MasterMaterial" m ON m."MaterialID" = b."MaterialID"
LEFT JOIN "Venduto"   v ON  v."MaterialID" = b."MaterialID"
                        AND to_char(v."ShipmentDate", 'YYYY-MM') = b."BudgetMonth"
GROUP BY
    b."BudgetMonth", b."MaterialID", m."MaterialName", m."Category",
    b."BudgetQty", b."BudgetValue";
