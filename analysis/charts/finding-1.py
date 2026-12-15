# Finding 1 (P1 N1): margin of low-markup products vs the rest. Data/query as analysis/checks/P1/N1.py.
# Data: clean/cleaned/sales_orders.csv (run from project root). Completed only (C2).
import pandas as pd, matplotlib.pyplot as plt
so = pd.read_csv("clean/cleaned/sales_orders.csv")
c = so[so.is_completed].copy()
c["low"] = c.Unit_Price / (c.COGS / c.Order_Quantity) < 1 / 0.75
g = c.groupby("low").agg(rev=("Order_Total", "sum"), prof=("Profit_Per_Order", "sum"), n=("Product_ID", "nunique"))
m = (g.prof / g.rev * 100)
labels = [f"{g.n[True]} low-markup products", f"Other {g.n[False]} products"]
values = [m[True], m[False]]
highlight = labels[0]

GREY, ACCENT, INK = "#c8c8c8", "#1f5fa8", "#333333"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 11, "text.color": INK, "xtick.color": INK})
fig, ax = plt.subplots(figsize=(6, 3.2))
bars = ax.bar(labels, values, width=0.6, color=[ACCENT if l == highlight else GREY for l in labels])
ax.bar_label(bars, labels=[f"{v:.1f}%" for v in values], padding=3)
ax.set_title("42 low-markup products earn 3.6%,\nagainst 43% on the rest", loc="left", fontsize=13, fontweight="bold", pad=16)
ax.margins(y=0.12)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.yaxis.set_visible(False)
ax.tick_params(axis="x", length=0)
fig.tight_layout()
fig.savefig(__file__.replace(".py", ".svg"))
