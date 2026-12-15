# Exploration

## Sources

- `sales_orders`: `data/sales_orders.csv` (first line blank; header on line 2)
- `procurement_orders`: `data/procurement_orders.csv`
- `customer_master`: `data/customer_master.csv`
- `product_master`: `data/product_master.csv`
- `supplier_master`: `data/supplier_master.csv`

Column descriptions: `data/data_dictionary.csv` (reference only, not a source table; first line blank).

## Candidates

Profiled with `analysis/checks/profile.py` (reads `clean/cleaned/`). Revenue and margin are calculated on Completed orders only (C2). Trends drop Sep 2024 (C11). Margin = Σ Profit_Per_Order / Σ Order_Total.

| ID | Kind | Pattern | Size and reach | Status |
|---|---|---|---|---|
| P1 | concentration | 42 of 200 products (priced below 1.33× their unit COGS) held all 1,346 loss-making orders and earned a 3.6% margin, against 43.2% on the other 158 products, Jan 2022–Sep 2024 | −39.6 pts margin · 17.8% of completed revenue, 3,520 orders, 100% of loss orders | picked |
| P2 | segment | Subcategory B margin was 27.2% vs 38.0% for subcategories A, C, D and E, Jan 2022–Sep 2024 | −10.8 pts · 17.0% of completed revenue, 2,652 orders | picked |
| P3 | segment | Sport and Apparel margin was 29.9% vs 38.4% for the other five categories, Jan 2022–Sep 2024 | −8.5 pts · 25.8% of completed revenue, 4,732 orders | not picked |
| P4 | trend | Beauty revenue was 575k in Jan–Aug 2024, down 11.7% from 652k in Jan–Aug 2023; the other six categories together fell 1.2% | −11.7% vs −1.2% · 18% of revenue | not picked |
| P5 | trend | Margin was 35.1% in Apr–Aug 2024 vs 36.4% in Jan 2022–Mar 2024 | −1.3 pts · all 16,557 completed orders in full months | not picked |
| P6 | segment | Suppliers in the East region delivered 67.8% of POs after the planned date vs 60.5% for the other regions, Jan 2021–Apr 2024 | +7.3 pts · 338 of 2,000 POs, 17 of 100 suppliers | not picked |

- **P1**: the 1.33× cut is break-even at the 25% maximum discount (1 / 0.75). Every product above it has zero loss orders. Every unit price and COGS is fixed per product (C5), so this is about where prices are set, not about discounting alone. It is the clearest signal in the data.
- **P2**: overlaps P1, but only partly. With the low-markup products removed, B still earns 36.2% against 44.4% for the rest, so a gap of its own remains.
- **P3**: mostly the same as P1. Sport and Apparel carry 19 of the 42 low-markup products. With those products removed, the gap shrinks to 41.2% vs 43.8%.
- **P4**: may be noise. Other categories swing between −7.5% and +5.3% year on year (Food −7.5% in 2024), and Beauty's drop splits into 7% fewer orders and a 5% lower average order value.
- **P5**: may be noise. The April 2024 cut was chosen after looking at the data. All five months sit below the 36.2% monthly mean, but each is only about 1 sd (1.0 pt) below it.
- **P6**: may be noise. East is the highest of five regions (z = 2.5, among about 25 procurement splits checked), and the spread across suppliers (sd 0.124) is barely above binomial noise (0.109).
- **Revisit next time**: the user wants P4, P5 and P6 explored further in a later `/explore` rerun ("Explain more"). Test them against noise first.
- **Not candidates**: late shipping (79.6% of orders) is uniform across every split: mode, carrier, country, industry, segment, category, weekday, lead time, quantity. With nothing to compare against, it can't be a candidate. Customer and product revenue concentration is flat from year to year (top 10% of customers held 17.7% → 17.5% → 16.5%), and cancellation rate has no segment or trend gap.

## Picked

### P1 · Low-markup products hold every loss

Problem statement: The 42 of 200 products priced below 1.33× their unit COGS held all 1,346 loss-making completed orders and earned a 3.6% margin in Jan 2022–Sep 2024, against 43.2% on the other 158 products.
Tree: [trees/P1.md](trees/P1.md)

### P2 · Subcategory B margin

Problem statement: Subcategory B earned a 27.2% margin on completed orders in Jan 2022–Sep 2024, against 38.0% for subcategories A, C, D and E.
Tree: [trees/P2.md](trees/P2.md)
