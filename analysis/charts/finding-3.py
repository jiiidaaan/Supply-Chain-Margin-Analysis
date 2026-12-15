# Finding 3 (P2 N1b1c): typical B regular product's unit COGS and price vs same-category peers.
# Data/query as analysis/checks/P2/N1b1a_N1b1b_N1b1c.py. Data: clean/cleaned/sales_orders.csv, product_master.csv
# (Category/Subcategory labels only, C5). Run from project root. Completed only (C2).
import pandas as pd, numpy as np, matplotlib.pyplot as plt
so = pd.read_csv("clean/cleaned/sales_orders.csv")
pm = pd.read_csv("clean/cleaned/product_master.csv")[["Product_ID", "Category", "Subcategory"]]
c = so[so.is_completed].copy()
c["cogs_u"] = c.COGS / c.Order_Quantity
p = (c.groupby("Product_ID").agg(price=("Unit_Price", "first"), cogs_u=("cogs_u", "median")).reset_index().merge(pm, on="Product_ID"))
p["markup"] = p.price / p.cogs_u
p = p[p.markup >= 1 / 0.75].copy()
p["B"] = p.Subcategory == "B"
peer = p[~p.B].groupby("Category").agg(peer_price=("price", "median"), peer_cogs=("cogs_u", "median"))
x = p.merge(peer, on="Category")
B = x[x.B]
labels = ["Unit cost", "Price"]
values = [np.median(B.cogs_u / B.peer_cogs), np.median(B.price / B.peer_price)]
highlight = "Unit cost"

GREY, ACCENT, INK = "#c8c8c8", "#1f5fa8", "#333333"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 11, "text.color": INK, "xtick.color": INK})
fig, ax = plt.subplots(figsize=(6, 3.2))
bars = ax.bar(labels, values, width=0.6, color=[ACCENT if l == highlight else GREY for l in labels])
ax.bar_label(bars, labels=[f"{v:.2f}×" for v in values], padding=3)
ax.axhline(1, color="#888888", lw=1, ls="--")
ax.annotate("Peers = 1.00×", xy=(0.5, 1), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=9, color="#666666", bbox=dict(fc="white", ec="none", pad=1))
ax.set_title("B products cost 73% more than their peers\nbut sell for only 21% more", loc="left", fontsize=13, fontweight="bold", pad=16)
ax.set_ylim(0, max(values) * 1.15)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.yaxis.set_visible(False)
ax.tick_params(axis="x", length=0)
fig.tight_layout()
fig.savefig(__file__.replace(".py", ".svg"))
