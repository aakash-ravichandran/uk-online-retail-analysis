"""Create small, chart-ready CSVs for the Tableau dashboard (outputs/dashboard/)."""
from pathlib import Path
import sqlite3

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "online_retail.db"
OUT = ROOT / "outputs" / "dashboard"

QUERIES = {
    "kpis": """
        SELECT ROUND(SUM(revenue), 0) AS revenue,
               COUNT(DISTINCT invoice) AS orders,
               COUNT(DISTINCT customer_id) AS customers,
               ROUND(SUM(revenue) / COUNT(DISTINCT invoice), 2) AS avg_order_value
        FROM sales""",
    "monthly": """
        SELECT strftime('%Y-%m-01', invoice_date) AS month,
               ROUND(SUM(revenue), 0) AS revenue,
               COUNT(DISTINCT invoice) AS orders
        FROM sales WHERE invoice_date < '2011-12-01'
        GROUP BY 1 ORDER BY 1""",
    "products": """
        SELECT MAX(description) AS product, ROUND(SUM(revenue), 0) AS revenue
        FROM sales WHERE stock_code GLOB '[0-9]*'
        GROUP BY stock_code ORDER BY revenue DESC LIMIT 10""",
    "countries": """
        SELECT country, ROUND(SUM(revenue), 0) AS revenue
        FROM sales GROUP BY country ORDER BY revenue DESC LIMIT 10""",
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as con:
        for name, q in QUERIES.items():
            pd.read_sql_query(q, con).to_csv(OUT / f"{name}.csv", index=False)
    seg = pd.read_csv(ROOT / "outputs" / "dashboard_customers.csv")
    seg = (seg.groupby("segment").agg(customers=("customer_id", "count"),
                                      revenue=("monetary", "sum"))
           .round(0).reset_index().sort_values("revenue", ascending=False))
    seg.to_csv(OUT / "segments.csv", index=False)
    for f in sorted(OUT.glob("*.csv")):
        print(f.name, len(pd.read_csv(f)), "rows")


if __name__ == "__main__":
    main()
