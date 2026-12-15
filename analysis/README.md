# Supply chain analysis: margin and loss drivers

## Result

**Prices don't keep up with product cost, and that causes every loss-making order and Subcategory B's weak margin.** Across products, unit price follows only about half of any difference in unit COGS (pass-through 0.49), so higher-cost products carry lower markups. Products whose markup falls below 1.33× go below cost under the standard 0–25% discount. Stakeholder version: [findings.pdf](findings.pdf).

This is an exploratory analysis, with no question set up front. Two Patterns were picked and explained:

- **P1:** The 42 of 200 products priced below 1.33× their unit COGS held all 1,346 loss-making completed orders and earned a 3.6% margin in Jan 2022–Sep 2024, against 43.2% on the other 158 products.
- **P2:** Subcategory B earned a 27.2% margin on completed orders in Jan 2022–Sep 2024, against 38.0% for subcategories A, C, D and E.

## Candidates

Profiled with [checks/profile.py](checks/profile.py), on the cleaned data in `clean/cleaned/`. Full notes are in [EXPLORE.md](EXPLORE.md).

| ID | Kind | Pattern | Status |
|---|---|---|---|
| P1 | concentration | 42 low-markup products: 3.6% margin vs 43.2%, all 1,346 loss orders | picked |
| P2 | segment | Subcategory B margin 27.2% vs 38.0% | picked |
| P3 | segment | Sport and Apparel margin 29.9% vs 38.4% | not picked: mostly P1 (19 of the 42 products; the gap shrinks to 41.2% vs 43.8% without them) |
| P4 | trend | Beauty revenue −11.7% in Jan–Aug 2024 vs 2023, against −1.2% for the rest | not picked: may be noise; revisit |
| P5 | trend | Margin 35.1% in Apr–Aug 2024 vs 36.4% before | not picked: may be noise (≈1 sd, post-hoc cut); revisit |
| P6 | segment | East-region suppliers 67.8% late POs vs 60.5% | not picked: may be noise (z = 2.5 among about 25 splits); revisit |

Not candidates: late shipping (79.6%) is uniform across every split; customer and product concentration and cancellation rate show no gap.

---

## P1 · Low-markup products hold every loss

Problem statement: The 42 of 200 products priced below 1.33× their unit COGS held all 1,346 loss-making completed orders and earned a 3.6% margin in Jan 2022–Sep 2024, against 43.2% on the other 158 products. Full tree: [trees/P1.md](trees/P1.md).

```mermaid
flowchart TD
  N1["Margin: low-markup vs other products"]
  N1 --> N1a["Markup (unit price ÷ unit COGS)"]
  N1 --> N1b["Discount depth"]
  N1 --> N1c["Revenue mix across products"]
  N1a --> N1a1["Unit price vs category/subcategory peers"]
  N1a --> N1a2["Unit COGS vs category/subcategory peers"]
  N1a --> N1a3["Price or unit COGS drift over time"]
  N1a --> N1a4["Low-markup products by category / subcategory"]
  N1a --> N1a5["Pricing policy (cost-plus rule, price-list history)"]
  N1a5 --> N1a5a["Distinct low-markup pricing group?"]
  N1a2 --> N1a2x["Supplier / procurement cost behind COGS"]
  N1a1 --> N1a1x["Introductory launch pricing"]
  N1b --> N1b1["Discount distribution: low-markup vs rest"]
  N1b --> N1b2["Discount by Market_Segment / Country"]
  N1b --> N1b3["Discount approval ignores product margin"]
  N1c --> N1c1["Revenue concentration in the lowest-markup products"]
  N1c --> N1c2["Low-markup revenue share over time"]

  classDef hypothesis fill:#eee,stroke:#999
  classDef confirmed fill:#d6ecd2,stroke:#5a5
  classDef ruledout fill:#f8c4c4,stroke:#c33
  class N1a5,N1a2x,N1a1x,N1b1,N1b2,N1b3,N1c1,N1c2 hypothesis
  class N1,N1a,N1a1,N1a2 confirmed
  class N1b,N1c,N1a3,N1a4,N1a5a ruledout
```

### How we got there

- **N1** margin, low-markup vs other products: 3.6% vs 43.2% (gap 39.7 pts), 42 products, all 1,346 loss orders, 17.8% of completed revenue ([check](checks/P1/N1.py))

  ![](charts/finding-1.svg)
