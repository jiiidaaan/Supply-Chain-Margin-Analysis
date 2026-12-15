# P2 · N1a / N1b: split the B-vs-rest margin gap into low-markup revenue share (mix, N1a) and
# margin within non-low-markup products (N1b) [and within low-markup products, for completeness].
# Data: clean/cleaned/sales_orders.csv, product_master.csv (Subcategory only, C5). Run from project root. Completed only (C2).
# Low-markup = Unit_Price / (COGS / Order_Quantity) < 1/0.75 (P1 definition).
# Shapley/midpoint decomposition: M = s*mL + (1-s)*mH.
import pandas as pd
so = pd.read_csv("clean/cleaned/sales_orders.csv")
pm = pd.read_csv("clean/cleaned/product_master.csv")[["Product_ID", "Subcategory"]]
c = so[so.is_completed].merge(pm, on="Product_ID")
c["B"] = c.Subcategory == "B"
c["low"] = c.Unit_Price / (c.COGS / c.Order_Quantity) < 1 / 0.75
g = c.groupby(["B", "low"]).agg(rev=("Order_Total", "sum"), prof=("Profit_Per_Order", "sum"), products=("Product_ID", "nunique"))
g["m"] = g.prof / g.rev
print(g.round(4))
def parts(b):
    r = g.loc[b]; s = r.rev[True] / r.rev.sum()
    return s, r.m[True], r.m[False], s * r.m[True] + (1 - s) * r.m[False]
sB, mLB, mHB, MB = parts(True)
sR, mLR, mHR, MR = parts(False)
gap = MB - MR
mix = (sB - sR) * ((mLB + mLR) / 2 - (mHB + mHR) / 2)
within_H = ((1 - sB) + (1 - sR)) / 2 * (mHB - mHR)
within_L = (sB + sR) / 2 * (mLB - mLR)
print(f"B margin {MB:.1%} vs rest {MR:.1%}, gap {gap*100:.2f} pts")
print(f"low-markup revenue share: B {sB:.1%} vs rest {sR:.1%}")
print(f"non-low margin: B {mHB:.1%} vs rest {mHR:.1%};  low margin: B {mLB:.1%} vs rest {mLR:.1%}")
print(f"N1a mix: {mix*100:.2f} pts ({mix/gap:.0%})   N1b within non-low: {within_H*100:.2f} pts ({within_H/gap:.0%})   within low: {within_L*100:.2f} pts ({within_L/gap:.0%})")

# Is N1b's gap more than chance? Permute Subcategory labels across non-low-markup products (B keeps 19 products).
import numpy as np
h = c[~c.low].groupby("Product_ID").agg(rev=("Order_Total", "sum"), prof=("Profit_Per_Order", "sum"), B=("B", "first"))
def gapf(lbl): return h.prof[lbl].sum() / h.rev[lbl].sum() - h.prof[~lbl].sum() / h.rev[~lbl].sum()
obs = gapf(h.B.values)
rng = np.random.default_rng(0)
null = np.array([gapf(rng.permutation(h.B.values)) for _ in range(10000)])
print(f"N1b permutation: observed {obs*100:.1f} pts, p(one-sided) = {(null <= obs).mean():.4f}")
# Is N1a's share gap more than chance? B has 12 of 31 low-markup products (P1 N1a4: p = 0.04 by product count).
