"""
Procedural purchase backend functions - PrimeD Edition.

Authoritative rules:
- Drafts ARE database records.
- Lifecycle: draft → ordered → received.
- PrimeD Logic: unit_cost = selling_price - 0.25.
- FIFO: Receiving a purchase creates NEW product batches with current costs.
"""

from decimal import Decimal, ROUND_HALF_UP, getcontext
from datetime import date
from typing import Callable, Any

# -----------------------------
# Configuration
# -----------------------------
getcontext().prec = 14
CENTS = Decimal("0.01")

PIECES_PER_BUNDLE = 450
SUPPLIER_DISCOUNT_PER_PIECE = Decimal("0.25")
QUOTA_THRESHOLD = Decimal("350000")
QUOTA_RATE = Decimal("0.01")

DBGetter = Callable[[], Any]

def q(val: Decimal) -> Decimal:
    return val.quantize(CENTS, rounding=ROUND_HALF_UP)

# =================================================
# PURCHASE LIFECYCLE
# =================================================

def create_purchase(db_getter: DBGetter, supplier_id: int, created_by: str | None = None) -> int:
    if not supplier_id:
        raise ValueError("Supplier is required")

    conn = db_getter()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO purchase (
            supplier_id, purchase_date, status, original_total, 
            discounted_total, quota_discount_amount, total_payable, 
            commission_amount, created_by
        ) VALUES (%s, %s, 'draft', 0, 0, 0, 0, 0, %s)
        """,
        (supplier_id, date.today(), created_by),
    )
    purchase_id = cur.lastrowid
    conn.commit()
    cur.close()
    conn.close()
    return purchase_id

# =================================================
# DRAFT ITEM MANAGEMENT (AUTOMATED PRICING)
# =================================================

def add_purchase_item(db_getter: DBGetter, purchase_id: int, product_id: int, bundle_qty: int):
    """
    Automated version: Fetches selling_price from the existing product record
    and applies the PrimeD 0.25 discount rule.
    """
    if bundle_qty <= 0:
        raise ValueError("Bundle quantity must be greater than zero")

    conn = db_getter()
    cur = conn.cursor(dictionary=True)

    # 1. Validate purchase state
    cur.execute("SELECT status FROM purchase WHERE purchase_id=%s", (purchase_id,))
    row = cur.fetchone()
    if not row or row["status"] != "draft":
        raise ValueError("Purchase not found or is not a draft")

    # 2. Fetch Base Pricing for the item type
    cur.execute("SELECT selling_price FROM products WHERE product_id=%s", (product_id,))
    prod = cur.fetchone()
    if not prod:
        raise ValueError("Base product template not found")

    selling_price = Decimal(str(prod["selling_price"]))

    # 3. Apply PrimeD Rule: Cost = Selling Price - 0.25
    # The 'unit_cost' in the DB refers to the price before supplier discount
    # 'price_per_piece' refers to the actual discounted price paid
    unit_cost = selling_price
    discounted_unit = q(unit_cost - SUPPLIER_DISCOUNT_PER_PIECE)

    pieces = bundle_qty * PIECES_PER_BUNDLE
    original_subtotal = q(Decimal(pieces) * unit_cost)
    discounted_subtotal = q(Decimal(pieces) * discounted_unit)

    # 4. Insert draft item
    cur.execute(
        """
        INSERT INTO purchase_items (
            purchase_id, product_id, quantity_bundles, pieces_per_bundle, 
            total_quantity_pieces, unit_cost, price_per_piece, 
            per_piece_discount, line_total_before_discount, line_total_after_discount
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (purchase_id, product_id, bundle_qty, PIECES_PER_BUNDLE, pieces,
         unit_cost, discounted_unit, SUPPLIER_DISCOUNT_PER_PIECE,
         original_subtotal, discounted_subtotal),
    )

    _recompute_totals(cur, purchase_id)
    conn.commit()
    cur.close()
    conn.close()

# =================================================
# RECEIVE ORDER (FIFO BATCH CREATION)
# =================================================

def receive_purchase_and_update_inventory(db_getter: DBGetter, purchase_id: int):
    """
    Finalizes the order by creating NEW product batches (FIFO)
    and setting current stock levels.
    """
    conn = db_getter()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT status FROM purchase WHERE purchase_id=%s", (purchase_id,))
    row = cur.fetchone()
    if not row or row["status"] != "ordered":
        raise ValueError("Only ordered purchases can be received")

    # FIFO Logic: Create new product records for each item in the purchase
    cur.execute("SELECT * FROM purchase_items WHERE purchase_id=%s", (purchase_id,))
    items = cur.fetchall()

    for item in items:
        # Fetch template metadata from the original product_id
        cur.execute(
            "SELECT brand_id, size_id, type_id, selling_price FROM products WHERE product_id=%s",
            (item["product_id"],)
        )
        template = cur.fetchone()

        # Create the NEW BATCH record in the products table
        cur.execute(
            """
            INSERT INTO products (
                brand_id, size_id, type_id, unit_cost, selling_price, 
                pieces_per_bundle, is_active
            ) VALUES (%s, %s, %s, %s, %s, %s, 1)
            """,
            (template["brand_id"], template["size_id"], template["type_id"],
             item["price_per_piece"], template["selling_price"], PIECES_PER_BUNDLE)
        )
        # Note: If you have a separate 'inventory' table,
        # you would link the new product_id to a stock count here.

    # Update Purchase Status
    cur.execute(
        "UPDATE purchase SET status='received', actual_delivery_date=CURRENT_DATE WHERE purchase_id=%s",
        (purchase_id,)
    )

    conn.commit()
    cur.close()
    conn.close()

# =================================================
# INTERNAL TOTALS COMPUTATION
# =================================================

def _recompute_totals(cur, purchase_id: int):
    cur.execute(
        """
        SELECT COALESCE(SUM(line_total_before_discount), 0) AS original_total,
               COALESCE(SUM(line_total_after_discount), 0) AS discounted_total
        FROM purchase_items WHERE purchase_id=%s
        """,
        (purchase_id,)
    )
    row = cur.fetchone()
    original = q(Decimal(row["original_total"]))
    discounted = q(Decimal(row["discounted_total"]))

    quota_discount = q(discounted * QUOTA_RATE) if discounted >= QUOTA_THRESHOLD else Decimal("0")
    total_payable = q(discounted - quota_discount)
    commission = q(original - discounted)

    cur.execute(
        """
        UPDATE purchase SET original_total=%s, discounted_total=%s, 
        quota_discount_amount=%s, total_payable=%s, commission_amount=%s
        WHERE purchase_id=%s
        """,
        (original, discounted, quota_discount, total_payable, commission, purchase_id)
    )

def finalize_purchase(db_getter: DBGetter, purchase_id: int):
    conn = db_getter()
    cur = conn.cursor(dictionary=True)
    cur.execute("UPDATE purchase SET status='ordered' WHERE purchase_id=%s", (purchase_id,))
    conn.commit()
    cur.close()
    conn.close()