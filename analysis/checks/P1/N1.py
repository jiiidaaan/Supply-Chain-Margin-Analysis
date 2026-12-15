# P1 · N1 root: margin of low-markup products vs the rest, Jan 2022–Sep 2024.
# Data: clean/cleaned/sales_orders.csv (run from project root). Completed only (C2).
# Low-markup = Unit_Price / (COGS / Order_Quantity) < 1/0.75 (break-even at 25% max discount).
import pandas as pd
so = pd.read_csv("clean/cleaned/sales_orders.csv", parse_dates=["Order_Date"])
c = so[so.is_completed].copy()
c["markup"] = c.Unit_Price / (c.COGS / c.Order_Quantity)
c["low"] = c.markup < 1 / 0.75
g = c.groupby("low").agg(products=("Product_ID", "nunique"), orders=("Order_ID", "size"),
                         revenue=("Order_Total", "sum"), profit=("Profit_Per_Order", "sum"),
                         loss_orders=("Profit_Per_Order", lambda s: (s < 0).sum()))
g["margin"] = g.profit / g.revenue
g["rev_share"] = g.revenue / g.revenue.sum()
print(g.round(4))
print("markup fixed per product:", (c.groupby("Product_ID").markup.nunique() == 1).all() or
      c.groupby("Product_ID").markup.agg(lambda s: s.max() - s.min()).max())
