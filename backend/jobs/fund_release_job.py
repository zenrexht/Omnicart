"""Fund auto-release background job.

Run periodically (every hour via APScheduler) to automatically confirm
reception and release escrow funds 3 days after the transporteur marks
delivery, if the client has not acted.

Business rules:
  - tacit_validation_at is set by the webhook when status = "delivered"
  - If client clicks "Confirmer Réception" → funds_released = True immediately
  - If client opens a dispute → order_status = DISPUTE → job skips
  - If client initiates a return → job skips (return in progress)
  - 3 days after delivery, if none of the above → auto-release
"""

from datetime import datetime, timezone, timedelta
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from models import Order, OrderItem, OrderStatus, Dispute
from services.wallet_service import release_sale_funds_to_seller
import logging

logger = logging.getLogger(__name__)

# Délai avant auto-confirmation si aucune action client
AUTO_CONFIRM_DAYS = 3


async def run_fund_release_job(session: AsyncSession):
    """
    Vérifie toutes les commandes DELIVERED dont tacit_validation_at est dépassé.
    Libère les fonds si aucun litige ni retour actif.
    """
    now = datetime.now(timezone.utc)
    now_naive = datetime.utcnow()   # pour comparer avec les datetimes naïfs en DB

    # ── 1. Commandes DELIVERED avec timer expiré ──────────────────────────────
    stmt = select(Order).where(
        Order.order_status == OrderStatus.DELIVERED,
        Order.funds_released == False,
        Order.tacit_validation_at != None,
    )
    result = await session.exec(stmt)
    candidates = result.all()

    released = []
    skipped  = []

    for order in candidates:
        val_at = order.tacit_validation_at

        # Comparer naive vs naive
        if val_at and val_at.tzinfo:
            val_at = val_at.replace(tzinfo=None)
        if val_at is None or val_at > now_naive:
            continue   # Timer pas encore écoulé

        try:
            await session.refresh(order, attribute_names=["items"])

            # Skip si litige ouvert
            dispute_stmt = select(Dispute).where(
                Dispute.order_id == order.id,
                Dispute.status.in_(["OPEN", "SELLER_RESPONDED", "INVESTIGATION"])
            )
            dispute = (await session.exec(dispute_stmt)).first()
            if dispute:
                skipped.append({"order_id": order.id, "reason": "dispute_open"})
                continue

            # Skip si retour en cours sur un des items
            has_active_return = any(
                getattr(item, "return_status", None) in ("INITIATED", "PARTIAL_OFFER")
                for item in order.items
            )
            if has_active_return:
                skipped.append({"order_id": order.id, "reason": "return_active"})
                continue

            # Libérer les fonds + passer COMPLETED + mettre à jour escrow
            res = await release_sale_funds_to_seller(
                session, order, released_by="SYSTEM_AUTO"
            )
            order.order_status = OrderStatus.COMPLETED
            order.escrow_status = "released"

            # Ajouter à l'historique
            history = list(order.status_history or [])
            if "COMPLETED" not in {h.get("status") for h in history}:
                history.append({
                    "status":    "COMPLETED",
                    "timestamp": now.isoformat(),
                    "note":      f"Confirmation automatique — {AUTO_CONFIRM_DAYS} jours sans action client",
                })
                order.status_history = history

            session.add(order)
            released.append({"order_id": order.id, "result": res})
            logger.info(f"[AutoConfirm] Commande {order.id} auto-confirmée et fonds libérés")

        except Exception as e:
            logger.error(f"[fund_release_job] Erreur commande {order.id}: {e}")

    # ── 2. Filet de sécurité : commandes SHIPPED avec transporteur livré ──────
    # Si le webhook a raté la mise à jour order_status → DELIVERED, vérifier
    # via shipping_info.transporteur_status et tacit_validation_at > 3 jours
    import json
    shipped_stmt = select(Order).where(
        Order.order_status == OrderStatus.SHIPPED,
        Order.funds_released == False,
        Order.shipping_info != None,
    )
    shipped_result = await session.exec(shipped_stmt)
    shipped_orders = shipped_result.all()

    for order in shipped_orders:
        si = order.shipping_info or {}
        # Chercher un transporteur_status = 'delivered' dans shipping_info
        transporteur_delivered = any(
            isinstance(v, dict) and v.get("transporteur_status") == "delivered"
            for v in si.values()
        )
        if not transporteur_delivered:
            continue

        # Récupérer la date de livraison depuis shipping_info
        delivered_at_str = next(
            (v.get("delivered_at") for v in si.values()
             if isinstance(v, dict) and v.get("delivered_at")),
            None
        )
        if not delivered_at_str:
            continue

        try:
            delivered_at = datetime.fromisoformat(delivered_at_str.replace("Z", "+00:00"))
            if delivered_at.tzinfo:
                delivered_at = delivered_at.replace(tzinfo=None)
            if (now_naive - delivered_at).days < AUTO_CONFIRM_DAYS:
                continue   # Pas encore 3 jours

            # Corriger le statut + libérer
            await session.refresh(order, attribute_names=["items"])
            order.order_status = OrderStatus.DELIVERED
            order.tacit_validation_at = now_naive  # déclencher immédiatement
            session.add(order)
            logger.info(f"[AutoConfirm] Commande SHIPPED {order.id} corrigée → DELIVERED (filet)")

        except Exception as e:
            logger.error(f"[fund_release_job] Filet commande {order.id}: {e}")

    await session.commit()
    logger.info(
        f"[fund_release_job] ✓ Libérées: {len(released)} | Ignorées: {len(skipped)}"
    )
    return {"released": released, "skipped": skipped}