- **N1a** markup (unit price ÷ unit COGS): 1.19× vs 2.02× before discount; giving low-markup products the rest's markup closes 39.7 of 39.7 pts ([check](checks/P1/N1a.py))
- **N1a2** unit COGS vs Category × Subcategory peers: median 1.43× (mean 1.64×), explains 60% of the log-markup gap ([check](checks/P1/N1a1_N1a2.py))
- **N1a1** unit price vs Category × Subcategory peers: median 0.90×, explains 40% of the log-markup gap; 38 of 42 have peers ([check](checks/P1/N1a1_N1a2.py))

How the losses arise: price and unit COGS are fixed per product, and every product sits above cost. Discounts of 0–25% are spread evenly across all products. Any order whose discount exceeds 1 − 1/markup loses money, which can only happen when markup is below 1.33×. With no discounts, these products would have no loss orders and a 15.6% margin.

**Likely, not verified**
- **N1a5** prices weren't set cost-plus. Log price and log COGS correlate at only 0.74, so high-cost products weren't repriced to match. Needs the pricing policy and price-list history.
- **N1a2x** high COGS reflects supplier or input cost. Needs a bill of materials or per-product cost build-up (procurement can't be tied to COGS, C9).
- **N1a1x** some low prices are launch offers that were never raised. Needs reliable launch dates and promotion records (Launch_Date is unreliable, C4).
- **N1b3** discount approval doesn't check product margin. This is how the losses arise, but N1b is ruled out because discount doesn't differ between the groups. Needs the discount approval rules.

### Ruled out

- **N1b** discount depth: identical, 12.5% mean for both groups, same 0–25% spread; the rest's discount closes 0 pts ([check](checks/P1/N1b.py))
- **N1c** revenue mix: no tilt toward the lowest-markup products, revenue-weighted 3.6% vs equal-weight 3.6%, corr(revenue, markup) −0.03 ([check](checks/P1/N1c.py))
- **N1a3** price or COGS drift: both fixed per product, within-product range 0 ([check](checks/P1/N1a3.py))
- **N1a4** category or subcategory clustering: weak; by Category p = 0.17; Subcategory B 12 of 31 (39%), p = 0.04, carried into P2 ([check](checks/P1/N1a4.py))
- **N1a5a** a separate low-markup pricing group: no break, markup runs smoothly from 1.05× to 22× ([check](checks/P1/N1a5a.py))
- Not checked, under ruled-out branches: N1b1, N1b2, N1c1, N1c2.

---

## P2 · Subcategory B margin

Problem statement: Subcategory B earned a 27.2% margin on completed orders in Jan 2022–Sep 2024, against 38.0% for subcategories A, C, D and E. Low-markup products (P1) are held as one branch (N1a) so P1 isn't explained twice. Full tree: [trees/P2.md](trees/P2.md).

```mermaid
flowchart TD
  N1["Margin: Subcategory B vs A, C, D, E"]
  N1 --> N1a["Low-markup product revenue share: B vs rest"]
  N1 --> N1b["Margin on non-low-markup products: B vs rest"]
  N1 --> N1c["What Subcategory B is (tier / line pricing policy)"]
  N1b --> N1b1["Markup (unit price ÷ unit COGS)"]
  N1b --> N1b2["Discount depth"]
  N1b --> N1b3["Revenue mix across products"]
  N1b1 --> N1b1a["Markup by Category within B"]
  N1b1 --> N1b1b["Unit price vs same-category peers"]
  N1b1 --> N1b1c["Unit COGS vs same-category peers"]
  N1b2 --> N1b2a["Discount distribution: B vs rest"]
  N1b2 --> N1b2b["Discount by Market_Segment / Country"]
  N1b3 --> N1b3a["Revenue concentration in a few low-margin B products"]
  N1b3 --> N1b3b["Category mix: B vs rest"]

  classDef hypothesis fill:#eee,stroke:#999
  classDef confirmed fill:#d6ecd2,stroke:#5a5
  classDef ruledout fill:#f8c4c4,stroke:#c33
  class N1c,N1b2a,N1b2b,N1b3a,N1b3b hypothesis
  class N1,N1a,N1b,N1b1,N1b1c confirmed
  class N1b2,N1b3,N1b1a,N1b1b ruledout
```

### How we got there

- **N1** margin, B vs A, C, D, E: 27.2% vs 38.0% (gap 10.8 pts), 31 products, 17.0% of completed revenue; next-lowest is D at 34.6% ([check](checks/P2/N1.py))

  ![](charts/finding-2.svg)
- **N1a** low-markup revenue share: 29.4% vs 15.4% (12 of 31 products vs 30 of 169), explains 5.1 of 10.8 pts (47%) ([check](checks/P2/N1a_N1b.py))
- **N1b** margin on non-low-markup products: 36.2% vs 44.4%, explains 6.4 of 10.8 pts (59%), permutation p = 0.03; the low-markup products themselves offset −0.7 pts (B 5.8% vs 2.7%) ([check](checks/P2/N1a_N1b.py))
- **N1b1** markup: COGS-weighted 1.73× vs 1.92× (product median 1.77× vs 2.02×); lifting B to the rest's level closes 6.5 of 8.2 pts (79%) ([check](checks/P2/N1b1_N1b2_N1b3.py))
- **N1b1c** unit COGS vs same-category peers: median 1.73× vs 1.00× for the rest (p = 0.02). Across all regular products, price passes through 49% of cost differences (log-markup slope −0.51, se 0.03). After controlling for cost, B's markup is 1.04× (se 0.08), so high COGS explains the whole markup gap ([check](checks/P2/N1b1a_N1b1b_N1b1c.py))

  ![](charts/finding-3.svg)

**Likely, not verified**
- **N1c** B is a premium or specification tier whose higher input cost isn't fully passed into price. Needs what Subcategory B means and its pricing policy.
- The higher COGS on B products comes from supplier or input cost. Needs a per-product cost build-up, the same request as P1 N1a2x.

### Ruled out

- **N1b2** discount depth: 12.6% vs 12.5%; the rest's discount closes 0.1 of 8.2 pts ([check](checks/P2/N1b1_N1b2_N1b3.py))
- **N1b3** revenue mix across products: equal-weight gap 7.8 pts vs 8.2 revenue-weighted, so mix explains 0.4 pts ([check](checks/P2/N1b1_N1b2_N1b3.py))
- **N1b1a** concentration in one category: B's markup is lower in 5 of the 6 categories where it has products; within-category gaps sum to 8.8 pts, so category mix slightly favours B ([check](checks/P2/N1b1a_N1b1b_N1b1c.py))
- **N1b1b** under-pricing vs peers: moved the other way, B prices 1.21× peers vs 1.00× (p = 0.03) ([check](checks/P2/N1b1a_N1b1b_N1b1c.py))
- Not checked, under ruled-out branches: N1b2a, N1b2b, N1b3a, N1b3b.

---

## Caveats

- The data looks synthetic (Kaggle `ayodejiibrahimlateef/supply-chain-datasets`), so the patterns may not reflect real pricing behaviour.
- Revenue and margin count Completed orders only (16,980 of 20,000). Cancelled and Pending orders carry full revenue and profit, so they're flagged with `is_completed` rather than counted (C2).
- Price and cost come from `sales_orders` only. `product_master` Standard_Price and Unit_Cost match none of the orders (C5).
- Launch_Date is unreliable: 37% of orders predate their product's launch (C4). That is why launch pricing (N1a1x) can't be tested.
- Procurement can't be tied to sales COGS, because there is no bill of materials (C9). That is why supplier cost (N1a2x) can't be tested.
- Each product's price and unit COGS are fixed for the whole period, so there is no price history to study.
- The period is Jan 2022–Sep 2024, and September 2024 is a partial month (C11). It is kept, because these are level comparisons, not trends.
- Subcategory B has only 31 products (19 regular), so the p-values (0.02–0.03) rest on small groups.
- Other caveats in [../clean/CLEAN-LOG.md](../clean/CLEAN-LOG.md) (C3, C6–C8, C10, C12) don't touch these findings.

## Assumptions

- Margin = Σ Profit_Per_Order ÷ Σ Order_Total. Both are net of VAT, and there are no shipping or overhead costs in the data.
- Low-markup = unit price below 1.33× unit COGS: the break-even point at the 25% maximum discount (1 ÷ 0.75), derived from the data rather than tuned.
- Unit COGS = COGS ÷ Order_Quantity, from sales orders.
- Peers: regular (not low-markup) products in the same Category × Subcategory for P1, and in the same Category, excluding B, for P2.
- Gap splits use midpoint (Shapley) decomposition. Markup comparisons use log or geometric means. Permutation tests shuffle labels across products (within Category for P2 N1b1b and N1b1c).

## Data to request

- Pricing policy and price-list history for the low-markup products (P1 N1a5).
- Discount approval rules, and whether they check product margin (P1 N1b3).
- Reliable product launch dates and promotion records (P1 N1a1x).
- A bill of materials or per-product cost build-up linking procurement to COGS (P1 N1a2x; P2 higher B COGS).
- What Subcategory B means (tier, product line or channel) and its pricing policy (P2 N1c).
