"""
Router: Abonnements Boutique (Flux B.8)
Palier gratuit = 1 produit. Abonnement annuel = 5 000 HTG.
Statuts: free | active | grace_period | expired
"""
import logging
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import select, func
from sqlmodel.ext.asyncio.session import AsyncSession

from auth import get_current_user_id
from database import get_session
from models import ShopSubscription, Store, Product, ProductStatus, utc_now

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])

FREE_PRODUCT_LIMIT = 1
SUBSCRIPTION_FEE_HTG = 5000.0
SUBSCRIPTION_DURATION_DAYS = 365
GRACE_PERIOD_DAYS = 15


def _is_sub_active(sub: ShopSubscription) -> bool:
    return sub.status in ("free", "active", "grace_period")


@router.get("/my-store/{store_id}")
async def get_store_subscription(
    store_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Retourne le statut d'abonnement de la boutique + nombre de produits actifs."""
    store = await db.get(Store, store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Boutique introuvable")
    if store.owner_id != user_id:
        raise HTTPException(status_code=403, detail="Accès refusé")

    # Compte les produits actifs
    count_res = await db.exec(
        select(func.count(Product.id))
        .where(Product.store_id == store_id)
        .where(Product.status == ProductStatus.ACTIVE)
    )
    product_count = count_res.one()

    # Abonnement (créer l'entrée free si elle n'existe pas encore)
    sub_res = await db.exec(
        select(ShopSubscription).where(ShopSubscription.shop_id == store_id)
    )
    sub = sub_res.first()
    if not sub:
        sub = ShopSubscription(shop_id=store_id, status="free")
        db.add(sub)
        await db.commit()
        await db.refresh(sub)

    can_add_product = _is_sub_active(sub) and (
        sub.status != "free" or product_count < FREE_PRODUCT_LIMIT
    )

    return {
        "store_id": store_id,
        "subscription_status": sub.status,
        "product_count": product_count,
        "free_limit": FREE_PRODUCT_LIMIT,
        "can_add_product": can_add_product,
        "renews_at": sub.renews_at,
        "grace_period_ends_at": sub.grace_period_ends_at,
        "subscription_fee_htg": SUBSCRIPTION_FEE_HTG,
    }


class ActivateSubscriptionRequest(BaseModel):
    store_id: str
    amount_paid: float
    annex_version: str = "1.0"


@router.post("/activate")
async def activate_subscription(
    data: ActivateSubscriptionRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """
    Active ou renouvelle l'abonnement payant d'une boutique.
    (Appelé après confirmation de paiement MonCash/virement.)
    """
    store = await db.get(Store, data.store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Boutique introuvable")
    if store.owner_id != user_id:
        raise HTTPException(status_code=403, detail="Accès refusé")

    if data.amount_paid < SUBSCRIPTION_FEE_HTG:
        raise HTTPException(
            status_code=400,
            detail=f"Montant insuffisant. Minimum requis : {SUBSCRIPTION_FEE_HTG} HTG",
        )

    sub_res = await db.exec(
        select(ShopSubscription).where(ShopSubscription.shop_id == data.store_id)
    )
    sub = sub_res.first()
    now = utc_now()

    if sub is None:
        sub = ShopSubscription(shop_id=data.store_id)
        db.add(sub)

    sub.status = "active"
    sub.amount_paid = data.amount_paid
    sub.annex_version = data.annex_version
    sub.started_at = now
    sub.renews_at = now + timedelta(days=SUBSCRIPTION_DURATION_DAYS)
    sub.grace_period_ends_at = None
    sub.updated_at = now

    await db.commit()
    await db.refresh(sub)

    logger.info(f"[Subscription] Activated for store={data.store_id} renews_at={sub.renews_at}")
    return {
        "activated": True,
        "store_id": data.store_id,
        "status": sub.status,
        "renews_at": sub.renews_at,
    }
