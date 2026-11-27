"""
Migration Script: Fix order_items table - add all missing columns
Resolves: sqlite3.OperationalError: no such column: order_items.supplier_store_id
"""
import sqlite3
import traceback
import os

# Support running from project root OR backend folder
db_paths = [
    'backend/database.db',
    'database.db',
]

db_path = None
for path in db_paths:
    if os.path.exists(path):
        db_path = path
        break

if not db_path:
    print("ERROR: database.db not found! Make sure you run this from the project root.")
    exit(1)

print(f"Found database at: {db_path}")
print("Starting migration for order_items table...\n")

try:
    conn = sqlite3.connect(db_path, timeout=10)
    cursor = conn.cursor()

    # === ORDER_ITEMS: All columns required by current models.py ===
    order_items_columns = {
        # Dropshipping fields (MISSING - cause of the 500 error)
        'supplier_store_id':        'VARCHAR',
        'fulfilled_by':             'VARCHAR DEFAULT "SELLER"',
        # Precise booking slots
        'booking_start':            'DATETIME',
        'booking_end':              'DATETIME',
        'service_location_address': 'VARCHAR',
        # Return management
        'return_code':              'VARCHAR',
        'return_status':            'VARCHAR',
        'return_initiated_at':      'DATETIME',
        # Tracking & shipping
        'delivery_tracking_steps':  'JSON DEFAULT "[]"',
        'tracking_number':          'VARCHAR',
        'shipping_fee_released':    'BOOLEAN DEFAULT 0',
        # Cancellation
        'cancelled_at':             'DATETIME',
        'cancel_reason':            'VARCHAR',
        # Tax
        'tax_amount':               'FLOAT DEFAULT 0.0',
    }

    # === ORDERS: Extra columns ===
    orders_columns = {
        'split_payment':        'BOOLEAN DEFAULT 0',
        'driver_requested':     'BOOLEAN DEFAULT 0',
        'driver_assigned_id':   'VARCHAR',
        'funds_released':       'BOOLEAN DEFAULT 0',
        'tacit_validation_at':  'DATETIME',
        'satisfied_at':         'DATETIME',
        'tax_amount':           'FLOAT DEFAULT 0.0',
        'initial_total_amount': 'FLOAT DEFAULT 0.0',
        'travel_fee':           'FLOAT DEFAULT 0.0',
    }

    # === STORES: Extra columns ===
    stores_columns = {
        'store_category':       'VARCHAR DEFAULT "PRODUCT"',
        'service_config':       'JSON DEFAULT "{}"',
        'proposed_categories':  'JSON DEFAULT "[]"',
        'approval_data':        'JSON DEFAULT "{}"',
        'rejection_reason':     'VARCHAR',
        'address_details':      'VARCHAR',
    }

    # === PRODUCTS: Extra columns ===
    products_columns = {
        'tax_rate':                  'FLOAT DEFAULT 0.0',
        'min_wholesale_quantity':    'INTEGER DEFAULT 0',
        'is_resell':                 'BOOLEAN DEFAULT 0',
        'original_product_id':       'VARCHAR',
        'supplier_store_id':         'VARCHAR',
        'return_policy_days':        'INTEGER DEFAULT 0',
        'condition':                 'VARCHAR DEFAULT "NEW"',
        'service_duration':          'INTEGER',
        'service_location_type':     'VARCHAR',
        'service_area_radius':       'FLOAT',
        'price_per_km':              'FLOAT DEFAULT 0.0',
        'free_zone_radius':          'FLOAT DEFAULT 0.0',
        'buffer_time_minutes':       'INTEGER DEFAULT 0',
        'parallel_slots':            'INTEGER DEFAULT 1',
        'is_hourly':                 'BOOLEAN DEFAULT 0',
        'allowed_delivery_types':    'JSON DEFAULT "[]"',
        'has_variants':              'BOOLEAN DEFAULT 0',
        'is_returnable':             'BOOLEAN DEFAULT 1',
        'variants':                  'JSON DEFAULT "[]"',
        'wholesale_price':           'FLOAT',
        'discount_price':            'FLOAT',
        'cost_price':                'FLOAT',
    }

    all_migrations = {
        'order_items': order_items_columns,
        'orders':      orders_columns,
        'stores':      stores_columns,
        'products':    products_columns,
    }

    total_added = 0

    for table, columns_def in all_migrations.items():
        cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}';")
        if not cursor.fetchone():
            print(f"  [SKIP] Table '{table}' does not exist yet.\n")
            continue

        cursor.execute(f"PRAGMA table_info({table});")
        existing_cols = [col[1] for col in cursor.fetchall()]

        added_in_table = 0
        for col, definition in columns_def.items():
            if col not in existing_cols:
                print(f"  [ADD] {table}.{col}  ({definition})")
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col} {definition}")
                added_in_table += 1
                total_added += 1
            else:
                print(f"  [OK]  {table}.{col} already exists")

        print(f"  --> {added_in_table} column(s) added to '{table}'\n")

    conn.commit()
    conn.close()

    print(f"\n✅ Migration COMPLETE — {total_added} total column(s) added.")
    print("Restart your backend server to apply the changes.")

except Exception as e:
    print(f"\n❌ Migration FAILED: {e}")
    traceback.print_exc()
