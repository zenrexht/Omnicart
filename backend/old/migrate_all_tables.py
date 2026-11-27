import sqlite3
import traceback

print("Starting migration for all tables...")
try:
    conn = sqlite3.connect('backend/database.db', timeout=10)
    cursor = conn.cursor()
    
    schema_updates = {
        'stores': {
            'store_category': 'VARCHAR DEFAULT "PRODUCT"',
            'service_config': 'JSON DEFAULT "{}"',
            'proposed_categories': 'JSON DEFAULT "[]"',
            'approval_data': 'JSON DEFAULT "{}"',
            'rejection_reason': 'VARCHAR'
        },
        'orders': {
            'split_payment': 'BOOLEAN DEFAULT 0',
            'driver_requested': 'BOOLEAN DEFAULT 0',
            'driver_assigned_id': 'VARCHAR',
            'funds_released': 'BOOLEAN DEFAULT 0',
            'tacit_validation_at': 'DATETIME',
            'satisfied_at': 'DATETIME',
            'tax_amount': 'FLOAT DEFAULT 0.0'
        },
        'order_items': {
            'booking_start': 'DATETIME',
            'booking_end': 'DATETIME',
            'service_location_address': 'VARCHAR',
            'return_code': 'VARCHAR',
            'return_status': 'VARCHAR',
            'return_initiated_at': 'DATETIME',
            'delivery_tracking_steps': 'JSON DEFAULT "[]"',
            'tracking_number': 'VARCHAR',
            'shipping_fee_released': 'BOOLEAN DEFAULT 0',
            'cancelled_at': 'DATETIME',
            'cancel_reason': 'VARCHAR'
        }
    }
    
    for table, columns_def in schema_updates.items():
        cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}';")
        if cursor.fetchone():
            cursor.execute(f"PRAGMA table_info({table});")
            existing_cols = [col[1] for col in cursor.fetchall()]
            
            for col, definition in columns_def.items():
                if col not in existing_cols:
                    print(f"Adding {col} to {table}")
                    cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col} {definition}")
                
    conn.commit()
    conn.close()
    print('Migration complete')
except Exception as e:
    print('Failed:', e)
    traceback.print_exc()
