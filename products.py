import tkinter as tk
from tkinter import ttk
from decimal import Decimal, ROUND_HALF_UP

class ProductsFrame(tk.Frame):
    def __init__(self, parent, db_getter, show_home_callback):
        super().__init__(parent)
        self.db_getter = db_getter
        self.show_home_callback = show_home_callback

        self.create_widgets()
        self.load_products()

    def create_widgets(self):
        # ---------- TOP BAR ----------
        top_bar = tk.Frame(self)
        top_bar.pack(fill="x", padx=12, pady=6)

        btn_back = tk.Button(
            top_bar,
            text="← Back to Home",
            font=("Calibri", 11),
            command=self.show_home_callback
        )
        btn_back.pack(side="left")

        # ---------- TITLE ----------
        title = tk.Label(
            self,
            text="Products / Inventory",
            font=("Calibri", 22, "bold")
        )
        title.pack(pady=10)

        # ---------- TABLE ----------
        table_frame = tk.Frame(self)
        table_frame.pack(padx=25, pady=10, fill="x")

        # Show aggregated inventory: brand, size, type, quantity (pieces),
        # weighted unit cost (per piece), and total cost value
        columns = ("brand", "size", "type", "quantity", "unit_cost", "total_cost")

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=16
        )

        # Headings
        self.tree.heading("brand", text="Brand", anchor="center")
        self.tree.heading("size", text="Size", anchor="center")
        self.tree.heading("type", text="Type", anchor="center")
        self.tree.heading("quantity", text="Quantity (pcs)", anchor="center")
        self.tree.heading("unit_cost", text="Unit Cost (PHP)", anchor="center")
        self.tree.heading("total_cost", text="Total Cost (PHP)", anchor="center")

        # Columns (alignment rules applied)
        self.tree.column("brand", width=220, anchor="w")
        self.tree.column("size", width=90, anchor="w")
        self.tree.column("type", width=180, anchor="w")
        self.tree.column("quantity", width=120, anchor="e")
        self.tree.column("unit_cost", width=120, anchor="e")
        self.tree.column("total_cost", width=140, anchor="e")

        # Scrollbar
        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="x", expand=True)
        scrollbar.pack(side="right", fill="y")

        # ---------- STYLES ----------
        style = ttk.Style()
        style.configure(
            "Treeview.Heading",
            font=("Calibri", 16, "bold")
        )
        style.configure(
            "Treeview",
            font=("Calibri", 12),
            rowheight=26
        )

        # ---------- ACTION BUTTONS ----------
        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=15)

        tk.Button(btn_frame, text="Refresh", width=12, command=self.load_products).grid(row=0, column=0, padx=6)
        tk.Button(btn_frame, text="Add New", width=12).grid(row=0, column=1, padx=6)
        tk.Button(btn_frame, text="Edit", width=12).grid(row=0, column=2, padx=6)
        tk.Button(btn_frame, text="Delete", width=12).grid(row=0, column=3, padx=6)

    def _fmt_money(self, val):
        try:
            d = Decimal(val).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            return f"{d:,.2f}"
        except Exception:
            return "0.00"

    def load_products(self):
        # Clear table
        for row in self.tree.get_children():
            self.tree.delete(row)

        conn = self.db_getter()
        if not conn:
            return

        cur = conn.cursor(dictionary=True)
        # Aggregate batches into inventory rows (brand / size / type)
        cur.execute("""
            SELECT 
                b.brand_name,
                s.size_name,
                t.type_name,
                SUM(p.pieces_per_bundle) AS total_pieces,
                SUM(p.unit_cost * p.pieces_per_bundle) AS total_cost,
                (SUM(p.unit_cost * p.pieces_per_bundle) / SUM(p.pieces_per_bundle)) AS weighted_unit_cost
            FROM products p
            JOIN brand b ON p.brand_id = b.brand_id
            JOIN size s ON p.size_id = s.size_id
            JOIN diaper_type t ON p.type_id = t.type_id
            WHERE p.is_active = 1
            GROUP BY b.brand_name, s.size_name, t.type_name
            ORDER BY b.brand_name, s.size_name, t.type_name
        """)
        rows = cur.fetchall()

        for r in rows:
            total_pieces = int(r["total_pieces"] or 0)
            weighted_unit = float(r["weighted_unit_cost"] or 0)
            total_cost = float(r["total_cost"] or 0)

            self.tree.insert("", tk.END, values=(
                r["brand_name"],
                r["size_name"],
                r["type_name"],
                f"{total_pieces:,}",
                self._fmt_money(weighted_unit),
                self._fmt_money(total_cost),
            ))

        cur.close()
        conn.close()

