"""Profile the cleaned supply-chain tables for /explore.

Data: clean/cleaned/*.csv (cleaned copies; see clean/CLEAN-LOG.md).
Rules honoured from CLEAN-LOG:
  C2  revenue/profit metrics use is_completed only; delivery metrics use all rows
  C4  Launch_Date not used
  C5  margin/price from sales_orders only
  C6  Country is the only customer geography used
  C11 sales trends drop Sep 2024; procurement trends drop Apr 2024
  C12 group by ID, never name
Run from the project root: python3 analysis/checks/profile.py
"""
import pandas as pd
import numpy as np

DATA = "clean/cleaned"
pd.set_option("display.width", 200, "display.max_columns", 30, "display.max_rows", 200)

so = pd.read_csv(f"{DATA}/sales_orders.csv", parse_dates=["Order_Date", "Shipping_Date_Scheduled", "Shipping_Date_Actual"])
po = pd.read_csv(f"{DATA}/procurement_orders.csv", parse_dates=["Order_Date", "Delivery_Date_Planned", "Delivery_Date_Actual"])
cu = pd.read_csv(f"{DATA}/customer_master.csv")
pr = pd.read_csv(f"{DATA}/product_master.csv")
su = pd.read_csv(f"{DATA}/supplier_master.csv")
su["Certification_Level"] = su["Certification_Level"].fillna("None")

s = so.merge(cu[["Customer_ID", "Industry", "Market_Segment", "Country"]], on="Customer_ID") \
      .merge(pr[["Product_ID", "Category", "Subcategory"]], on="Product_ID")
s["month"] = s["Order_Date"].dt.to_period("M")
s["year"] = s["Order_Date"].dt.year
s["late"] = (s["Delivery_Status"] == "Late").astype(int)
s["revenue"] = s["Order_Total"]
s["ship_delay"] = (s["Shipping_Date_Actual"] - s["Shipping_Date_Scheduled"]).dt.days
s["sched_lead"] = (s["Shipping_Date_Scheduled"] - s["Order_Date"]).dt.days
s["loss"] = (s["Profit_Per_Order"] < 0).astype(int)
s["cancelled"] = (s["Order_Status"] == "Cancelled").astype(int)
c = s[s["is_completed"]]                       # C2
full = s[s["month"] < pd.Period("2024-09")]    # C11
cfull = full[full["is_completed"]]


def h(t):
    print(f"\n{'=' * 8} {t} {'=' * 8}")


def margin(g):
    return g["Profit_Per_Order"].sum() / g["revenue"].sum()


h("sales: overall")
print(len(s), "orders;", len(c), "completed")
print("revenue", round(c.revenue.sum()), "profit", round(c.Profit_Per_Order.sum()), "margin", round(margin(c), 4))
print("late rate (all)", round(s.late.mean(), 4), "cancel rate", round(s.cancelled.mean(), 4))
print(s[["Order_Quantity", "Unit_Price", "Discount", "VAT_Rate", "ship_delay", "sched_lead", "revenue", "Profit_Per_Order"]].describe().T)

CATS = ["Order_Status", "Shipping_Mode", "Shipping_Carrier", "Industry", "Market_Segment", "Country", "Category", "Subcategory"]
for col in CATS:
    h(f"sales split by {col}")
    g = s.groupby(col).agg(orders=("Order_ID", "size"), late=("late", "mean"), delay=("ship_delay", "mean"),
                           cancel=("cancelled", "mean"), disc=("Discount", "mean"), qty=("Order_Quantity", "mean"))
    gc = c.groupby(col).apply(lambda x: pd.Series({"rev": x.revenue.sum(), "margin": margin(x),
                                                   "loss_rate": x.loss.mean(), "aov": x.revenue.mean()}), include_groups=False)
    g = g.join(gc)
    g["rev_share"] = g["rev"] / g["rev"].sum()
    print(g.round(4).sort_values("orders", ascending=False))

h("monthly trend (full months only)")
m = full.groupby("month").agg(orders=("Order_ID", "size"), late=("late", "mean"), cancel=("cancelled", "mean"),
                              disc=("Discount", "mean"), qty=("Order_Quantity", "mean"))
mc = cfull.groupby("month").apply(lambda x: pd.Series({"rev": x.revenue.sum(), "margin": margin(x)}), include_groups=False)
print(m.join(mc).round(4))

h("quarterly / yearly trend")
full_q = full.assign(q=full.Order_Date.dt.to_period("Q"))
q = full_q.groupby("q").agg(orders=("Order_ID", "size"), late=("late", "mean"), cancel=("cancelled", "mean"),
                            disc=("Discount", "mean"))
qc = full_q[full_q.is_completed].groupby("q").apply(lambda x: pd.Series({"rev": x.revenue.sum(), "margin": margin(x),
                                                                         "loss": x.loss.mean()}), include_groups=False)
