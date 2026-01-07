"""
Main application entry point – Phase 3 aligned

Responsibilities:
- Application bootstrap
- Top-level navigation (Home / Products / Purchases / Exit)
- Frame switching ONLY (no business logic)

Aligned modules:
- products.py       -> ProductsFrame(parent, db_getter, show_home_callback)
- purchases_ui.py   -> PurchasesFrame(parent, show_home_callback)
- app_db.py         -> get_db_connection()
"""

import tkinter as tk
from tkinter import messagebox

from app_db import get_db_connection
from products import ProductsFrame
from purchases_ui import PurchasesFrame


class SalesInventoryApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Sales and Inventory System")
        self.root.geometry("1100x650")

        # Graceful exit
        self.root.protocol("WM_DELETE_WINDOW", self.on_exit)

        # =============================
        # Top navigation bar
        # =============================
        nav_frame = tk.Frame(self.root)
        nav_frame.pack(fill="x", padx=10, pady=6)

        tk.Button(
            nav_frame,
            text="Home",
            width=12,
            command=self.show_home,
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            nav_frame,
            text="Products",
            width=12,
            command=self.show_products,
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            nav_frame,
            text="Purchases",
            width=12,
            command=self.show_purchases,
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            nav_frame,
            text="Exit",
            width=12,
            command=self.on_exit,
        ).pack(side=tk.RIGHT, padx=5)

        # =============================
        # Main content container
        # =============================
        self.container = tk.Frame(self.root)
        self.container.pack(fill=tk.BOTH, expand=True)

        # Initial screen
        self.show_home()

    # =============================
    # Navigation helpers
    # =============================
    def clear_screen(self):
        for widget in self.container.winfo_children():
            widget.destroy()

    def show_home(self):
        self.clear_screen()
        tk.Label(
            self.container,
            text="Sales and Inventory System",
            font=("Calibri", 24, "bold"),
        ).pack(expand=True)

    def show_products(self):
        self.clear_screen()
        frame = ProductsFrame(
            self.container,
            get_db_connection,
            self.show_home,
        )
        frame.pack(fill=tk.BOTH, expand=True)

    def show_purchases(self):
        self.clear_screen()
        frame = PurchasesFrame(
            self.container,
            self.show_home,
        )
        frame.pack(fill=tk.BOTH, expand=True)

    # =============================
    # Exit handling
    # =============================
    def on_exit(self):
        if messagebox.askyesno("Exit", "Exit the application?"):
            self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    SalesInventoryApp(root)
    root.mainloop()
