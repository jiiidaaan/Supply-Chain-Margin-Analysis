# P1 · N1a4: where the 42 low-markup products sit by Category and Subcategory.
# Data: clean/cleaned/sales_orders.csv, product_master.csv (Category/Subcategory only). Run from project root.
import pandas as pd, numpy as np
so = pd.read_csv("clean/cleaned/sales_orders.csv", parse_dates=["Order_Date"])
pm = pd.read_csv("clean/cleaned/product_master.csv")[["Product_ID", "Category", "Subcategory"]]  # labels only; no price/cost from here (C5)
c = so[so.is_completed].copy()
c["cogs_u"] = c.COGS / c.Order_Quantity
c["markup"] = c.Unit_Price / c.cogs_u
p = (c.groupby("Product_ID").agg(price=("Unit_Price", "first"), cogs_u=("cogs_u", "median"), markup=("markup", "median"),
     rev=("Order_Total", "sum")).reset_index().merge(pm, on="Product_ID"))
p["low"] = p.markup < 1 / 0.75
for col in ["Category", "Subcategory"]:
    t = p.groupby(col).agg(products=("low", "size"), low=("low", "sum"))
    t["low_share"] = t.low / t.products
    print(t.round(3)); 
    def chi2(lab, y):
        ct = pd.crosstab(lab, y).values; e = ct.sum(1, keepdims=True) * ct.sum(0) / ct.sum()
        return ((ct - e) ** 2 / e).sum()
    obs = chi2(p[col], p.low); rng = np.random.default_rng(0)
    perm = [chi2(p[col], rng.permutation(p.low.values)) for _ in range(5000)]
    print(col, f"permutation chi2 p = {np.mean(np.array(perm) >= obs):.3f}")
    # revenue view
    c2 = c.merge(p[["Product_ID", "low", col]], on="Product_ID")
    r = c2.groupby(col).apply(lambda d: d.loc[d.low, "Order_Total"].sum() / d.Order_Total.sum(), include_groups=False)
    print("low-markup revenue share by", col, r.round(3).to_dict())
print(f"overall low share {p.low.mean():.3f}")