print(q.join(qc).round(4))

h("trend by category: yearly margin and revenue (Jan-Aug each year for like-for-like)")
lfl = cfull[cfull.Order_Date.dt.month <= 8]
for col in ["Category", "Country", "Industry", "Shipping_Carrier", "Market_Segment"]:
    t = lfl.groupby([col, "year"]).apply(lambda x: pd.Series({"rev": x.revenue.sum(), "margin": margin(x)}), include_groups=False).unstack()
    print(t.round(3))

h("relationships")
c2 = c.copy()
c2["disc_band"] = pd.cut(c2.Discount, [-0.001, 0.05, 0.1, 0.15, 0.2, 0.25, 1])
print(c2.groupby("disc_band", observed=True).apply(lambda x: pd.Series({"n": len(x), "margin": margin(x), "loss": x.loss.mean(),
                                                                        "qty": x.Order_Quantity.mean()}), include_groups=False).round(4))
s2 = s.copy()
s2["qty_band"] = pd.cut(s2.Order_Quantity, [0, 2, 5, 10, 20, 1000])
print(s2.groupby("qty_band", observed=True).agg(n=("Order_ID", "size"), late=("late", "mean"), cancel=("cancelled", "mean"), disc=("Discount", "mean")).round(4))
print(s.groupby("sched_lead").agg(n=("Order_ID", "size"), late=("late", "mean"), delay=("ship_delay", "mean")).round(4))
print(s.groupby(s.Order_Date.dt.dayofweek).agg(n=("Order_ID", "size"), late=("late", "mean")).round(4))
# per-product unit margin (COGS per unit fixed per product per C5)
pp = c.groupby("Product_ID").apply(lambda x: pd.Series({"rev": x.revenue.sum(), "profit": x.Profit_Per_Order.sum(),
                                                         "price": x.Unit_Price.iloc[0], "cogs_u": (x.COGS / x.Order_Quantity).iloc[0]}),
                                   include_groups=False)
pp["margin"] = pp.profit / pp.rev
pp["markup"] = pp.price / pp.cogs_u
print("product margin distribution\n", pp.margin.describe().round(3))
print("products with negative total profit:", (pp.profit < 0).sum(), "of", len(pp),
      "| their share of completed revenue:", round(pp.loc[pp.profit < 0, "rev"].sum() / pp.rev.sum(), 4),
      "| their loss:", round(pp.loc[pp.profit < 0, "profit"].sum()))
print("markup bands\n", pd.cut(pp.markup, [0, 1, 1.1, 1.25, 1.5, 2, 100]).value_counts().sort_index())
print("loss orders by product markup<1.25:", c.merge(pp[["markup"]], left_on="Product_ID", right_index=True)
      .assign(lowmk=lambda d: d.markup < 1.25).groupby("lowmk").loss.agg(["size", "mean", "sum"]))

