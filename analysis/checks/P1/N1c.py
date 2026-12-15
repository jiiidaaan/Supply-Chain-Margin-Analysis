# P1 · N1c revenue mix: is low-markup revenue tilted toward the lowest-markup products?
# Data: clean/cleaned/sales_orders.csv (run from project root). Completed only (C2).
import pandas as pd, numpy as np
so = pd.read_csv("clean/cleaned/sales_orders.csv", parse_dates=["Order_Date"])
c = so[so.is_completed].copy()
c["cogs_u"] = c.COGS / c.Order_Quantity
c["markup"] = c.Unit_Price / c.cogs_u
c["low"] = c.markup < 1 / 0.75
def m(d, price=None, disc=None):
    p = d.Unit_Price if price is None else price
    k = d.Discount if disc is None else disc
    rev = (p * (1 - k) * d.Order_Quantity).sum()
    return (rev - d.COGS.sum()) / rev
L, R = c[c.low], c[~c.low]
print(f"actual: low {m(L):.4f} vs rest {m(R):.4f}, gap {m(R)-m(L):.4f}")
p = L.groupby("Product_ID").agg(rev=("Order_Total", "sum"), prof=("Profit_Per_Order", "sum"), markup=("markup", "first"))
p["margin"] = p.prof / p.rev
print(f"low products: {len(p)}; revenue-weighted margin {p.prof.sum()/p.rev.sum():.4f}, equal-weight margin {p.margin.mean():.4f}")
print(f"corr(revenue, markup) within low: {p.rev.corr(p.markup):.3f}")
p["band"] = pd.cut(p.markup, [0, 1, 1.1, 1.2, 1.334])
print(p.groupby("band", observed=True).agg(n=("rev", "size"), rev=("rev", "sum"), prof=("prof", "sum"))
      .assign(rev_share=lambda d: d.rev / d.rev.sum(), margin=lambda d: d.prof / d.rev).round(4))
q = R.groupby("Product_ID").Order_Total.sum()
print(f"avg revenue per product: low {p.rev.mean():.0f} vs rest {q.mean():.0f}")
