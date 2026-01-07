import tkinter as tk
from tkinter import ttk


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
            text="Products",
            font=("Calibri", 22, "bold")
        )
        title.pack(pady=10)

        # ---------- TABLE ----------
        table_frame = tk.Frame(self)
        table_frame.pack(padx=25, pady=10, fill="x")

        columns = ("brand", "size", "type", "unit_cost")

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
        self.tree.heading("unit_cost", text="Unit Cost", anchor="center")

        # Columns (alignment rules applied)
        self.tree.column("brand", width=220, anchor="w")
        self.tree.column("size", width=90, anchor="w")
        self.tree.column("type", width=180, anchor="w")
        self.tree.column("unit_cost", width=120, anchor="e")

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

        tk.Button(btn_frame, text="Add New", width=12).grid(row=0, column=0, padx=6)
        tk.Button(btn_frame, text="Edit", width=12).grid(row=0, column=1, padx=6)
        tk.Button(btn_frame, text="Delete", width=12).grid(row=0, column=2, padx=6)

    def load_products(self):
        # Clear table
        for row in self.tree.get_children():
            self.tree.delete(row)

        conn = self.db_getter()
        if not conn:
            return

        cur = conn.cursor()
        cur.execute("""
            SELECT 
                b.brand_name,
                s.size_name,
                t.type_name,
                p.unit_cost
            FROM products p
            JOIN brand b ON p.brand_id = b.brand_id
            JOIN size s ON p.size_id = s.size_id
            JOIN diaper_type t ON p.type_id = t.type_id
            ORDER BY b.brand_name, s.size_name
        """)

        for row in cur.fetchall():
            self.tree.insert("", "end", values=row)

        cur.close()
        conn.close()
