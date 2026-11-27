"""
Webhook interne : reçoit les événements du service TransporteurPro.
Sécurisé par signature HMAC-SHA256 dans X-Transporteur-Signature.
"""
import os
import hmac
import hashlib
import logging
from datetime import datetime, timezone, timedelta

import copy
from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.orm.attributes import flag_modified
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from database import get_session
from models import Order, OrderItem, DeliveryStatus, OrderStatus, Notification, User, can_transition

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

WEBHOOK_SECRET = os.getenv("TRANSPORTEUR_WEBHOOK_SECRET", "")

_DELIVERY_MAP = {
    # accepted = livreur en route vers le vendeur pour récupérer
    # → reste PREPARING (le colis est prêt, livreur pas encore là)
    "accepted":   DeliveryStatus.PREPARING,
    # in_transit = livreur a récupéré le colis chez le vendeur
    # → SHIPPED : c'est ici que le statut passe "expédié"
    "in_transit": DeliveryStatus.SHIPPED,
    "delivered":  DeliveryStatus.DELIVERED,
    "cancelled":  DeliveryStatus.CANCELLED,
}

_ORDER_STATUS_MAP = {
    "in_transit": OrderStatus.SHIPPED,
    "delivered":  OrderStatus.DELIVERED,
}

_LABELS = {
    "accepted":   "Livreur assigné — en route pour récupérer le colis",
    "in_transit": "Colis pris en charge — en route vers vous",
    "delivered":  "Colis livré",
    "cancelled":  "Livraison annulée par le livreur",
}

_NOTIF_TITLES = {
    "accepted":   "Livreur assigné",
    "in_transit": "Votre colis est en route",
    "delivered":  "Colis livré !",
    "cancelled":  "Livraison annulée",
}


def _verify_signature(body: bytes, header_sig: str) -> bool:
    if not WEBHOOK_SECRET:
        return True
    expected = hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header_sig or "")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@router.post("/transporteur")
