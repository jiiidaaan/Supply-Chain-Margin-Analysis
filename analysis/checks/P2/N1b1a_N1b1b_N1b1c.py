# P2 · N1b1a markup by Category / N1b1b unit price vs same-category peers / N1b1c unit COGS vs same-category peers.
# Non-low-markup products only (low-markup held in N1a). Subcategory B vs A, C, D, E products in the same Category.
# Data: clean/cleaned/sales_orders.csv, product_master.csv (Category/Subcategory labels only, C5). Run from project root. Completed only (C2).
import pandas as pd, numpy as np
so = pd.read_csv("clean/cleaned/sales_orders.csv")
pm = pd.read_csv("clean/cleaned/product_master.csv")[["Product_ID", "Category", "Subcategory"]]
c = so[so.is_completed].copy()
c["cogs_u"] = c.COGS / c.Order_Quantity
p = (c.groupby("Product_ID").agg(price=("Unit_Price", "first"), cogs_u=("cogs_u", "median"), rev=("Order_Total", "sum"),
     prof=("Profit_Per_Order", "sum")).reset_index().merge(pm, on="Product_ID"))
p["markup"] = p.price / p.cogs_u
p = p[p.markup >= 1 / 0.75].copy()
p["B"] = p.Subcategory == "B"

# N1b1a: markup by Category, B vs rest
t = p.groupby(["Category", "B"]).agg(n=("markup", "size"), med_markup=("markup", "median"), rev=("rev", "sum"), prof=("prof", "sum"))
t["margin"] = t.prof / t.rev
print("N1b1a\n", t.round(3).unstack("B").to_string())
w = t.unstack("B")
cats = w.dropna().index
print("categories where B's median markup < rest's:", int((w.med_markup[True] < w.med_markup[False]).sum()), "of", w.med_markup[True].notna().sum())
# gap contribution by Category: B's revenue in cat × (B margin - rest margin in cat)
Bt = w.xs(True, axis=1, level=1) if False else None
contrib = (w.rev[True] * (w.margin[True] - w.margin[False])) / w.rev[True].sum()
print("within-category margin gap, contribution to B (pts):\n", (contrib * 100).round(2).to_string())
print(f"sum within-category: {contrib.sum()*100:.2f} pts of 8.2")

# N1b1b / N1b1c: price and unit COGS vs same-Category non-B (non-low) peers
peer = p[~p.B].groupby("Category").agg(peer_price=("price", "median"), peer_cogs=("cogs_u", "median"), peer_mk=("markup", "median"))
x = p.merge(peer, on="Category")
x["lp"] = np.log(x.price / x.peer_price); x["lc"] = np.log(x.cogs_u / x.peer_cogs)
for b in (True, False):
    q = x[x.B == b]
    print(f"\n{'B' if b else 'rest'} (n={len(q)}): price/peer median {np.exp(q.lp.median()):.2f}x (geo-mean {np.exp(q.lp.mean()):.2f}x),"
          f" unit COGS/peer median {np.exp(q.lc.median()):.2f}x (geo-mean {np.exp(q.lc.mean()):.2f}x)")
B_, R_ = x[x.B], x[~x.B]
dp = B_.lp.mean() - R_.lp.mean(); dc = B_.lc.mean() - R_.lc.mean(); dm = dp - dc
print(f"\nlog-markup gap B vs rest (same-category peers): {dm:.3f} = price {dp:.3f} - COGS {dc:.3f}")
print(f"share from lower price {dp/dm:.0%}, from higher unit COGS {-dc/dm:.0%}")
# Revenue-weighted version
wB = B_.rev; wR = R_.rev
dpw = np.average(B_.lp, weights=wB) - np.average(R_.lp, weights=wR); dcw = np.average(B_.lc, weights=wB) - np.average(R_.lc, weights=wR)
print(f"revenue-weighted: price {dpw:.3f}, COGS {dcw:.3f}; share price {dpw/(dpw-dcw):.0%}, COGS {-dcw/(dpw-dcw):.0%}")
# permutation on the B label within category for price and COGS
rng = np.random.default_rng(0)
def stat(lbl, col): return x[col][lbl].mean() - x[col][~lbl].mean()
lbl0 = x.B.values
for col in ("lp", "lc"):
    obs = stat(lbl0, col)
    null = []
    for _ in range(5000):
        l = lbl0.copy()
        for cat, idx in x.groupby("Category").indices.items(): l[idx] = rng.permutation(l[idx])
        null.append(stat(l, col))
    null = np.array(null)
    print(f"{col}: observed {obs:.3f}, two-sided p = {(np.abs(null) >= abs(obs)).mean():.3f}")

# Is B's low markup just "high-cost products get lower markups" everywhere? Regress log markup on log unit COGS
# (vs category peer) with a B flag, all non-low products.
X = np.column_stack([np.ones(len(x)), x.lc, x.B.astype(float)])
y = np.log(x.markup / x.peer_mk)
beta, *_ = np.linalg.lstsq(X, y, rcond=None)
res = y - X @ beta; s2 = res @ res / (len(y) - 3); se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
print(f"\nlog markup ~ log COGS-vs-peer + B: slope {beta[1]:.3f} (se {se[1]:.3f}), B {beta[2]:.3f} (se {se[2]:.3f})")
print(f"price pass-through of cost: {1+beta[1]:.2f}; B effect after cost: {np.exp(beta[2]):.2f}x markup")
