
import sqlite3
import os

# Connect to database
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Adjust path to point to root backend/database.db
DB_PATH = os.path.join(BASE_DIR, "..", "database.db")

print(f"Connecting to database at {DB_PATH}")

try:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Add store_category column
    try:
        print("Adding store_category column...")
        cursor.execute("ALTER TABLE stores ADD COLUMN store_category VARCHAR DEFAULT 'PRODUCT'")
        print("store_category added.")
    except sqlite3.OperationalError as e:
        print(f"Skipped store_category (likely exists): {e}")

    # Add service_config column
    try:
        print("Adding service_config column...")
        cursor.execute("ALTER TABLE stores ADD COLUMN service_config JSON DEFAULT NULL")
        print("service_config added.")
    except sqlite3.OperationalError as e:
        print(f"Skipped service_config (likely exists): {e}")

    conn.commit()
    conn.close()
    print("Migration completed successfully.")

except Exception as e:
    print(f"Migration failed: {e}")
