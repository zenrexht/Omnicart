"""
Migration: Ajoute les colonnes manquantes dans order_items et autres tables.
Utilise INFORMATION_SCHEMA pour la compatibilité MySQL.
"""
import logging

logger = logging.getLogger(__name__)

MIGRATIONS = [
    # order_items
    ("order_items", "supplier_store_id",       "TEXT"),
    ("order_items", "fulfilled_by",            "TEXT NOT NULL DEFAULT 'SELLER'"),
    ("order_items", "delivery_tracking_steps", "TEXT NOT NULL DEFAULT '[]'"),
    ("order_items", "tracking_number",         "TEXT"),
    ("order_items", "shipping_fee_released",   "TINYINT(1) NOT NULL DEFAULT 0"),
    ("order_items", "cancelled_at",            "DATETIME"),
    ("order_items", "cancel_reason",           "TEXT"),
    # orders
    ("orders", "initial_total_amount",         "DOUBLE NOT NULL DEFAULT 0.0"),
    ("orders", "travel_fee",                   "DOUBLE NOT NULL DEFAULT 0.0"),
    ("orders", "tacit_validation_at",          "DATETIME"),
    ("orders", "satisfied_at",                 "DATETIME"),
    ("orders", "funds_released",               "TINYINT(1) NOT NULL DEFAULT 0"),
    # Séquestre Flux D
    ("orders", "escrow_status",               "VARCHAR(20) NOT NULL DEFAULT 'held'"),
    ("orders", "escrow_release_at",           "DATETIME"),
    # products
    ("products", "supplier_store_id",          "TEXT"),
    ("products", "is_resell",                  "TINYINT(1) NOT NULL DEFAULT 0"),
    ("products", "return_policy_days",         "INT NOT NULL DEFAULT 0"),
    ("products", "condition",                  "VARCHAR(50) NOT NULL DEFAULT 'NEW'"),
    ("products", "allowed_delivery_types",     "TEXT NOT NULL DEFAULT '[]'"),
    ("products", "is_returnable",              "TINYINT(1) NOT NULL DEFAULT 1"),
    ("products", "min_wholesale_quantity",     "INT NOT NULL DEFAULT 0"),
    ("products", "allow_resale",              "TINYINT(1) NOT NULL DEFAULT 0"),
    # stores
    ("stores", "rejection_reason",             "TEXT"),
    ("stores", "service_config",               "TEXT"),
    ("stores", "delivery_criteria",            "TEXT"),
    ("stores", "is_omnicart_visited",          "TINYINT(1) NOT NULL DEFAULT 0"),
    ("stores", "has_legal_docs",               "TINYINT(1) NOT NULL DEFAULT 0"),
    # users — consentement CGU (PRD OmniCart Conformité)
    ("users", "cgu_version",                   "VARCHAR(20)"),
    ("users", "cgu_accepted_at",               "DATETIME"),
    ("users", "marketing_opt_in",              "TINYINT(1) NOT NULL DEFAULT 0"),
    ("users", "marketing_opt_in_at",           "DATETIME"),
]

# Nouvelles tables à créer (SQLModel create_all les gère si la DB est vide)
# Sur une DB existante, les tables manquantes sont créées via init_db → create_all checkfirst=True


async def run_migrations(engine):
    from sqlalchemy import text

    async with engine.begin() as conn:
        # Récupérer le nom de la base depuis l'URL
        db_name = engine.url.database

        for table, column, col_def in MIGRATIONS:
            try:
                result = await conn.execute(text(
                    "SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS "
                    "WHERE TABLE_SCHEMA = :db AND TABLE_NAME = :tbl AND COLUMN_NAME = :col"
                ), {"db": db_name, "tbl": table, "col": column})
                exists = result.scalar() > 0

                if not exists:
                    await conn.execute(
                        text(f"ALTER TABLE `{table}` ADD COLUMN `{column}` {col_def}")
                    )
                    logger.info(f"[Migration] ✅ {table}.{column} ajoutée")
                else:
                    logger.debug(f"[Migration] ⏭  {table}.{column} existe déjà")

            except Exception as e:
                logger.warning(f"[Migration] ⚠️  {table}.{column} — {e}")

    logger.info("[Migration] Toutes les migrations ont été appliquées.")
