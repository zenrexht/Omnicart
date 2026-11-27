"""
Migration script: SQLite (database.db) → MySQL (ecommerce_db)
Run from the backend directory with the venv activated:
    python migrate_to_mysql.py
"""
import sqlite3
import json
import sys
import urllib.parse
import pymysql
import pymysql.cursors

# ── Config ──────────────────────────────────────────────────────────────────
SQLITE_PATH = "./database.db"
MYSQL_HOST = "localhost"
MYSQL_PORT = 3306
MYSQL_USER = "root"
MYSQL_PASSWORD = "@#1900"
MYSQL_DB = "ecommerce_db"

# JSON columns per table (need special handling: stored as text in SQLite)
JSON_COLS = {
    "users":              {"roles", "saved_addresses"},
    "stores":             {"coordinates", "social_links", "settings", "stats",
                           "delivery_criteria", "service_config", "proposed_categories",
                           "approval_data"},
    "products":           {"images", "specifications", "delivery_settings",
                           "allowed_delivery_types", "variants"},
    "orders":             {"shipping_address", "billing_address", "shipping_info",
                           "payment_splits", "status_history"},
    "order_items":        {"delivery_tracking_steps"},
    "disputes":           {"evidence_images", "return_evidence", "seller_evidence_images"},
    "transactions":       {"provider_response", "meta_data"},
    "payment_methods":    {"meta_data"},
    "cart_items":         {"variants"},
    "withdrawals":        {"details"},
}

# Insertion order respects foreign-key dependencies
TABLE_ORDER = [
    "categories",
    "users",
    "stores",
    "products",
    "orders",
    "order_items",
    "carts",
    "cart_items",
    "disputes",
    "reviews",
    "notifications",
    "messages",
    "commissions",
    "service_availability",
    "wallet_transactions",
    "store_alerts",
    "transactions",
    "payment_methods",
    "withdrawals",
]


def sqlite_rows(conn_sqlite, table):
    cur = conn_sqlite.cursor()
    cur.execute(f"SELECT * FROM {table}")
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    return cols, rows


def coerce_value(table, col, val):
    """Convert SQLite value to a MySQL-compatible value."""
    if val is None:
        return None

    # JSON columns: SQLite stores as text → keep as string for pymysql JSON column
    if table in JSON_COLS and col in JSON_COLS[table]:
        if isinstance(val, str):
            try:
                parsed = json.loads(val)
                return json.dumps(parsed, ensure_ascii=False)
            except (json.JSONDecodeError, TypeError):
                return val  # leave as-is; MySQL will raise if truly invalid
        return json.dumps(val, ensure_ascii=False)

    # Boolean: SQLite stores as 0/1 integer
    if isinstance(val, int) and val in (0, 1):
        return val  # MySQL TINYINT(1) accepts 0/1 fine

    return val


def migrate():
    print(f"Connecting to SQLite: {SQLITE_PATH}")
    conn_sq = sqlite3.connect(SQLITE_PATH)
    conn_sq.row_factory = None  # raw tuples

    print(f"Connecting to MySQL: {MYSQL_USER}@{MYSQL_HOST}/{MYSQL_DB}")
    conn_my = pymysql.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DB,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )

    try:
        with conn_my.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
        conn_my.commit()

        for table in TABLE_ORDER:
            # Check table exists in SQLite
            chk = conn_sq.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
            ).fetchone()
            if not chk:
                print(f"  [{table}] not found in SQLite, skipping.")
                continue

            cols, rows = sqlite_rows(conn_sq, table)
            if not rows:
                print(f"  [{table}] 0 rows, skipping.")
                continue

            placeholders = ", ".join(["%s"] * len(cols))
            col_names = ", ".join([f"`{c}`" for c in cols])
            sql = (
                f"INSERT IGNORE INTO `{table}` ({col_names}) "
                f"VALUES ({placeholders})"
            )

            batch = []
            for row in rows:
                converted = tuple(
                    coerce_value(table, cols[i], row[i]) for i in range(len(cols))
                )
                batch.append(converted)

            with conn_my.cursor() as cur:
                cur.executemany(sql, batch)
            conn_my.commit()
            print(f"  [{table}] {len(batch)} rows inserted.")

        with conn_my.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
        conn_my.commit()

        print("\nMigration complete.")

    except Exception as e:
        conn_my.rollback()
        print(f"\nERROR: {e}")
        raise
    finally:
        conn_sq.close()
        conn_my.close()


if __name__ == "__main__":
    migrate()
