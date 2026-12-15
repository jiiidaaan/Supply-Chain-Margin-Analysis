# Clean log: supply_chain_analysis

**Used for:** the Exploratory analysis in `analysis/EXPLORE.md` (every column of every source in scope)
**Sources:** `data/sales_orders.csv` (20,000 rows × 20), `data/procurement_orders.csv` (2,000 × 9), `data/customer_master.csv` (500 × 8), `data/product_master.csv` (200 × 10), `data/supplier_master.csv` (100 × 7). Kaggle dataset `ayodejiibrahimlateef/supply-chain-datasets`; looks synthetic.

## Columns checked

- sales_orders.Order_ID → C1
- sales_orders.Customer_ID → nothing found
- sales_orders.Product_ID → nothing found
- sales_orders.Order_Date → C4, C11
- sales_orders.Order_Status → C2
- sales_orders.Order_Quantity → nothing found
- sales_orders.Unit_Price → C5
- sales_orders.Discount → nothing found
- sales_orders.Shipping_Mode → C10
- sales_orders.Shipping_Carrier → nothing found
- sales_orders.Shipping_Date_Scheduled → C10
- sales_orders.Shipping_Date_Actual → C2
- sales_orders.Delivery_Status → nothing found
- sales_orders.Late_Delivery_Risk_Flag → nothing found
- sales_orders.VAT_Rate → C7
- sales_orders.COGS → C5
- sales_orders.Unit_Price_Effective → nothing found
- sales_orders.Order_Total → C2
- sales_orders.VAT_Amount → nothing found
- sales_orders.Profit_Per_Order → C2
- procurement_orders.PO_ID → nothing found
- procurement_orders.Supplier_ID → nothing found
- procurement_orders.Raw_Material_ID → C9
- procurement_orders.Order_Date → C11
- procurement_orders.Order_Quantity → nothing found
- procurement_orders.Unit_Cost → C9
- procurement_orders.Delivery_Date_Planned → C8
- procurement_orders.Delivery_Date_Actual → C8
- procurement_orders.Total_Cost → nothing found
- customer_master.Customer_ID → nothing found
- customer_master.Customer_Name → C12
- customer_master.Industry → nothing found
- customer_master.Market_Segment → nothing found
- customer_master.Country → C6
- customer_master.City → C6
- customer_master.Latitude → C6
- customer_master.Longitude → C6
- product_master.Product_ID → nothing found
- product_master.SKU → nothing found
- product_master.Product_Name → C12
- product_master.Category → nothing found
- product_master.Subcategory → nothing found
- product_master.Unit → nothing found
- product_master.Unit_Cost → C5
- product_master.Standard_Price → C5
- product_master.Launch_Date → C4
- product_master.Discontinuation_Date → C3
- supplier_master.Supplier_ID → nothing found
- supplier_master.Supplier_Name → C12
- supplier_master.Country → nothing found
- supplier_master.Region → nothing found
- supplier_master.On_Time_Delivery_Rate → C8
- supplier_master.Certification_Level → nothing found
- supplier_master.Preferred_Supplier_Flag → nothing found

Checked with no problem: all keys unique, no exact duplicate rows, no orphan keys in either direction, no blanks or stray whitespace outside C3, every date parses as YYYY-MM-DD, no shipment or delivery before its order, and Unit_Price_Effective, Order_Total, VAT_Amount, Profit_Per_Order and Total_Cost all match their formulas on every row. Delivery_Status and Late_Delivery_Risk_Flag agree on every row (Late = shipped 1–4 days after the scheduled date; 15,915 of 20,000, 79.6%). The 1,584 loss-making orders (7.9%) are real: discount pushes revenue below COGS.

## Entries

