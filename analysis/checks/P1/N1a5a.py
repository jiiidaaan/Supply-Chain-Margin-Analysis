# P1 · N1a5a: do low-markup products form a distinct pricing group (a break in the markup distribution near 1.33x)?
# Data: clean/cleaned/sales_orders.csv (run from project root). Completed only (C2). Markup fixed per product (C5).
import pandas as pd, numpy as np
so = pd.read_csv("clean/cleaned/sales_orders.csv")
c = so[so.is_completed]
mk = (c.Unit_Price / (c.COGS / c.Order_Quantity)).groupby(c.Product_ID).first()
print(mk.describe().round(3))
print(pd.cut(mk, [1, 1.1, 1.2, 1 / 0.75, 1.5, 1.7, 2, 2.5, 3, 5, 25]).value_counts().sort_index())
print(f"products priced below unit COGS: {(mk < 1).sum()}")
