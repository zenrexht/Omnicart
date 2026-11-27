"""
Migration: Add delivery_mode column to order_items table
Run once: python backend/migrations/add_delivery_mode.py
"""
import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), "../database.db")

conn = sqlite3.connect(db_path)
try:
    conn.execute("ALTER TABLE order_items ADD COLUMN delivery_mode TEXT DEFAULT NULL")
    conn.commit()
    print("[OK] Migration reussie : colonne 'delivery_mode' ajoutee a order_items")
except sqlite3.OperationalError as e:
    if "duplicate column name" in str(e):
        print("[INFO] Colonne 'delivery_mode' deja presente -- migration ignoree.")
    else:
        raise
finally:
    conn.close()

