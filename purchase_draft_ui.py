"""
Purchase Draft Item Entry UI (Tkinter) - PrimeD Automated Edition

Responsibilities:
- View / edit a DRAFT purchase order
- Add items via backend calls ONLY
- Display computed totals (read-only)

Rules:
- Drafts are DB records
- NO business logic here
- Backend (purchase.py) is authoritative for pricing
"""

import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal

import purchase as purchase_backend


class PurchaseDraftWindow(tk.Toplevel):
    def __init__(self, parent, db_getter, purchase_id):
        super().__init__(parent)
        self.db_getter = db_getter
        self.purchase_id = purchase_id

        self.title(f"Purchase Draft #{purchase_id}")
        self.geometry("900x600")
        self.resizable(False, False)

        self._build_ui()
        self._load_items()
        self._load_totals()

    def _build_ui(self):
        header = tk.Label(
            self,
            text=f"Purchase Draft #{self.purchase_id}",
            font=("Calibri", 18, "bold"),
        )
        header.pack(pady=10)

        # -----------------------------
        # Items table
        # -----------------------------
        table_frame = tk.Frame(self)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=20)

        columns = ("product", "bundles", "pieces", "unit_cost", "subtotal")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=14)

        self.tree.heading("product", text="Product")
        self.tree.heading("bundles", text="Bundles")
        self.tree.heading("pieces", text="Pieces")
        self.tree.heading("unit_cost", text="Unit Cost")
        self.tree.heading("subtotal", text="Subtotal")

        self.tree.column("product", width=260, anchor="w")
        self.tree.column("bundles", width=90, anchor="center")
        self.tree.column("pieces", width=110, anchor="center")
        self.tree.column("unit_cost", width=120, anchor="e")
        self.tree.column("subtotal", width=140, anchor="e")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # -----------------------------
        # Actions
        # -----------------------------
        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=12)

        tk.Button(btn_frame, text="Add Item", width=14, command=self._open_add_item).grid(row=0, column=0, padx=6)
        tk.Button(btn_frame, text="Refresh", width=12, command=self._refresh).grid(row=0, column=1, padx=6)
        tk.Button(btn_frame, text="Close", width=12, command=self.destroy).grid(row=0, column=2, padx=6)

        # -----------------------------
        # Totals
        # -----------------------------
        totals = tk.Frame(self)
        totals.pack(pady=10)

        self.lbl_original = tk.Label(totals, width=50, anchor="e")
        self.lbl_discounted = tk.Label(totals, width=50, anchor="e")
        self.lbl_quota = tk.Label(totals, width=50, anchor="e")
        self.lbl_payable = tk.Label(totals, width=50, anchor="e", font=("Calibri", 11, "bold"))

        self.lbl_original.pack()
        self.lbl_discounted.pack()
        self.lbl_quota.pack()
        self.lbl_payable.pack()

    def _load_items(self):
        self.tree.delete(*self.tree.get_children())
        conn = self.db_getter()
        cur = conn.cursor(dictionary=True)
        cur.execute(
            """
            SELECT
                CONCAT(b.brand_name, ' | ', s.size_name, ' | ', t.type_name) AS product,
                pi.quantity_bundles,
                pi.total_quantity_pieces,
                pi.unit_cost,
                pi.line_total_after_discount
            FROM purchase_items pi
            JOIN products p ON pi.product_id = p.product_id
            JOIN brand b ON p.brand_id = b.brand_id
            JOIN size s ON p.size_id = s.size_id
            JOIN diaper_type t ON p.type_id = t.type_id
            WHERE pi.purchase_id = %s
            ORDER BY pi.purchase_item_id
            """,
            (self.purchase_id,),
        )
        for r in cur.fetchall():
            self.tree.insert(
                "",
                tk.END,
                values=(
                    r["product"],
                    r["quantity_bundles"],
                    r["total_quantity_pieces"],
                    f"{Decimal(r['unit_cost']):,.2f}",
                    f"{Decimal(r['line_total_after_discount']):,.2f}",
                ),
            )
        cur.close()
        conn.close()

    def _load_totals(self):
        conn = self.db_getter()
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT original_total, discounted_total, quota_discount_amount, total_payable FROM purchase WHERE purchase_id=%s",
            (self.purchase_id,)
        )
        r = cur.fetchone()
        cur.close()
        conn.close()
        if r:
            self.lbl_original.config(text=f"Original Total: PHP {Decimal(r['original_total']):,.2f}")
            self.lbl_discounted.config(text=f"Discounted Total (PrimeD): PHP {Decimal(r['discounted_total']):,.2f}")
            self.lbl_quota.config(text=f"Quota 1% Discount: PHP {Decimal(r['quota_discount_amount']):,.2f}")
            self.lbl_payable.config(text=f"Net Total Payable: PHP {Decimal(r['total_payable']):,.2f}")

    def _open_add_item(self):
        AddItemDialog(self, self.db_getter, self.purchase_id, on_success=self._refresh)

    def _refresh(self):
        self._load_items()
        self._load_totals()


