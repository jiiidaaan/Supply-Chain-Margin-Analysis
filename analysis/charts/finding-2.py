# Finding 2 (P2 N1): margin by Subcategory. Data/query as analysis/checks/P2/N1.py.
# Data: clean/cleaned/sales_orders.csv, product_master.csv (Subcategory only, C5). Run from project root. Completed only (C2).
import pandas as pd, matplotlib.pyplot as plt
so = pd.read_csv("clean/cleaned/sales_orders.csv")
pm = pd.read_csv("clean/cleaned/product_master.csv")[["Product_ID", "Subcategory"]]
c = so[so.is_completed].merge(pm, on="Product_ID")
s = c.groupby("Subcategory").agg(rev=("Order_Total", "sum"), prof=("Profit_Per_Order", "sum"))
m = (s.prof / s.rev * 100)
labels = [f"Subcategory {k}" for k in m.index]
values = list(m.values)
highlight = "Subcategory B"

GREY, ACCENT, INK = "#c8c8c8", "#1f5fa8", "#333333"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 11, "text.color": INK, "xtick.color": INK})
fig, ax = plt.subplots(figsize=(6, 3.2))
bars = ax.bar([l.replace("Subcategory ", "") for l in labels], values, width=0.6,
              color=[ACCENT if l == highlight else GREY for l in labels])
ax.bar_label(bars, labels=[f"{v:.1f}%" for v in values], padding=3)
ax.set_title("Subcategory B earns the lowest margin of the five", loc="left", fontsize=13, fontweight="bold", pad=16)
ax.margins(y=0.12)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.yaxis.set_visible(False)
ax.tick_params(axis="x", length=0)
fig.tight_layout()
fig.savefig(__file__.replace(".py", ".svg"))
