"""Load the UCI Online Retail II dataset into a SQLite database.

Steps:
1. Read both sheets of the Excel file (Dec 2009 - Dec 2011).
2. Keep a raw table with every row, for transparency.
3. Build a clean `sales` table used for analysis:
   - drop cancelled invoices (invoice numbers starting with "C")
   - drop rows with quantity <= 0 or price <= 0
   - drop rows with no Customer ID (cannot be used for customer analysis)
   - drop exact duplicate rows
   - add revenue = quantity * price
"""
from pathlib import Path
import sqlite3

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "online_retail_II.xlsx"
DB = ROOT / "data" / "online_retail.db"


def main() -> None:
    sheets = pd.read_excel(RAW, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
    raw = pd.concat(sheets.values(), ignore_index=True)
    raw.columns = ["invoice", "stock_code", "description", "quantity",
                   "invoice_date", "price", "customer_id", "country"]

    clean = raw.copy()
    clean = clean[~clean["invoice"].str.startswith("C", na=False)]
    clean = clean[(clean["quantity"] > 0) & (clean["price"] > 0)]
    clean = clean.dropna(subset=["customer_id"])
    clean = clean.drop_duplicates()
    clean["customer_id"] = clean["customer_id"].astype(int)
    clean["revenue"] = (clean["quantity"] * clean["price"]).round(2)
    clean["invoice_date"] = pd.to_datetime(clean["invoice_date"])

    with sqlite3.connect(DB) as con:
        raw.to_sql("sales_raw", con, if_exists="replace", index=False)
        clean.to_sql("sales", con, if_exists="replace", index=False)

    print(f"Raw rows:   {len(raw):,}")
    print(f"Clean rows: {len(clean):,} ({len(clean) / len(raw):.1%} kept)")
    print(f"Customers:  {clean['customer_id'].nunique():,}")
    print(f"Countries:  {clean['country'].nunique():,}")
    print(f"Date range: {clean['invoice_date'].min():%d %b %Y} to {clean['invoice_date'].max():%d %b %Y}")
    print(f"Database:   {DB}")


if __name__ == "__main__":
    main()
