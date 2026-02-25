import pandas as pd

dfOrdinato = pd.read_csv(r"data\Ordinato.csv")
dfVenduto = pd.read_csv(r"data\Venduto.csv")

colOrdinato = ["OrderID", "RequestedDate", "QuantityOrdered"]
colVenduto = ["OrderID", "ShipmentDate", "QuantitySold"]

df = dfOrdinato[colOrdinato].merge(dfVenduto[colVenduto],
                      on = "OrderID",
                      how = "left")

print(df)