## C1 · sales_orders.csv has a blank first line · applied
- Finding: line 1 is empty and the header is on line 2, so a plain read takes the wrong header row. All 20,000 rows are affected (data_dictionary.csv has the same issue, but it isn't a source).
- Recommended fix: read with the header on line 2; the cleaned copy has the header on line 1.
- Decision: yes
- Rows affected: 20,000 of 20,000 (100%); header now on line 1, no rows lost.

## C2 · sales_orders: cancelled and pending orders carry revenue, profit and ship dates · applied
- Finding: 1,022 Cancelled (5.1%) and 1,998 Pending (10.0%) orders have full Order_Total, Profit_Per_Order and Shipping_Date_Actual, at the same averages as Completed orders (mean Order_Total 756 / 770 / 778).
- Recommended fix: keep all rows; add an `is_completed` flag (True for the 16,980 Completed). Revenue and profit metrics count Completed only; delivery metrics may use all rows.
- Decision: yes
- Rows affected: 16,980 of 20,000 (84.9%) flagged `is_completed` = True; 3,020 (15.1%) False. No rows dropped.

## C3 · product_master.Discontinuation_Date is empty for every product · caveat
- Finding: 200 of 200 rows (100%) blank.
- Effect: no product discontinuation can be studied; read it as "no product discontinued".

## C4 · sales_orders: 37% of orders are dated before their product's launch · applied
- Finding: 7,345 of 20,000 orders (36.7%) have Order_Date before product_master.Launch_Date (launches run Jan 2022–Dec 2023; sales start Jan 2022). All statuses affected (6,240 Completed).
- Recommended fix: keep the rows; add an `ordered_before_launch` flag. Treat Launch_Date as unreliable: don't use it for product-age or launch analyses.
- Decision: yes
- Rows affected: 7,345 of 20,000 (36.7%) flagged `ordered_before_launch`. No rows dropped.

## C5 · product_master prices and costs don't match what sales orders use · caveat
- Finding: each product has one fixed Unit_Price and one fixed COGS-per-unit in sales_orders, but neither matches its product_master row: Unit_Price ≠ Standard_Price on all 20,000 orders (ratio 0.06×–15.5×), COGS ≠ Quantity × Unit_Cost on all 20,000. Inside product_master, 58 of 200 products (29%) have Standard_Price below Unit_Cost.
- Effect: margin and price analysis must use the sales_orders figures; product_master Unit_Cost and Standard_Price describe nothing observed in the orders.

## C6 · customer_master geography fields contradict each other · caveat
- Finding: City is unrelated to Country — e.g. 42 customers in London sit in all 10 countries, only 7 in the UK; Sao Paulo, Seoul, Singapore, Toronto, Zurich, Amsterdam and New York appear under countries they aren't in. Latitude/Longitude are scattered worldwide even within one city (London latitudes −73 to 89).
- Effect: only one geography field can be used, never two together; Country is the closer fit for a "customer market" cut. Latitude/Longitude are unusable for location.

## C7 · sales_orders.VAT_Rate doesn't follow customer country · caveat
- Finding: each customer country carries 6–8 different VAT rates, including 0% (e.g. France: 0%, 10%, 18%, 20%, 22%…).
- Effect: VAT_Rate and VAT_Amount can't be explained by geography; treat them as order attributes only.

## C8 · supplier_master.On_Time_Delivery_Rate disagrees with the procurement orders · caveat
- Finding: stated rates average 80% (61–99%); the procurement orders show only 766 of 2,000 POs (38%) delivered on or before Delivery_Date_Planned, and the per-supplier correlation between stated and observed is −0.05.
- Effect: supplier punctuality analysis should use observed PO dates; the stated rate is a separate (unverified) attribute.

## C9 · procurement_orders.Raw_Material_ID holds finished-product IDs · caveat
- Finding: all 2,000 Raw_Material_ID values are PROD IDs from product_master; PO Unit_Cost is a median 0.40× of that product's Unit_Cost (0.02×–11×).
- Effect: procurement can be joined to products, but there is no bill of materials, so procurement cost can't be tied to sales COGS.

## C10 · sales_orders.Shipping_Mode doesn't change the schedule · caveat
- Finding: "Same Day", "Express", "Standard" and "Economy" all have Shipping_Date_Scheduled 1–6 days after the order (mean 3.5 days in every mode), and the same late rate (~80%).
- Effect: Shipping_Mode labels don't describe speed; a "Same Day" order is never shipped the same day.

## C11 · sales and procurement cover different periods, each ending in a partial one · caveat
- Finding: sales_orders run 1 Jan 2022–26 Sep 2024 (Sep 2024 has 501 orders vs ~600 a month); procurement_orders run 3 Jan 2021–14 Apr 2024 (Q2 2024 has 30 POs vs ~150 a quarter). Overlap: Jan 2022–Mar 2024 in full.
- Effect: trends must drop Sep 2024 (sales) and Apr 2024 (procurement), or compare like-for-like days; sales vs procurement comparisons only hold for Jan 2022–Mar 2024.

## C12 · customer, product and supplier names aren't unique · caveat
- Finding: 500 customers share 206 names (433 rows have a name used by another ID); 200 products share 178 names; 100 suppliers share 96 names.
- Effect: group and report by ID, never by name.