class AddItemDialog(tk.Toplevel):
    def __init__(self, parent, db_getter, purchase_id, on_success=None):
        super().__init__(parent)
        self.db_getter = db_getter
        self.purchase_id = purchase_id
        self.on_success = on_success
        self.title("Add Purchase Item")
        self.geometry("420x220")
        self.resizable(False, False)
        self.products = []
        self._build_ui()
        self._load_products()

    def _build_ui(self):
        frame = tk.Frame(self)
        frame.pack(padx=20, pady=20)
        tk.Label(frame, text="Product").grid(row=0, column=0, sticky="w")
        tk.Label(frame, text="Bundle Qty").grid(row=1, column=0, sticky="w")
        self.cmb_product = ttk.Combobox(frame, state="readonly", width=32)
        self.ent_bundles = tk.Entry(frame)
        self.cmb_product.grid(row=0, column=1, pady=8)
        self.ent_bundles.grid(row=1, column=1, pady=8)
        btns = tk.Frame(self)
        btns.pack(pady=10)
        tk.Button(btns, text="Add Item", width=12, command=self._submit).grid(row=0, column=0, padx=6)
        tk.Button(btns, text="Cancel", width=12, command=self.destroy).grid(row=0, column=1, padx=6)

    def _load_products(self):
        conn = self.db_getter()
        cur = conn.cursor(dictionary=True)
        cur.execute(
            """
            SELECT p.product_id, CONCAT(b.brand_name, ' | ', s.size_name, ' | ', t.type_name) AS label
            FROM products p
            JOIN brand b ON p.brand_id = b.brand_id
            JOIN size s ON p.size_id = s.size_id
            JOIN diaper_type t ON p.type_id = t.type_id
            WHERE p.is_active = 1
            ORDER BY b.brand_name, s.size_name
            """
        )
        self.products = cur.fetchall()
        self.cmb_product["values"] = [p["label"] for p in self.products]
        cur.close()
        conn.close()

    def _submit(self):
        if self.cmb_product.current() == -1:
            messagebox.showerror("Error", "Select a product")
            return
        try:
            bundle_qty = int(self.ent_bundles.get())
            if bundle_qty <= 0: raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Invalid quantity (must be positive integer)")
            return

        product_id = self.products[self.cmb_product.current()]["product_id"]

        try:
            # This is the call to your backend
            purchase_backend.add_purchase_item(self.db_getter, self.purchase_id, product_id, bundle_qty)
            if self.on_success: self.on_success()
            self.destroy()

        except Exception as e:
            # PASTE THE DEBUG CODE HERE:
            import traceback
            traceback.print_exc()  # This will print the full technical error in your VS Code terminal
            messagebox.showerror("Detailed Error", f"Backend Error: {str(e)}")