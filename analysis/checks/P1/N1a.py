# P1 · N1a markup: how much of the gap closes if low-markup products had the rest's markup.
# Data: clean/cleaned/sales_orders.csv (run from project root). Completed only (C2). Markup fixed per product (C5).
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
mk_rest = (R.Unit_Price * R.Order_Quantity).sum() / R.COGS.sum()   # revenue-weighted markup of the rest (pre-discount)
mk_low = (L.Unit_Price * L.Order_Quantity).sum() / L.COGS.sum()
print(f"pre-discount markup: low {mk_low:.3f}x vs rest {mk_rest:.3f}x")
cf = m(L, price=L.cogs_u * mk_rest)
print(f"low margin with rest's markup, own discounts: {cf:.4f} -> gap left {m(R)-cf:.4f}")
