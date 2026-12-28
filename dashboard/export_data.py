"""Turn the cleaned CSVs into the JSON the dashboard reads. Run from anywhere: python dashboard/export_data.py"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "clean" / "cleaned"
OUT = ROOT / "dashboard" / "src" / "data.json"


def days_late(actual, planned):
    """Whole days after the planned date; 0 when on time or early."""
    return (pd.to_datetime(actual) - pd.to_datetime(planned)).dt.days.clip(lower=0)


def table(df):
    return {"columns": list(df.columns), "rows": df.values.tolist()}


def main():
    sales = pd.read_csv(CLEAN / "sales_orders.csv")
    purchases = pd.read_csv(CLEAN / "procurement_orders.csv")
    customers = pd.read_csv(CLEAN / "customer_master.csv").set_index("Customer_ID")
    products = pd.read_csv(CLEAN / "product_master.csv")
    suppliers = pd.read_csv(CLEAN / "supplier_master.csv")

    # Price and cost come from sales_orders only (C5); country is the only customer geography (C6).
    orders = pd.DataFrame({
        "month": sales["Order_Date"].str[:7],
        "product": sales["Product_ID"],
        "segment": sales["Customer_ID"].map(customers["Market_Segment"]),
        "country": sales["Customer_ID"].map(customers["Country"]),
        "carrier": sales["Shipping_Carrier"],
        "mode": sales["Shipping_Mode"],
        "status": sales["Order_Status"],
        "revenue": sales["Order_Total"].round(4),
        "profit": sales["Profit_Per_Order"].round(4),
        "discount": sales["Discount"],
        "daysLate": days_late(sales["Shipping_Date_Actual"], sales["Shipping_Date_Scheduled"]),
    })
    # Lateness uses the purchase order dates, not the supplier table's stated rate, which contradicts them (C8).
    pos = pd.DataFrame({
        "placed": purchases["Order_Date"].str[:7],
        "due": purchases["Delivery_Date_Planned"].str[:7],
        "supplier": purchases["Supplier_ID"],
        "cost": purchases["Total_Cost"].round(4),
        "daysLate": days_late(purchases["Delivery_Date_Actual"], purchases["Delivery_Date_Planned"]),
    })
    data = {
        "orders": table(orders),
        "purchases": table(pos),
        "products": table(pd.DataFrame({
            "id": products["Product_ID"], "name": products["Product_Name"], "category": products["Category"]})),
        "suppliers": table(pd.DataFrame({
            "id": suppliers["Supplier_ID"], "name": suppliers["Supplier_Name"], "region": suppliers["Region"],
            "preferred": suppliers["Preferred_Supplier_Flag"].map({1: "Preferred", 0: "Not preferred"})})),
    }
    OUT.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
