"""Run every query in sql/analysis.sql and save each result as a CSV in outputs/.

Each query in the SQL file is marked with a line like `-- name: q01_kpis`.
The CSV files are the data source for the Tableau dashboard.
"""
from pathlib import Path
import re
import sqlite3

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "online_retail.db"
SQL = ROOT / "sql" / "analysis.sql"
OUT = ROOT / "outputs"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    text = SQL.read_text()
    blocks = re.split(r"^-- name: (\w+)\s*$", text, flags=re.M)[1:]
    with sqlite3.connect(DB) as con:
        for name, query in zip(blocks[0::2], blocks[1::2]):
            query = query.split("\n-- Q")[0].strip()
            df = pd.read_sql_query(query, con)
            df.to_csv(OUT / f"{name}.csv", index=False)
            print(f"\n=== {name} ({len(df)} rows) ===")
            print(df.head(12).to_string(index=False))

        # Dashboard extract: one row per invoice line, ready for Tableau
        dash = pd.read_sql_query(
            "SELECT invoice, invoice_date, stock_code, description, quantity, price,"
            " revenue, customer_id, country FROM sales", con)
        dash.to_csv(OUT / "dashboard_sales.csv", index=False)
        print(f"\nDashboard extract: {len(dash):,} rows -> outputs/dashboard_sales.csv")

        # Customer extract: one row per customer with RFM scores and segment
        rfm_sql = text.split("-- name: q08_rfm_segments")[1].split("\n-- Q")[0]
        rfm_customers = rfm_sql.split("\nSELECT\n    segment,")[0] + (
            "SELECT customer_id, recency_days, frequency, ROUND(monetary, 2) AS monetary,"
            " r_score, f_score, m_score, segment FROM segmented")
        cust = pd.read_sql_query(rfm_customers, con)
        cust.to_csv(OUT / "dashboard_customers.csv", index=False)
        print(f"Customer extract: {len(cust):,} rows -> outputs/dashboard_customers.csv")


if __name__ == "__main__":
    main()
