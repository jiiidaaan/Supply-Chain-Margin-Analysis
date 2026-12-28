"""Headline figures worked out from the raw CSVs in data/, sharing no code with clean/ or analysis/."""
import csv
import math
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import mean, median

DATA = Path(__file__).resolve().parent.parent / "data"
BREAK_EVEN = 1 / 0.75  # markup at which the maximum 25% discount sells exactly at cost


def read(name):
    with open(DATA / f"{name}.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if line.strip()))


def pct(x, places=1):
    return f"{x * 100:.{places}f}%"


def times(x):
    return f"{x:.2f}×"


def margin(orders):
    """Profit over revenue, rebuilt from price, discount, quantity and cost."""
    revenue = sum(o["revenue"] for o in orders)
    return (revenue - sum(o["cogs"] for o in orders)) / revenue


def slope(points):
    """Least-squares slope of y on x, allowing B products their own level: points are (x, y, is_b)."""
    top = bottom = 0
    for flag in (True, False):
        group = [(x, y) for x, y, b in points if b == flag]
        mx, my = mean(x for x, _ in group), mean(y for _, y in group)
        top += sum((x - mx) * (y - my) for x, y in group)
        bottom += sum((x - mx) ** 2 for x, _ in group)
    return top / bottom


def figures():
    sales, catalogue = read("sales_orders"), {p["Product_ID"]: p for p in read("product_master")}
    done = []
    for r in sales:
        if r["Order_Status"] != "Completed":
            continue
        qty, price, disc, cogs = (float(r[k]) for k in ("Order_Quantity", "Unit_Price", "Discount", "COGS"))
        done.append({"id": r["Product_ID"], "price": price, "disc": disc, "cogs": cogs, "cost": cogs / qty,
                     "list": price * qty, "revenue": price * (1 - disc) * qty,
                     "sub": catalogue[r["Product_ID"]]["Subcategory"], "cat": catalogue[r["Product_ID"]]["Category"]})

    by_product = defaultdict(list)
    for o in done:
        by_product[o["id"]].append(o)
    products = {}
    for pid, orders in by_product.items():
        price, cost = median(o["price"] for o in orders), median(o["cost"] for o in orders)
        products[pid] = {"price": price, "cost": cost, "low": price / cost < BREAK_EVEN,
                         "sub": orders[0]["sub"], "cat": orders[0]["cat"]}
    for o in done:
        o["low"] = products[o["id"]]["low"]

    low, rest = [o for o in done if o["low"]], [o for o in done if not o["low"]]
    in_b, not_b = [o for o in done if o["sub"] == "B"], [o for o in done if o["sub"] != "B"]
    losses = [o for o in done if o["revenue"] < o["cogs"] - 1e-9]

    def low_share(orders):
        return sum(o["revenue"] for o in orders if o["low"]) / sum(o["revenue"] for o in orders)

    # Low-markup products against regular products in the same category and subcategory.
    peers = defaultdict(list)
    for p in products.values():
        if not p["low"]:
            peers[p["cat"], p["sub"]].append(p["cost"])
    low_vs_peers = [p["cost"] / median(peers[p["cat"], p["sub"]])
                    for p in products.values() if p["low"] and peers.get((p["cat"], p["sub"]))]

    # Regular products against regular products outside B in the same category.
    regular = [p for p in products.values() if not p["low"]]
    cats = defaultdict(list)
    for p in regular:
        if p["sub"] != "B":
            cats[p["cat"]].append(p)
    rel, passed = [], []  # passed: log cost and log markup against peers, as analysis/README.md defines pass-through
    for p in regular:
        if p["cat"] in cats:
            rel.append((p["cost"] / median(q["cost"] for q in cats[p["cat"]]),
                        p["price"] / median(q["price"] for q in cats[p["cat"]]), p["sub"] == "B"))
            markup = median(q["price"] / q["cost"] for q in cats[p["cat"]])
            passed.append((math.log(rel[-1][0]), math.log(p["price"] / p["cost"] / markup), p["sub"] == "B"))

    region = {s["Supplier_ID"]: s["Region"] for s in read("supplier_master")}
    po_late = defaultdict(list)
    for r in read("procurement_orders"):
        late = date.fromisoformat(r["Delivery_Date_Actual"]) > date.fromisoformat(r["Delivery_Date_Planned"])
        po_late[region[r["Supplier_ID"]] == "East"].append(late)

    no_discount = sum(o["list"] for o in low)
    figs = {
        "products": str(len(products)),
        "low products": str(sum(p["low"] for p in products.values())),
        "other products": str(sum(not p["low"] for p in products.values())),
        "low margin": pct(margin(low)),
        "other margin": pct(margin(rest)),
        "other margin, whole": pct(margin(rest), 0),
        "loss orders": f"{len(losses):,}",
        "loss orders outside the low products": str(sum(not o["low"] for o in losses)),
        "low average discount": pct(mean(o["disc"] for o in low)),
        "other average discount": pct(mean(o["disc"] for o in rest)),
        "maximum discount": pct(max(o["disc"] for o in done), 0),
        "low margin without discounts": pct((no_discount - sum(o["cogs"] for o in low)) / no_discount),
        "low loss orders without discounts": str(sum(o["list"] < o["cogs"] - 1e-9 for o in low)),
        "B margin": pct(margin(in_b)),
        "not-B margin": pct(margin(not_b)),
        "B low share": pct(low_share(in_b), 0),
        "not-B low share": pct(low_share(not_b), 0),
        "B regular margin": pct(margin([o for o in in_b if not o["low"]])),
        "not-B regular margin": pct(margin([o for o in not_b if not o["low"]])),
        "low cost vs peers": times(median(low_vs_peers)),
        "B cost vs peers": times(median(c for c, _, b in rel if b)),
        "B price vs peers": times(median(p for _, p, b in rel if b)),
        "B cost above peers": pct(median(c for c, _, b in rel if b) - 1, 0),
        "B price above peers": pct(median(p for _, p, b in rel if b) - 1, 0),
        "price pass-through": pct(1 + slope(passed), 0),
        "orders shipped late": pct(mean(
            date.fromisoformat(r["Shipping_Date_Actual"]) > date.fromisoformat(r["Shipping_Date_Scheduled"])
            for r in sales)),
        "East POs late": pct(mean(po_late[True])),
        "other POs late": pct(mean(po_late[False])),
    }
    for s in "ABCDE":
        figs[f"{s} margin"] = pct(margin([o for o in done if o["sub"] == s]))
    return figs
