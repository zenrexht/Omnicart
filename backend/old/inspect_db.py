import sqlite3

try:
    conn = sqlite3.connect('backend/database.db', timeout=10)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    print("Tables in database:", tables)
    
    if ('products',) in tables:
        cursor.execute("PRAGMA table_info(products);")
        columns = [col[1] for col in cursor.fetchall()]
        print("Columns in products:", columns)
    conn.close()
except Exception as e:
    print('Failed:', e)