h("concentration")
for key in ["Customer_ID", "Product_ID"]:
    for yr in [2022, 2023, 2024]:
        x = lfl[lfl.year == yr].groupby(key).revenue.sum().sort_values(ascending=False)
        n = len(x)
        print(key, yr, "n", n, "top10% share", round(x.head(max(1, n // 10)).sum() / x.sum(), 4),
              "top20 share", round(x.head(20).sum() / x.sum(), 4))
    tot = c.groupby(key).agg(rev=("revenue", "sum"), profit=("Profit_Per_Order", "sum")).sort_values("profit", ascending=False)
    print(key, "top10% of profit share", round(tot.profit.head(len(tot) // 10).sum() / tot.profit.sum(), 4),
          "bottom10% profit", round(tot.profit.tail(len(tot) // 10).sum()))

h("procurement")
p = po.merge(su, on="Supplier_ID").merge(pr[["Product_ID", "Category"]], left_on="Raw_Material_ID", right_on="Product_ID")
p["delay"] = (p.Delivery_Date_Actual - p.Delivery_Date_Planned).dt.days
p["late"] = (p.delay > 0).astype(int)
p["lead_planned"] = (p.Delivery_Date_Planned - p.Order_Date).dt.days
p["lead_actual"] = (p.Delivery_Date_Actual - p.Order_Date).dt.days
p["q"] = p.Order_Date.dt.to_period("Q")
p["year"] = p.Order_Date.dt.year
print(p[["Order_Quantity", "Unit_Cost", "Total_Cost", "delay", "lead_planned", "lead_actual"]].describe().T)
print("late rate", round(p.late.mean(), 4))
for col in ["Country", "Region", "Certification_Level", "Preferred_Supplier_Flag", "Category"]:
    print(p.groupby(col).agg(n=("PO_ID", "size"), late=("late", "mean"), delay=("delay", "mean"), lead=("lead_planned", "mean"),
                             spend=("Total_Cost", "sum"), ucost=("Unit_Cost", "mean")).round(3))
pf = p[p.Order_Date < "2024-04-01"]
print(pf.groupby("q").agg(n=("PO_ID", "size"), late=("late", "mean"), delay=("delay", "mean"), spend=("Total_Cost", "sum")).round(3))
print(p.groupby("lead_planned").agg(n=("PO_ID", "size"), late=("late", "mean"), delay=("delay", "mean")).round(3))
sp = p.groupby("Supplier_ID").agg(n=("PO_ID", "size"), late=("late", "mean"), spend=("Total_Cost", "sum")).sort_values("spend", ascending=False)
print("supplier spend top10 share", round(sp.spend.head(10).sum() / sp.spend.sum(), 4), "| late rate dist", sp.late.describe().round(3).to_dict())
for yr in [2021, 2022, 2023]:
    x = p[p.year == yr].groupby("Supplier_ID").Total_Cost.sum().sort_values(ascending=False)
    print(yr, "top10 suppliers spend share", round(x.head(10).sum() / x.sum(), 4), "n suppliers", len(x))

# ---------------------------------------------------------------- candidate checks
h("candidate checks")
# Product markup = Unit_Price / COGS-per-unit (both fixed per product, C5). Below 1/(1-0.25) = 1.33x
# the 25% max discount can push an order below cost, so 1.33x is the break-even cut.
c3 = c.copy()                                  # completed, Jan 2022 - 26 Sep 2024
c3["markup"] = c3.Unit_Price / (c3.COGS / c3.Order_Quantity)
c3["low"] = c3.markup < 1 / 0.75
pm = c3.groupby("Product_ID").agg(cat=("Category", "first"), low=("low", "first"))
print("low-markup products", pm.low.sum(), "of", len(pm)); print(pm.groupby("cat").low.agg(["size", "sum"]))
for k, g in c3.groupby("low"):
    print("low" if k else "rest", "orders", len(g), "rev share", round(g.revenue.sum() / c3.revenue.sum(), 4),
          "margin", round(margin(g), 4), "loss orders", g.loss.sum(),
          "loss value", round(g.loc[g.loss == 1, "Profit_Per_Order"].sum()))
print("loss orders total", c3.loss.sum(), "loss value total", round(c3.loc[c3.loss == 1, "Profit_Per_Order"].sum()))
for col, seg in [("Category", ["Sport", "Apparel"]), ("Subcategory", ["B"])]:
    for lbl, d in [("all", c3), ("excl low-markup", c3[~c3.low])]:
        a, b = d[d[col].isin(seg)], d[~d[col].isin(seg)]
        print(col, seg, lbl, "seg margin", round(margin(a), 4), "rest", round(margin(b), 4),
              "seg rev share", round(a.revenue.sum() / d.revenue.sum(), 4), "orders", len(a))
    print(c3[~c3.low].groupby(col).apply(margin, include_groups=False).round(4).to_dict())

# Margin trend: Apr-Aug 2024 vs Jan 2022-Mar 2024 (full months, C11)
cf = cfull.copy()
cf["markup"] = cf.Unit_Price / (cf.COGS / cf.Order_Quantity)
cf["per"] = np.where(cf.Order_Date >= "2024-04-01", "Apr-Aug 2024", "Jan 2022-Mar 2024")
print(cf.groupby("per").apply(lambda x: pd.Series({"orders": len(x), "margin": margin(x), "disc": x.Discount.mean(),
      "low_mk_rev_share": x.loc[x.markup < 1 / 0.75, "revenue"].sum() / x.revenue.sum()}), include_groups=False).round(4))
mm = cf.groupby("month").apply(margin, include_groups=False)
print("monthly margin mean", round(mm.mean(), 4), "sd", round(mm.std(), 4), "last 5", mm.tail(5).round(4).tolist())

# Category revenue, Jan-Aug each year (like-for-like); year-on-year swings as noise baseline
cr = lfl.groupby(["Category", "year"]).agg(orders=("Order_ID", "size"), rev=("revenue", "sum"), aov=("revenue", "mean")).unstack()
print(cr.round(1))
yoy = cr["rev"].pct_change(axis=1)
print("rev change by category\n", yoy.round(4))
print("total", lfl.groupby("year").revenue.sum().round(0).to_dict())

# Procurement: region late rate, East vs rest, and supplier spread vs binomial noise
e, o = p[p.Region == "East"].late, p[p.Region != "East"].late
z = (e.mean() - o.mean()) / np.sqrt(o.mean() * (1 - o.mean()) * (1 / len(e) + 1 / len(o)))
print("East", len(e), round(e.mean(), 4), "rest", len(o), round(o.mean(), 4), "z", round(z, 2),
      "suppliers", p[p.Region == "East"].Supplier_ID.nunique())
print("supplier late-rate sd", round(sp.late.std(), 4), "binomial sd at n=20", round(np.sqrt(p.late.mean() * (1 - p.late.mean()) / 20), 4))