async def handle_transporteur_webhook(
    request: Request,
    db: AsyncSession = Depends(get_session),
):
    body = await request.body()
    sig  = request.headers.get("X-Transporteur-Signature", "")

    if not _verify_signature(body, sig):
        logger.warning("Webhook transporteur : signature invalide")
        raise HTTPException(status_code=401, detail="Signature invalide")

    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Payload JSON invalide")

    event         = payload.get("event", "")
    mission_id    = payload.get("mission_id")
    order_ref     = payload.get("order_ref")
    status        = payload.get("status", "")
    livreur_id    = payload.get("livreur_id")
    tracking_code = payload.get("tracking_code")
    ts            = payload.get("timestamp", _now_iso())

    logger.info(f"Webhook: {event} | mission={mission_id} | order={order_ref} | status={status}")

    if not order_ref:
        return {"received": True, "updated": False, "reason": "no_order_ref"}

    # ── 1. Trouver la commande ────────────────────────────────────────────────
    stmt  = select(Order).where(Order.order_number == order_ref)
    order = (await db.exec(stmt)).first()

    if not order:
        logger.warning(f"Webhook: commande {order_ref} introuvable")
        return {"received": True, "updated": False, "reason": "order_not_found"}

    # ── 2. Identifier le store via mission_id dans shipping_info ─────────────
    target_store_id = None
    if order.shipping_info and mission_id:
        for sid, info in order.shipping_info.items():
            if isinstance(info, dict) and info.get("transporteur_mission_id") == mission_id:
                target_store_id = sid
                break

    # ── 3. Mettre à jour les OrderItems ──────────────────────────────────────
    new_delivery_status = _DELIVERY_MAP.get(status)
    updated_items = 0

    if new_delivery_status:
        items_res   = await db.exec(select(OrderItem).where(OrderItem.order_id == order.id))
        order_items = items_res.all()

        for item in order_items:
            # Si on connait le store exact → ne mettre à jour que ses items
            # Sinon fallback : tous les items avec un mode transport
            if target_store_id:
                if item.store_id != target_store_id:
                    continue
            else:
                mode = (item.delivery_mode or "").upper()
                if mode not in {"TRANSPORT", "EXPRESS", "STORE_DELIVERY", "CARRIER_PAID"}:
                    continue

            # Vérifier la machine d'état avant d'appliquer
            if not can_transition(item.delivery_status, new_delivery_status):
                logger.warning(
                    f"[webhook] Transition rejetée pour item {item.id} : "
                    f"{item.delivery_status} → {new_delivery_status} (mission {mission_id})"
                )
                continue

            item.delivery_status = new_delivery_status

            steps = list(item.delivery_tracking_steps or [])

            # Éviter les doublons : ne pas ajouter si ce statut existe déjà
            existing = {s.get("status") for s in steps}
            if status not in existing:
                steps = copy.deepcopy(steps)
                steps.append({
                    "status":     status,
                    "label":      _LABELS.get(status, status),
                    "timestamp":  ts,
                    "mission_id": mission_id,
                    "livreur_id": livreur_id,
                })
                item.delivery_tracking_steps = steps
                flag_modified(item, "delivery_tracking_steps")

            db.add(item)
            updated_items += 1

    # ── 4. Mettre à jour shipping_info (statut live) ──────────────────────────
    # deepcopy obligatoire : SQLAlchemy ne détecte pas les mutations de dicts imbriqués
    if order.shipping_info and mission_id:
        updated_info = copy.deepcopy(dict(order.shipping_info))
        for sid, info in updated_info.items():
            if isinstance(info, dict) and info.get("transporteur_mission_id") == mission_id:
                info["transporteur_status"] = status
                if tracking_code:
                    info["tracking_code"] = tracking_code
                if status == "accepted":
                    info["accepted_at"] = ts
                if status == "in_transit":
                    info["pickup_at"] = ts
                if status == "delivered":
                    info["delivered_at"] = ts
        order.shipping_info = updated_info
        flag_modified(order, "shipping_info")

    # ── 5. Mettre à jour le statut global de la commande ─────────────────────
    new_order_status = _ORDER_STATUS_MAP.get(status)
    if new_order_status:
        order.order_status = new_order_status
        flag_modified(order, "order_status")

        # ── Validation tacite automatique (3 jours) ───────────────────────────
        # Déclenché à la livraison par le livreur : si le client ne confirme
        # pas dans 3 jours, le job APScheduler libère les fonds automatiquement.
        if status == "delivered" and not order.funds_released:
            now_naive = datetime.utcnow()
            order.tacit_validation_at = now_naive + timedelta(days=3)
        history = copy.deepcopy(list(order.status_history or []))
        # Éviter les doublons : n'ajouter que si ce statut n'est pas déjà présent
        existing_statuses = {h.get("status") for h in history}
        if new_order_status.value not in existing_statuses:
            history.append({
                "status":    new_order_status.value,
                "timestamp": ts,
                "note":      f"Mis à jour par le transporteur (mission {mission_id})",
            })
            order.status_history = history
            flag_modified(order, "status_history")

    order.updated_at = datetime.now(timezone.utc)
    db.add(order)
    await db.commit()

    logger.info(f"Commande {order_ref} mise à jour: status={status}, items={updated_items}")

    # ── 6. Notification in-app + WebSocket au client ──────────────────────────
    notif_title = _NOTIF_TITLES.get(status)
    if notif_title and order.customer_id:
        try:
            notif_msg = _LABELS.get(status, status)
            notif = Notification(
                user_id=order.customer_id,
                notification_type=f"delivery_{status}",
                title=notif_title,
                message=f"Commande #{order_ref} — {notif_msg}",
            )
            db.add(notif)
            await db.commit()

            # WebSocket temps réel
            try:
                from routers.messages import manager as ws_manager
                await ws_manager.send(order.customer_id, {
                    "type":          "order_status",
                    "order_ref":     order_ref,
                    "status":        status,
                    "label":         notif_msg,
                    "mission_id":    mission_id,
                    "tracking_code": tracking_code,
                    "timestamp":     ts,
                })
            except Exception as ws_err:
                logger.debug(f"WS push échoué (client hors ligne): {ws_err}")

            # Email de tracking quand le livreur accepte
            if status == "accepted" and tracking_code:
                try:
                    from email_service import send_tracking_email
                    frontend_url = os.getenv("FRONTEND_URL", "https://app.infinity-cycle.com")
                    tracking_url = f"{frontend_url}/track/{tracking_code}"

                    customer = await db.get(User, order.customer_id)
                    if customer and customer.email:
                        await send_tracking_email(
                            to_email=customer.email,
                            first_name=customer.first_name or "Client",
                            order_ref=order_ref,
                            tracking_code=tracking_code,
                            tracking_url=tracking_url,
                        )
                        logger.info(f"Email tracking envoyé à {customer.email} — code: {tracking_code}")
                except Exception as mail_err:
                    logger.warning(f"Email tracking non-bloquant: {mail_err}")

        except Exception as ne:
            logger.warning(f"Notification error (non-bloquant): {ne}")

    return {
        "received":      True,
        "updated":       True,
        "items_updated": updated_items,
        "store_id":      target_store_id,
        "order_status":  new_order_status.value if new_order_status else None,
    }
