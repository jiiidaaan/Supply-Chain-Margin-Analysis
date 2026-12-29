# Priced Too Close to Cost

*A supply chain margin analysis in Python*

**42 of 200 products are priced so close to their unit cost that a standard discount pushes orders below cost. Those 42 products account for every loss-making order in 2.5 years of sales.** Using 20,000 sales orders, I traced the losses to one cause: prices don't keep up with product cost.

## Contents

- [Business problem](#business-problem)
- [Data source](#data-source)
- [Tools and skills](#tools-and-skills)
- [Approach](#approach)
- [Key findings](#key-findings)
- [Recommendations](#recommendations)
- [Other observations](#other-observations)
- [Limitations](#limitations)
- [Data still needed](#data-still-needed)
- [Dashboard](#dashboard)
- [Repository structure](#repository-structure)
- [How to run](#how-to-run)

## Business problem

I'm playing the role of a **supply chain analyst** at a fictional mid-sized distributor. It sells 200 products across seven categories to B2B and B2C customers, sourced from 100 suppliers.

The brief came from the **Head of Supply Chain & Operations**:

> *"Margins are under pressure. Find where we lose money across the product range and supplier base, and why."*

The brief named no specific hypothesis, so this was an open, exploratory analysis. The task was to find the patterns worth acting on, explain them, and set aside the ones that are probably noise.

## Data source

The data is [Supply Chain Datasets](https://www.kaggle.com/datasets/ayodejiibrahimlateef/supply-chain-datasets) by *ayodejiibrahimlateef* on Kaggle. It's licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The raw files are in `data/` without changes. The cleaned copies in `clean/cleaned/` were changed as documented in [clean/CLEAN-LOG.md](clean/CLEAN-LOG.md).

| Table | Rows | Contents |
|---|---|---|
| `sales_orders` | 20,000 | Orders, prices, discounts, COGS, profit, shipping (Jan 2022–Sep 2024) |
| `procurement_orders` | 2,000 | Purchase orders to suppliers, planned vs actual delivery |
| `product_master` | 200 | Product, category, subcategory |
| `customer_master` | 500 | Customer, industry, market segment, country |
| `supplier_master` | 100 | Supplier, region, certification |

## Tools and skills

**Tools:** Python, pandas, NumPy, matplotlib

**Skills demonstrated:**
- **Data cleaning and validation:** checked every column and logged each decision with its reason (12 entries)
- **Exploratory analysis:** profiled candidate patterns and tested each against noise before choosing which to pursue
- **Root-cause analysis with metric trees:** broke each pattern into possible drivers, then confirmed or ruled out each one
- **Gap decomposition:** used Shapley (midpoint) splits to attribute a margin gap to its drivers
- **Statistical testing:** permutation tests, regression with standard errors, z-scores against binomial noise
- **Data visualisation and stakeholder communication:** charts with the finding in the title, and a separate stakeholder report ([findings.pdf](analysis/findings.pdf))

## Approach

1. **Clean** ([clean/](clean/)): validated and fixed the raw data. For example, revenue and margin count only Completed orders, and launch dates were set aside because 37% of orders come before their product's launch date.
2. **Explore** ([analysis/EXPLORE.md](analysis/EXPLORE.md)): profiled six candidate patterns, then picked two to investigate and set aside four as overlapping or possibly noise.
3. **Investigate** ([analysis/trees/](analysis/trees/)): built a metric tree for each picked pattern. Every node is backed by a small check script in [analysis/checks/](analysis/checks/).
4. **Communicate** ([analysis/findings.pdf](analysis/findings.pdf)): wrote a short stakeholder report with the result, evidence, caveats and data requests. The full technical write-up is [analysis/README.md](analysis/README.md).

## Key findings

A **low-markup product** is one priced below 1.33× its unit cost. At that markup, the maximum 25% discount brings an order to exactly break-even (1 ÷ 0.75).

### 1. Low-markup products hold every loss

The 42 low-markup products earned a **3.6% margin**, against **43.2%** on the other 158. They account for **all 1,346 loss-making orders**.

![Margin of low-markup products vs the rest](analysis/charts/finding-1.svg)

- **Discounts are not the cause.** Both groups get the same discounts: a 12.5% average, spread evenly from 0% to 25%.
- **The cause is markup.** These products have an average markup of 1.19× against 2.02× for the rest. About 60% of the gap comes from high unit cost and 40% from low price, both compared with similar products.
- Each product's price and cost stay the same for the whole period, so this is where prices were set, not a drift over time.

### 2. Subcategory B has the weakest margin

Subcategory B earned **27.2%**, against **38.0%** for subcategories A, C, D and E.

![Margin by subcategory](analysis/charts/finding-2.svg)

- **About half the gap (47%) comes from low-markup products.** They make up 29% of B's revenue, against 15% elsewhere.
- **The rest comes from cost.** B's other products cost **1.73×** as much as similar products, but sell for only **1.21×** as much.

### 3. The common cause: prices pass through only half of cost

Across all products, when one product costs more than another, its price is only about **49%** higher on that difference. So the more expensive products end up with thinner markups. Once cost is accounted for, B is priced like every other subcategory.

![Subcategory B unit cost and price vs peers](analysis/charts/finding-3.svg)

## Recommendations

| Priority | Recommendation | How it makes an impact | Metric to track |
|---|---|---|---|
| High | Cap discounts on the 42 low-markup products so that no order sells below cost | Every loss-making order comes from these products after a discount. Without discounts, they would earn 15.6% and have no loss-making orders | Loss-making completed orders (1,346 over the period) |
| High | Reprice the 42 low-markup products to at least 1.33× unit cost | At that markup, even the maximum 25% discount keeps the order above cost | Margin on these products (now 3.6%) |
| Medium | Set a pricing rule so that a product's price rises with its unit cost | Today, prices follow only about half of any difference in cost. That is what pulls down Subcategory B and the high-cost products | Subcategory B margin on its other products (now 36.2%, against 44.4% elsewhere) |
| Medium | Review with procurement why the high-cost products cost so much more than similar products | Lower costs would raise markup without a price change | Unit cost compared with similar products: low-markup products 1.43×, Subcategory B products 1.73× |

To confirm *why* prices were set where they are, see [Data still needed](#data-still-needed).

## Other observations

These patterns turned up during exploration but weren't investigated:

- **79.6% of orders ship late**, at the same rate across every carrier, shipping mode, country, segment and category. Since no group stands out, this looks like an issue with how scheduled ship dates are set, not with any carrier or route. That is worth raising, but the data can't explain it.
- **East-region suppliers deliver late more often:** 67.8% of purchase orders arrive after the planned date, against 60.5% elsewhere. **This may be noise.** It was the highest of about 25 comparisons, and the variation between suppliers is barely above what chance alone would produce.

## Limitations

- **The data looks synthetic**, so the company is fictional and the patterns may not reflect real pricing behaviour.
- **There's no price history.** Each product's price and unit cost stay the same for the whole period.
- **Launch dates are unreliable:** 37% of orders come before their product's launch date. That means introductory pricing couldn't be tested.
- **There's no bill of materials**, so purchase orders can't be tied to the cost of goods sold. That means supplier cost couldn't be tested as a driver.
- **Subcategory B is small:** 31 products, 19 of them not low-markup. Its p-values (0.02–0.03) rest on small groups.
- **September 2024 is a partial month.** It's kept, because the findings compare levels, not trends.

## Data still needed

- Pricing policy and price-list history for the low-markup products
- Discount approval rules, and whether they check product margin
- Reliable product launch dates and promotion records
- A bill of materials or per-product cost build-up that links procurement to COGS
- What Subcategory B represents (tier, product line or channel) and its pricing policy

## Dashboard

**Supply Chain Health** is a separate piece from the margin analysis above. It's a dashboard for executives at the same fictional distributor, built to answer one question before a monthly meeting: *are we on track, and if not, where is the problem?*

**[Open the live dashboard](https://dashboard-olive-omega-13.vercel.app)**

[![Supply Chain Health overview for March 2024](dashboard/screenshot.png)](https://dashboard-olive-omega-13.vercel.app)

- **Overview:** six metrics against monthly targets, each with a status, the change from last year and a 12-month trend.
- **Detail pages:** Sales & margin, Orders & shipping, and Suppliers, each with filters and breakdowns.
- **Built with** React, TypeScript, shadcn/ui and Recharts. A pandas script prepares the data.

The targets are made up, because the dataset has none.

## Repository structure

```
├── data/                    Raw CSVs from Kaggle (unmodified) and the data dictionary
├── clean/
│   ├── clean.py             Rebuilds clean/cleaned/ from data/
│   ├── CLEAN-LOG.md         Every cleaning decision and its reason
│   └── cleaned/             Cleaned CSVs used by the analysis
├── analysis/
│   ├── EXPLORE.md           Candidate patterns and which were picked
│   ├── trees/               Metric trees for each finding (P1, P2)
│   ├── checks/              One script per tree node, plus profile.py
│   ├── charts/              Chart scripts and SVGs
│   ├── README.md            Full technical write-up
│   └── findings.pdf         Stakeholder report
├── dashboard/
│   ├── export_data.py       Turns clean/cleaned/ into the dashboard's data file
│   └── src/                 The React app; every figure is worked out in metrics.ts
├── download_data.py         Re-downloads the raw data from Kaggle
└── requirements.txt
```

## How to run

The data is included, so no Kaggle account is needed.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python clean/clean.py              # rebuild clean/cleaned/ from data/
python analysis/checks/P1/N1.py    # run any check or chart script from the project root
```

To open the dashboard (needs [Node.js](https://nodejs.org) 22.12 or later):

```bash
cd dashboard
npm ci
npm run dev                        # then open the address it prints
```

After rebuilding `clean/cleaned/`, run `python dashboard/export_data.py` to update the dashboard's data.

To fetch the raw data again, run `python download_data.py`. This needs Kaggle credentials.
