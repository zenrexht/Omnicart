import sqlite3
import os

# Define the path to the database
# Script is in scripts/, DB is in backend/
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE_PATH = os.path.join(BASE_DIR, "database.db")

def clear_orders():
    if not os.path.exists(DATABASE_PATH):
        print(f"Database not found at {DATABASE_PATH}")
        return

    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Disable foreign key constraints temporarily to avoid issues if any
        cursor.execute("PRAGMA foreign_keys = OFF;")
        
        # Delete items first (usually the child table)
        print("Deleting order_items...")
        cursor.execute("DELETE FROM order_items;")
        
        # Delete orders
        print("Deleting orders...")
        cursor.execute("DELETE FROM orders;")
        
        # If there are dispute or status_history tables linked, we might want to clear them too
        # But for now, user asked for orders.
        
        conn.commit()
        print("Successfully cleared all orders and order items.")
        
    except Exception as e:
        print(f"Error clearing orders: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    clear_orders()
