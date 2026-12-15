# P1 · N1a3: do unit price or unit COGS drift over time for low-markup products?
# Data: clean/cleaned/sales_orders.csv (run from project root). Completed only (C2).
import pandas as pd, numpy as np
so = pd.read_csv("clean/cleaned/sales_orders.csv", parse_dates=["Order_Date"])
pm = pd.read_csv("clean/cleaned/product_master.csv")[["Product_ID", "Category", "Subcategory"]]  # labels only; no price/cost from here (C5)
c = so[so.is_completed].copy()
c["cogs_u"] = c.COGS / c.Order_Quantity
c["markup"] = c.Unit_Price / c.cogs_u
p = (c.groupby("Product_ID").agg(price=("Unit_Price", "first"), cogs_u=("cogs_u", "median"), markup=("markup", "median"),
     rev=("Order_Total", "sum")).reset_index().merge(pm, on="Product_ID"))
p["low"] = p.markup < 1 / 0.75
c = c.merge(p[["Product_ID", "low"]], on="Product_ID")
spread = c.groupby("Product_ID").agg(price_rng=("Unit_Price", lambda s: s.max() - s.min()),
                                    cogs_rng=("cogs_u", lambda s: s.max() - s.min()))
print("max within-product range, price / unit COGS:", spread.price_rng.max(), spread.cogs_rng.max().round(9))
