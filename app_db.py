"""
Database connection helper

Single responsibility:
- Provide MySQL connections to the application

Used by:
- main.py
- products.py
- purchases_ui.py
- purchase.py
"""

import mysql.connector
from mysql.connector import Error


DB_CONFIG = {
    "host": "localhost",
    "user": "devuser",
    "password": "Mayayako0381!",
    "database": "diaper_inventory",
}


def get_db_connection():
    """
    Returns a new MySQL connection.
    Raises a clear error if connection fails.
    """
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Error as e:
        raise RuntimeError(f"Database connection failed: {e}")
