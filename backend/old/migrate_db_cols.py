import sqlite3
import traceback

print("Starting migration...")
try:
    conn = sqlite3.connect('backend/database.db', timeout=10)
    cursor = conn.cursor()
    cursor.execute('PRAGMA table_info(products);')
    columns = [col[1] for col in cursor.fetchall()]
    
    expected_columns = {
        'tax_rate': 'FLOAT DEFAULT 0.0',
        'min_wholesale_quantity': 'INTEGER DEFAULT 0',
        'is_resell': 'BOOLEAN DEFAULT 0',
        'original_product_id': 'VARCHAR',
        'supplier_store_id': 'VARCHAR',
        'return_policy_days': 'INTEGER DEFAULT 0',
        'condition': 'VARCHAR DEFAULT "NEW"',
        'service_duration': 'INTEGER',
        'service_location_type': 'VARCHAR',
        'service_area_radius': 'FLOAT',
        'price_per_km': 'FLOAT DEFAULT 0.0',
        'free_zone_radius': 'FLOAT DEFAULT 0.0',
        'buffer_time_minutes': 'INTEGER DEFAULT 0',
        'parallel_slots': 'INTEGER DEFAULT 1',
        'is_hourly': 'BOOLEAN DEFAULT 0',
        'allowed_delivery_types': 'JSON DEFAULT "[]"',
        'has_variants': 'BOOLEAN DEFAULT 0',
        'is_returnable': 'BOOLEAN DEFAULT 1',
        'variants': 'JSON DEFAULT "[]"'
    }
    
    for col, definition in expected_columns.items():
        if col not in columns:
            print(f'Adding {col} to products')
            cursor.execute(f'ALTER TABLE products ADD COLUMN {col} {definition}')
            
    conn.commit()
    conn.close()
    print('Migration complete')
except Exception as e:
    print('Failed:', e)
    traceback.print_exc()
