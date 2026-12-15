# P1 · N1a1 / N1a2: are low-markup products under-priced or over-costed vs peers in the same Category x Subcategory?
# Data: clean/cleaned/sales_orders.csv, product_master.csv (Category/Subcategory only). Run from project root. Completed only (C2).
import pandas as pd, numpy as np
so = pd.read_csv("clean/cleaned/sales_orders.csv", parse_dates=["Order_Date"])
pm = pd.read_csv("clean/cleaned/product_master.csv")[["Product_ID", "Category", "Subcategory"]]  # labels only; no price/cost from here (C5)
c = so[so.is_completed].copy()
c["cogs_u"] = c.COGS / c.Order_Quantity
c["markup"] = c.Unit_Price / c.cogs_u
p = (c.groupby("Product_ID").agg(price=("Unit_Price", "first"), cogs_u=("cogs_u", "median"), markup=("markup", "median"),
     rev=("Order_Total", "sum")).reset_index().merge(pm, on="Product_ID"))
p["low"] = p.markup < 1 / 0.75
peer = p[~p.low].groupby(["Category", "Subcategory"]).agg(peer_price=("price", "median"), peer_cogs=("cogs_u", "median"), n_peer=("price", "size"))
x = p.merge(peer, on=["Category", "Subcategory"], how="left")
x["price_rel"] = x.price / x.peer_price
x["cogs_rel"] = x.cogs_u / x.peer_cogs
L = x[x.low & x.n_peer.notna()]
print(f"low products with peers: {len(L)} of {x.low.sum()}")
print(L[["price_rel", "cogs_rel"]].describe().round(3))
# log-markup gap vs peer median markup = log(price_rel) - log(cogs_rel)
gap = np.log(L.price_rel) - np.log(L.cogs_rel)
print(f"mean log-markup gap {gap.mean():.3f}: from low price {np.log(L.price_rel).mean():.3f}, from high COGS {-np.log(L.cogs_rel).mean():.3f}")
print(f"share from price {np.log(L.price_rel).mean()/gap.mean():.0%}, from COGS {-np.log(L.cogs_rel).mean()/gap.mean():.0%}")
# whole-population view: what separates low from rest
R = x[~x.low]
for col in ["price", "cogs_u"]:
    print(f"{col}: low median {x[x.low][col].median():.1f} vs rest {R[col].median():.1f}")
print("corr(log price, log cogs) all products:", round(np.corrcoef(np.log(p.price), np.log(p.cogs_u))[0, 1], 3))
print(p.markup.describe().round(3))
