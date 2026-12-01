# UK Online Retail – Sales & Customer Analysis (SQL + Dashboard)

**Live dashboard:** [Tableau Public](https://public.tableau.com/app/profile/aakash.ravichandran/viz/UKOnlineRetailSalesCustomerDashboard/UKOnlineRetailDashboard)

**Author:** Aakash Ravichandran · [LinkedIn](https://www.linkedin.com/in/aakash-ravichandran-859a92422)

**Tools:** SQL (SQLite), Python (pandas) for loading/cleaning, Tableau Public for the dashboard

## Business problem
A UK-based online gift retailer sells mostly to wholesale customers in the UK and Europe.
Management wants to understand:
1. How revenue is trending and where it comes from (products, countries, seasons).
2. Which customers drive the business, and which are at risk of being lost.
3. Where money is leaking (cancellations) and when customers buy (to plan staffing and campaigns).

## Data
- **Source:** [Online Retail II, UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii) – real transactions from a UK online retailer.
- **Period:** 1 Dec 2009 – 9 Dec 2011 · **1,067,371 raw rows**
- **Cleaning** ([scripts/01_load_data.py](scripts/01_load_data.py)):
  - removed cancelled invoices (invoice number starts with "C") – analysed separately in Q9
  - removed rows with zero/negative quantity or price
  - removed rows with no Customer ID (cannot be used for customer analysis)
  - removed exact duplicates
  - added `revenue = quantity × price`
  - **Result: 779,425 clean rows (73%), 5,878 customers, 41 countries**
- Non-product stock codes (`M` manual adjustment, `POST` postage, `DOT`, `C2`, etc.) are excluded from product rankings.
- December 2011 is incomplete (9 days), so it is excluded from monthly trends.

## Analysis (10 business questions)
All queries are in [sql/analysis.sql](sql/analysis.sql); results are saved as CSVs in [outputs/](outputs/).

| # | Question | SQL techniques |
|---|----------|----------------|
| 1 | Headline KPIs (revenue, orders, customers, AOV) | aggregation |
| 2 | Monthly revenue trend | date functions, GROUP BY |
| 3 | Year-on-year growth | CTE, `LAG()` window function |
| 4 | Top 10 products | filtering, ranking |
| 5 | Revenue by country and share | subquery, percentages |
| 6 | Repeat-customer rate | CTE, CASE |
| 7 | Pareto (80/20) check | `NTILE()` window function |
| 8 | RFM customer segmentation | multiple CTEs, `NTILE()`, CASE |
| 9 | Cancellation value by country | raw-data analysis |
| 10 | Busiest days and hours | date/time extraction |

## Key findings
- **£17.4M revenue** from **36,969 orders** and **5,878 customers**; average order value **£470** (wholesale-sized orders).
- **Revenue was flat year on year:** Dec 09–Nov 10 £8.49M vs Dec 10–Nov 11 £8.37M (**−1.4%**), with almost the same number of customers (4,266 vs 4,297).
- **Strong seasonality:** revenue roughly **doubles from September to November** (e.g. £0.60M in Aug 2010 → £1.17M in Nov 2010) as customers stock up for Christmas.
- **Customer concentration:** the **top 20% of customers generate 77% of revenue** – close to the classic 80/20 rule.
- **Loyal base:** **72%** of customers ordered more than once.
- **RFM segments:** **Champions** (1,139 customers) bring **59% of revenue**; **232 "At Risk"** customers used to order often (5.5 orders on average) but have not bought for ~15 months – worth **£0.5M** historically.
- **The UK is 83% of revenue**; EIRE, the Netherlands and Germany are the next biggest markets. EIRE has only 5 customers but £0.6M revenue (very large wholesale accounts).
- **Cancellations:** about **£1.33M** of cancelled orders in the UK alone.
- **Timing:** orders peak **Monday–Thursday, 10:00–15:00**; there are almost no Saturday orders.

## Recommendations
1. **Protect the top 20%:** set up account management / loyalty pricing for Champions and Loyal customers, since losing a few of them would hit revenue hard.
2. **Win back "At Risk" customers:** a targeted re-engagement campaign for the 232 lapsed high-frequency buyers.
3. **Plan for Q4:** increase stock, warehouse and customer-service capacity from September, and launch Christmas ranges early.
4. **Investigate cancellations:** analyse the reasons behind UK cancellations (stock-outs, pricing errors, duplicate orders) – even a 10% reduction is worth ~£130K.
5. **Grow beyond the UK:** the EU wholesale customers order in large volumes; test targeted outreach in the Netherlands, Germany and France.
6. **Time campaigns and staffing** around the Mon–Thu, late-morning to mid-afternoon peak.

## Dashboard
**[View the interactive dashboard on Tableau Public](https://public.tableau.com/app/profile/aakash.ravichandran/viz/UKOnlineRetailSalesCustomerDashboard/UKOnlineRetailDashboard)**

KPIs, monthly revenue trend, top 10 products, top 10 countries and revenue by RFM customer segment. Built from chart-ready extracts ([scripts/03_dashboard_data.py](scripts/03_dashboard_data.py), [scripts/05_build_extracts.py](scripts/05_build_extracts.py)); workbook in [tableau/](tableau/).

## How to run
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
# download online_retail_II.xlsx from UCI into data/raw/
.venv/bin/python scripts/01_load_data.py     # builds data/online_retail.db
.venv/bin/python scripts/02_run_analysis.py  # runs sql/analysis.sql, writes outputs/*.csv
```

## Project structure
```
├── sql/analysis.sql          # the 10 business questions
├── scripts/01_load_data.py   # load + clean Excel into SQLite
├── scripts/02_run_analysis.py# run SQL, export CSV results
├── outputs/                  # query results (CSV)
└── data/                     # raw data + database (not uploaded – large files)
```
