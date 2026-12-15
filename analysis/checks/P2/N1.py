# P2 · N1 root: margin of Subcategory B vs A, C, D, E, Jan 2022–Sep 2024.
# Data: clean/cleaned/sales_orders.csv, product_master.csv (Subcategory only, C5). Run from project root. Completed only (C2).
import pandas as pd
so = pd.read_csv("clean/cleaned/sales_orders.csv", parse_dates=["Order_Date"])
pm = pd.read_csv("clean/cleaned/product_master.csv")[["Product_ID", "Category", "Subcategory"]]
c = so[so.is_completed].merge(pm, on="Product_ID")
c["B"] = c.Subcategory == "B"
g = c.groupby("B").agg(products=("Product_ID", "nunique"), orders=("Order_ID", "size"),
                       revenue=("Order_Total", "sum"), profit=("Profit_Per_Order", "sum"))
g["margin"] = g.profit / g.revenue
g["rev_share"] = g.revenue / g.revenue.sum()
print(g.round(4))
print(f"gap (B - rest): {(g.margin[True] - g.margin[False]) * 100:.1f} pts")
s = c.groupby("Subcategory").agg(revenue=("Order_Total", "sum"), profit=("Profit_Per_Order", "sum"), products=("Product_ID", "nunique"))
s["margin"] = s.profit / s.revenue
print(s.round(3))
