"""The dashboard's figures worked out from the raw CSVs in data/, sharing no code with clean/ or dashboard/."""
from datetime import date

from raw_figures import read

MONTHS = [f"{y}-{m:02}" for y in (2023, 2024) for m in range(1, 13) if (y, m) <= (2024, 8)]  # what the picker offers
LAST_PO_MONTH = "2024-03"


def ratio(top, bottom):
    return top / bottom if bottom else None


def average(values):
    values = list(values)
    return ratio(sum(values), len(values))


def late(actual, planned):
    return max(0, (date.fromisoformat(actual) - date.fromisoformat(planned)).days)


def load():
    customer = {c["Customer_ID"]: c for c in read("customer_master")}
    product = {p["Product_ID"]: p for p in read("product_master")}
    supplier = {s["Supplier_ID"]: s for s in read("supplier_master")}
    orders = []
    for r in read("sales_orders"):
        revenue = float(r["Unit_Price"]) * (1 - float(r["Discount"])) * float(r["Order_Quantity"])
        orders.append({
            "month": r["Order_Date"][:7], "product": r["Product_ID"], "category": product[r["Product_ID"]]["Category"],
            "segment": customer[r["Customer_ID"]]["Market_Segment"], "country": customer[r["Customer_ID"]]["Country"],
            "carrier": r["Shipping_Carrier"], "mode": r["Shipping_Mode"], "status": r["Order_Status"],
            "revenue": revenue, "profit": revenue - float(r["COGS"]), "discount": float(r["Discount"]),
            "late": late(r["Shipping_Date_Actual"], r["Shipping_Date_Scheduled"])})
    purchases = [{
        "placed": r["Order_Date"][:7], "due": r["Delivery_Date_Planned"][:7], "supplier": r["Supplier_ID"],
        "region": supplier[r["Supplier_ID"]]["Region"],
        "preferred": "Preferred" if supplier[r["Supplier_ID"]]["Preferred_Supplier_Flag"] == "1" else "Not preferred",
        "cost": float(r["Order_Quantity"]) * float(r["Unit_Cost"]),
        "late": late(r["Delivery_Date_Actual"], r["Delivery_Date_Planned"])} for r in read("procurement_orders")]
    return orders, purchases


def window(month):
    """The 12 months up to and including this one."""
    y, m = map(int, month.split("-"))
    ends = [y * 12 + m - 1 - i for i in range(11, -1, -1)]
    return [f"{e // 12}-{e % 12 + 1:02}" for e in ends]


def measures(orders, purchases, months):
    orders = [o for o in orders if o["month"] in months]
    done = [o for o in orders if o["status"] == "Completed"]
    out = {
        "revenue": sum(o["revenue"] for o in done),
        "margin": ratio(sum(o["profit"] for o in done), sum(o["revenue"] for o in done)),
        "onTimeShipping": average(o["late"] == 0 for o in orders),
        "cancellations": average(o["status"] == "Cancelled" for o in orders),
        "averageDiscount": average(o["discount"] for o in done),
        "lossOrders": sum(o["profit"] < -1e-9 for o in done),
        "shippingDaysLate": average(o["late"] for o in orders if o["late"]),
        "orderCount": len(orders),
    }
    known = max(months) <= LAST_PO_MONTH
    due = [p for p in purchases if p["due"] in months]
    out |= {
        "supplierOnTime": average(p["late"] == 0 for p in due) if known else None,
        "spend": sum(p["cost"] for p in purchases if p["placed"] in months) if known else None,
        "supplierDaysLate": average(p["late"] for p in due if p["late"]) if known else None,
        "purchasesDue": len(due) if known else None,
    }
    return out


def keep(rows, **filters):
    return [r for r in rows if all(r[k] == v for k, v in filters.items())]


def by(rows, key):
    return {k: keep(rows, **{key: k}) for k in sorted({r[key] for r in rows})}
