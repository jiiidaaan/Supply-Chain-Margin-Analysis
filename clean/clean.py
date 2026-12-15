"""Rebuild clean/cleaned/ from the raw CSVs in data/. Each fix block cites its CLEAN-LOG.md entry."""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data"
OUT = ROOT / "clean" / "cleaned"

TABLES = ["sales_orders", "procurement_orders", "customer_master", "product_master", "supplier_master"]


def load(name, **kw):
    return pd.read_csv(RAW / f"{name}.csv", **kw)


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    # C1: sales_orders.csv has a blank first line; header is on line 2.
    sales = load("sales_orders", skiprows=1)

    procurement = load("procurement_orders")
    customers = load("customer_master")
    products = load("product_master")
    suppliers = load("supplier_master")

    # C2: Cancelled and Pending orders carry revenue and profit; flag Completed so
    # revenue/profit metrics can count Completed only. No rows dropped.
    sales["is_completed"] = sales["Order_Status"].eq("Completed")
    print(f"C2: {sales['is_completed'].sum()} flagged completed, {(~sales['is_completed']).sum()} not")

    # C4: orders dated before their product's Launch_Date; flag, keep the rows.
    launch = pd.to_datetime(sales["Product_ID"].map(products.set_index("Product_ID")["Launch_Date"]))
    sales["ordered_before_launch"] = pd.to_datetime(sales["Order_Date"]) < launch
    print(f"C4: {sales['ordered_before_launch'].sum()} flagged ordered_before_launch")

    tables = {
        "sales_orders": sales,
        "procurement_orders": procurement,
        "customer_master": customers,
        "product_master": products,
        "supplier_master": suppliers,
    }
    for name, df in tables.items():
        df.to_csv(OUT / f"{name}.csv", index=False)
        print(f"{name}: {len(df)} rows")


if __name__ == "__main__":
    main()
