DROP VIEW IF EXISTS v_kpi_otif;
CREATE OR REPLACE VIEW v_kpi_otif AS

SELECT
    -- OrderID
    "Ordinato"."OrderID",
  
    -- Rquested Date,
    "Ordinato"."RequestedDate",
  
    -- Shipment Date
    "Venduto"."ShipmentDate",
  
    -- Customer ID
    "Ordinato"."CustomerID",

    -- CustomerType
    "MasterCustomer"."CustomerType",

    -- Region
    "MasterCustomer"."Region",
  
    -- Material ID
    "Ordinato"."MaterialID",

    -- Category (Material)
    "MasterMaterial"."Category",
    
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

LEFT JOIN "Venduto" ON "Ordinato"."OrderID" = "Venduto"."OrderID"
LEFT JOIN "MasterMaterial" ON "Ordinato"."MaterialID" = "MasterMaterial"."MaterialID"
LEFT JOIN "MasterCustomer" ON "Ordinato"."CustomerID" = "MasterCustomer"."CustomerID"

WHERE "Ordinato"."RequestedDate" <= '2024-12-31';