import sqlite3

def run_migrations():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Tables and columns to check/add
    migrations = {
        'products': [
            ('tax_rate', 'REAL DEFAULT 0.0'),
            ('return_policy_days', 'INTEGER DEFAULT 0'),
            ('is_returnable', 'BOOLEAN DEFAULT 1'),
            ('min_wholesale_quantity', 'INTEGER DEFAULT 0'),
            ('allowed_delivery_types', 'JSON DEFAULT "[]"'),
        ],
        'orders': [
            ('tax_amount', 'REAL DEFAULT 0.0'),
        ],
        'order_items': [
            ('tax_amount', 'REAL DEFAULT 0.0'),
            ('return_code', 'VARCHAR'),
            ('return_status', 'VARCHAR'),
            ('return_initiated_at', 'DATETIME'),
        ]
    }
    
    log = []
    
    for table, columns in migrations.items():
        cursor.execute(f"PRAGMA table_info({table})")
        existing_cols = [col[1] for col in cursor.fetchall()]
        
        for col_name, col_type in columns:
            if col_name not in existing_cols:
                sql = f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}"
                log.append(f"Executing: {sql}")
                try:
                    cursor.execute(sql)
                    log.append("Success")
                except Exception as e:
                    log.append(f"Error: {e}")
            else:
                log.append(f"Column {col_name} already exists in {table}")
                
    conn.commit()
    conn.close()
    
    with open('migration_log.txt', 'w') as f:
        f.write('\n'.join(log))

if __name__ == "__main__":
    run_migrations()
