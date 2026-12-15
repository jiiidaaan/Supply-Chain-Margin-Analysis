# P1 · N1b discount depth: low-markup vs rest discount, and the gap if low-markup had the rest's discounts.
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
print("discount (mean, revenue-weighted):")
for n, d in [("low", L), ("rest", R)]:
    print(f"  {n}: mean {d.Discount.mean():.4f}, rev-wtd {np.average(d.Discount, weights=d.Unit_Price*d.Order_Quantity):.4f}, "
          f"range {d.Discount.min():.2f}-{d.Discount.max():.2f}")
print(pd.concat([L.Discount.describe(), R.Discount.describe()], axis=1, keys=["low", "rest"]).round(4))
cf = m(L, disc=R.Discount.mean())
print(f"low margin at rest's mean discount: {cf:.4f} -> gap left {m(R)-cf:.4f}")
cf0 = m(L, disc=0)
print(f"low margin with no discount at all: {cf0:.4f}; loss orders would be {(L.Unit_Price*L.Order_Quantity < L.COGS).sum()}")
