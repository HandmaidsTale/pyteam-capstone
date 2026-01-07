# import_products_from_excel.py
"""
Phase 2A — FINAL PRODUCT IMPORTER

Purpose:
- Import diaper products from Excel as BATCHES (FIFO-safe)
- ALWAYS INSERT (never update, never deduplicate)
- One Excel row = one product batch
- Same diaper name with different price = new product_id
- pieces_per_bundle is FORCED to 450
- is_active is set to 1
- DOES NOT create inventory rows
- DOES NOT compute prices or discounts

This importer is intentionally "dumb" and deterministic.
All business logic belongs to purchase.py, not here.
"""

import pandas as pd
import mysql.connector
from decimal import Decimal
import os
import sys

# -----------------------------
# DATABASE CONFIGURATION
# -----------------------------
DB_CONFIG = {
    "host": "localhost",
    "user": "devuser",
    "password": "Mayayako0381!",
    "database": "diaper_inventory",
}

PIECES_PER_BUNDLE = 450

# -----------------------------
# UTILITY FUNCTIONS
# -----------------------------

def normalize(col: str) -> str:
    return str(col).strip().lower().replace(" ", "_")


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def require_columns(df, required):
    cols = {normalize(c): c for c in df.columns}
    missing = [r for r in required if r not in cols]
    if missing:
        raise ValueError(f"Missing required columns in Excel: {missing}")
    return cols


def get_or_create_id(cursor, table, id_col, name_col, value):
    value = str(value).strip()
    if not value:
        raise ValueError(f"Empty value for {table}.{name_col}")

    cursor.execute(
        f"SELECT {id_col} FROM {table} WHERE {name_col} = %s LIMIT 1",
        (value,),
    )
    row = cursor.fetchone()
    if row:
        return row[0]

    cursor.execute(
        f"INSERT INTO {table} ({name_col}) VALUES (%s)",
        (value,),
    )
    return cursor.lastrowid


# -----------------------------
# MAIN IMPORT LOGIC
# -----------------------------

def main():
    excel_file = "Diaper_products.xlsx"

    if not os.path.exists(excel_file):
        print(f"Excel file not found: {excel_file}")
        sys.exit(1)

    df = pd.read_excel(excel_file)
    if df.empty:
        print("Excel file is empty.")
        sys.exit(1)

    # Required semantic columns
    required = [
        "brand",
        "size",
        "type",
        "unit_cost",
        "selling_price",
    ]

    col_map = require_columns(df, required)

    conn = get_connection()
    cur = conn.cursor()

    inserted = 0

    try:
        for _, row in df.iterrows():
            brand_name = row[col_map["brand"]]
            size_name = row[col_map["size"]]
            type_name = row[col_map["type"]]

            unit_cost = Decimal(str(row[col_map["unit_cost"]])).quantize(Decimal("0.01"))
            selling_price = Decimal(str(row[col_map["selling_price"]])).quantize(Decimal("0.01"))

            # Resolve master data IDs
            brand_id = get_or_create_id(cur, "brand", "brand_id", "brand_name", brand_name)
            size_id = get_or_create_id(cur, "size", "size_id", "size_name", size_name)
            type_id = get_or_create_id(cur, "diaper_type", "type_id", "type_name", type_name)

            # ALWAYS INSERT — NO LOOKUPS, NO UPDATES
            cur.execute(
                """
                INSERT INTO products (
                    brand_id,
                    size_id,
                    type_id,
                    unit_cost,
                    selling_price,
                    pieces_per_bundle,
                    is_active
                )
                VALUES (%s, %s, %s, %s, %s, %s, 1)
                """,
                (
                    brand_id,
                    size_id,
                    type_id,
                    unit_cost,
                    selling_price,
                    PIECES_PER_BUNDLE,
                ),
            )

            inserted += 1

        conn.commit()
        print(f"Import completed successfully. Product batches inserted: {inserted}")

    except Exception as e:
        conn.rollback()
        print("Import failed:", e)
        raise

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
