# P2 · N1b1 markup / N1b2 discount / N1b3 revenue mix, on non-low-markup products: Subcategory B vs A, C, D, E.
# Data: clean/cleaned/sales_orders.csv, product_master.csv (Subcategory only, C5). Run from project root. Completed only (C2).
# Low-markup (P1) = Unit_Price / (COGS / Order_Quantity) < 1/0.75; excluded here (held in N1a).
# Per order: margin = 1 - 1/(markup*(1-d)); profit = rev - COGS, rev = COGS*markup*(1-d).
import pandas as pd, numpy as np
so = pd.read_csv("clean/cleaned/sales_orders.csv")
pm = pd.read_csv("clean/cleaned/product_master.csv")[["Product_ID", "Subcategory"]]
c = so[so.is_completed].merge(pm, on="Product_ID")
c["B"] = c.Subcategory == "B"
c["markup"] = c.Unit_Price / (c.COGS / c.Order_Quantity)
h = c[c.markup >= 1 / 0.75].copy()
def margin(df, markup=None, d=None):
    mk = df.markup if markup is None else markup
    dd = df.Discount if d is None else d
    rev = df.COGS * mk * (1 - dd)
    return (rev - df.COGS).sum() / rev.sum()
B, R = h[h.B], h[~h.B]
mB, mR = margin(B), margin(R)
gap = mB - mR
print(f"actual (recomputed): B {mB:.1%} vs rest {mR:.1%}, gap {gap*100:.2f} pts")

# N1b1 markup
cw = lambda df: np.exp(np.average(np.log(df.markup), weights=df.COGS))  # COGS-weighted geometric mean markup
print(f"\nN1b1 COGS-weighted geo-mean markup: B {cw(B):.3f}x vs rest {cw(R):.3f}x")
prodmk = h.groupby(["Product_ID", "B"]).markup.first().reset_index()
print("product markup medians:", prodmk.groupby("B").markup.median().round(3).to_dict(), " n:", prodmk.groupby("B").size().to_dict())
mB_mk = margin(B, markup=B.markup * cw(R) / cw(B))  # B's markup scaled to the rest's level, B's own discounts
print(f"B at rest's markup level: {mB_mk:.1%} -> closes {(mB_mk - mB)*100:.2f} of {-gap*100:.2f} pts ({(mB_mk - mB)/-gap:.0%})")
print(f"margin at zero discount: B {margin(B, d=0):.1%} vs rest {margin(R, d=0):.1%}")

# N1b2 discount
print(f"\nN1b2 discount mean: B {B.Discount.mean():.4f} vs rest {R.Discount.mean():.4f};"
      f" revenue-weighted: B {np.average(B.Discount, weights=B.Order_Total):.4f} vs rest {np.average(R.Discount, weights=R.Order_Total):.4f}")
mB_d = margin(B, d=R.Discount.mean())
mB_d0 = margin(B, d=B.Discount.mean())
print(f"B at rest's mean discount: {mB_d:.2%} vs at own mean discount {mB_d0:.2%} -> closes {(mB_d - mB_d0)*100:.2f} pts")

# N1b3 revenue mix across products
p = h.groupby(["Product_ID", "B"]).agg(rev=("Order_Total", "sum"), prof=("Profit_Per_Order", "sum")).reset_index()
p["m"] = p.prof / p.rev
for b in (True, False):
    q = p[p.B == b]
    print(f"\nN1b3 {'B' if b else 'rest'}: revenue-weighted {q.prof.sum()/q.rev.sum():.1%}, equal-weight {q.m.mean():.1%},"
          f" corr(rev, margin) {np.corrcoef(q.rev, q.m)[0,1]:.2f}, top-3 rev share {q.rev.nlargest(3).sum()/q.rev.sum():.1%}")
eq_gap = p[p.B].m.mean() - p[~p.B].m.mean()
print(f"equal-weight gap {eq_gap*100:.2f} pts vs revenue-weighted {gap*100:.2f} -> mix accounts for {(gap-eq_gap)*100:.2f} pts")
print("\nB non-low products:\n", p[p.B].sort_values("rev", ascending=False).round(3).to_string(index=False))
