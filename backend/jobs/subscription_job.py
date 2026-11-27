"""
Job: Gestion des expirations d'abonnements boutique.
- active → grace_period (si renews_at dépassé)
- grace_period → expired + dépublication produits (si grace_period_ends_at dépassé)
Tourne toutes les heures via APScheduler.
"""
import logging
from datetime import timedelta

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from models import ShopSubscription, Product, ProductStatus, utc_now

logger = logging.getLogger(__name__)

GRACE_PERIOD_DAYS = 15


async def run_subscription_job(session: AsyncSession) -> None:
    now = utc_now()

    # 1. active → grace_period si renews_at dépassé
    res_active = await session.exec(
        select(ShopSubscription).where(ShopSubscription.status == "active")
    )
    for sub in res_active.all():
        if sub.renews_at and now > sub.renews_at:
            sub.status = "grace_period"
            sub.grace_period_ends_at = sub.renews_at + timedelta(days=GRACE_PERIOD_DAYS)
            sub.updated_at = now
            logger.info(f"[SubscriptionJob] Store {sub.shop_id} → grace_period until {sub.grace_period_ends_at}")

    # 2. grace_period → expired + dépublication produits sauf 1
    res_grace = await session.exec(
        select(ShopSubscription).where(ShopSubscription.status == "grace_period")
    )
    for sub in res_grace.all():
        if sub.grace_period_ends_at and now > sub.grace_period_ends_at:
            sub.status = "expired"
            sub.updated_at = now
            logger.info(f"[SubscriptionJob] Store {sub.shop_id} → expired, dépublication produits")

            # Récupérer tous les produits actifs triés par date de création
            prods_res = await session.exec(
                select(Product)
                .where(Product.store_id == sub.shop_id)
                .where(Product.status == ProductStatus.ACTIVE)
                .order_by(Product.created_at.asc())
            )
            products = prods_res.all()

            # Garder le 1er (le plus ancien), dépublier les autres
            for p in products[1:]:
                p.status = ProductStatus.DRAFT
                logger.info(f"[SubscriptionJob] Produit {p.id} ({p.title}) dépublié → DRAFT")

    await session.commit()
    logger.info("[SubscriptionJob] Run complete.")
