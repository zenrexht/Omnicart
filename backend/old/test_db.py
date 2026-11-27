import sqlite3

def test_db():
    try:
        conn = sqlite3.connect('database.db', timeout=2.0)
        cursor = conn.cursor()
        
        cursor.execute("PRAGMA table_info(products)")
        print("PRODUCTS:")
        print([col[1] for col in cursor.fetchall()])
        
        cursor.execute("PRAGMA table_info(orders)")
        print("\nORDERS:")
        print([col[1] for col in cursor.fetchall()])
        
        cursor.execute("PRAGMA table_info(order_items)")
        print("\nORDER_ITEMS:")
        print([col[1] for col in cursor.fetchall()])
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_db()
