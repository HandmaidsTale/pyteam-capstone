"""
Purchases UI (Tkinter) - PrimeD Aligned
Corrected to match the new purchase.py signature.
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from app_db import get_db_connection
import purchase as purchase_backend
from purchase_draft_ui import PurchaseDraftWindow


class PurchasesFrame(tk.Frame):
    def __init__(self, parent, show_home_callback):
        super().__init__(parent)
        self.show_home_callback = show_home_callback

        self.selected_purchase_id = None
        self.selected_status = None

        self._build_ui()
        self._load_purchases()

    def _build_ui(self):
        title = tk.Label(self, text="Purchase Orders", font=("Calibri", 20, "bold"))
        title.pack(pady=10)

        # Navigation
        nav = tk.Frame(self)
        nav.pack(fill="x", padx=15)
        tk.Button(nav, text="← Back", command=self.show_home_callback).pack(side=tk.LEFT)

        # Table
        table_frame = tk.Frame(self)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

        columns = ("id", "date", "supplier", "total", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")

        for col in columns:
            self.tree.heading(col, text=col.capitalize())
            self.tree.column(col, width=120, anchor="center")

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        # Actions
        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="New PO", width=12, command=self._create_po).grid(row=0, column=0, padx=5)
        tk.Button(btn_frame, text="Edit Draft", width=12, command=self._edit_po).grid(row=0, column=1, padx=5)
        tk.Button(btn_frame, text="Finalize/Send", width=12, command=self._finalize_po).grid(row=0, column=2, padx=5)
        tk.Button(btn_frame, text="Mark Received", width=12, command=self._receive_po).grid(row=0, column=3, padx=5)

    def _load_purchases(self):
        self.tree.delete(*self.tree.get_children())
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT p.purchase_id, p.purchase_date, s.supplier_name, p.total_payable, p.status 
            FROM purchase p
            JOIN supplier s ON p.supplier_id = s.supplier_id
            ORDER BY p.purchase_id DESC
        """)
        for r in cur.fetchall():
            self.tree.insert("", tk.END, iid=r['purchase_id'], values=(
                r['purchase_id'], r['purchase_date'], r['supplier_name'],
                f"{r['total_payable']:,.2f}", r['status']
            ))
        cur.close()
        conn.close()

    def _on_select(self, event):
        selected = self.tree.selection()
        if selected:
            self.selected_purchase_id = selected[0]
            item = self.tree.item(self.selected_purchase_id)
            self.selected_status = item['values'][4]

    def _create_po(self):
        # Simplification: Hardcoded for PrimeD (ID 1) as per your setup
        try:
            new_id = purchase_backend.create_purchase(get_db_connection, 1, "Admin")
            self._load_purchases()
            PurchaseDraftWindow(self, get_db_connection, new_id)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _edit_po(self):
        if not self.selected_purchase_id or self.selected_status != 'draft':
            messagebox.showwarning("Warning", "Select a DRAFT to edit")
            return
        PurchaseDraftWindow(self, get_db_connection, self.selected_purchase_id)

    def _finalize_po(self):
        if not self.selected_purchase_id or self.selected_status != 'draft':
            return

        if messagebox.askyesno("Confirm", "Send this PO to supplier?"):
            try:
                # FIXED: Added get_db_connection as the first argument
                purchase_backend.finalize_purchase(get_db_connection, self.selected_purchase_id)
                self._load_purchases()
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def _receive_po(self):
        if not self.selected_purchase_id or self.selected_status != 'ordered':
            messagebox.showwarning("Warning", "Only 'ordered' POs can be received")
            return

        if messagebox.askyesno("Confirm", "Mark as RECEIVED? This will create new inventory batches."):
            try:
                # FIXED: Added get_db_connection as the first argument
                purchase_backend.receive_purchase_and_update_inventory(get_db_connection, self.selected_purchase_id)
                messagebox.showinfo("Success", "Inventory updated (FIFO Batches Created)")
                self._load_purchases()
            except Exception as e:
                messagebox.showerror("Error", str(e))