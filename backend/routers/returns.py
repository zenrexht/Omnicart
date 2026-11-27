import uuid
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

logger = logging.getLogger(__name__)
from sqlmodel import select, col
from pydantic import BaseModel
from sqlalchemy.orm.attributes import flag_modified

from database import get_session
from sqlmodel.ext.asyncio.session import AsyncSession
from models import User, Order, OrderItem, Store, DeliveryStatus, Dispute, Product
from routers.auth import get_current_user
from sanitize import sanitize_reason, sanitize_short

router = APIRouter(prefix="/returns", tags=["returns"])

RETURN_REASONS = [
    "Article défectueux / endommagé",
    "Produit non conforme à la description",
    "Mauvaise taille / couleur",
    "Article non reçu",
    "Commande en double",
    "Je me suis trompé de commande",
    "Autre",
]


def utc_now():
    return datetime.now(timezone.utc)


# ── Schémas ───────────────────────────────────────────────────────────────────

class ReturnInitiateRequest(BaseModel):
    order_item_id: str
    reason: str
    description: Optional[str] = None


class ProcessReturnRequest(BaseModel):
    action: str                      # ACCEPT | PARTIAL_REFUND | REJECT
    refund_amount: Optional[float] = None
    reason: Optional[str] = None


class RespondPartialRequest(BaseModel):
    accept: bool                     # True = accepter l'offre | False = refuser → litige


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _refund_client_wallet(session: AsyncSession, order: Order, amount: float, note: str):
    """Crédite le wallet du client et enregistre la transaction."""
    from models import User as UserModel, WalletTransaction, WalletTransactionType, WalletTransactionReason
    client = await session.get(UserModel, order.customer_id)
    if client:
        bal_before = client.wallet_balance or 0.0
        client.wallet_balance = round(bal_before + amount, 2)
        tx = WalletTransaction(
            user_id=order.customer_id,
            order_id=order.id,
            amount=amount,
            balance_before=bal_before,
            balance_after=client.wallet_balance,
            transaction_type=WalletTransactionType.CREDIT,
            reason=WalletTransactionReason.REFUND_CLIENT,
            note=note,
        )
        session.add(client)
        session.add(tx)


async def _debit_seller_for_return(
    session: AsyncSession, order: Order, item: OrderItem, refund_amount: float
):
    """
    Si les fonds ont déjà été libérés au vendeur (funds_released=True),
    débite son wallet du montant net qu'il avait reçu (refund × 95%).
    La commission (5%) est absorbée par la plateforme comme coût du retour.
    """
    if not order.funds_released:
        return  # Fonds encore en escrow — pas de débit vendeur

    from models import WalletTransactionType, WalletTransactionReason
    from services.wallet_service import _record_wallet_tx

    seller_net = round(refund_amount * 0.95, 2)  # montant que le vendeur avait reçu
    if seller_net <= 0:
        return

    store = await session.get(Store, item.store_id)
    if not store:
        return

    seller = await session.get(User, store.owner_id)
    if not seller or seller.wallet_balance < seller_net:
        # Solde insuffisant — débit partiel ou log
        logger.warning(
            f"[return] Vendeur {store.owner_id} solde insuffisant pour débit retour "
            f"#{item.return_code} ({seller_net:.2f} HTG)"
        )
        seller_net = min(seller_net, seller.wallet_balance or 0)

    if seller_net > 0:
        await _record_wallet_tx(
            session=session,
            user_id=store.owner_id,
            amount=seller_net,
            tx_type=WalletTransactionType.DEBIT,
            reason=WalletTransactionReason.REFUND_SELLER,
            order_id=order.id,
            store_id=store.id,
            note=(
                f"Débit retour #{item.return_code} — client remboursé {refund_amount:.2f} HTG, "
                f"vendeur débité {seller_net:.2f} HTG (net reçu × 95%)"
            ),
        )


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/reasons")
async def get_return_reasons():
    """Liste des raisons de retour disponibles."""
    return {"reasons": RETURN_REASONS}


@router.post("/initiate")
async def initiate_return(
    request: ReturnInitiateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Client initie un retour pour un article spécifique."""

    # 1. Charger l'article
    item = (await session.exec(select(OrderItem).where(OrderItem.id == request.order_item_id))).first()
    if not item:
        raise HTTPException(status_code=404, detail="Article introuvable.")

    # 2. Vérifier que la commande appartient au client
    order = await session.get(Order, item.order_id)
    if not order or order.customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Non autorisé.")

    # 3. Pas de retour en double
    if item.return_code or item.return_status:
        raise HTTPException(status_code=400, detail=f"Un retour est déjà en cours (statut: {item.return_status}).")

    # 4. Vérifier l'éligibilité du produit
    product = None
    if item.product_id:
        product = (await session.exec(select(Product).where(Product.id == item.product_id))).first()
    if product and not product.is_returnable:
        raise HTTPException(status_code=400, detail="Ce produit n'est pas éligible aux retours.")

    # 5. Vérifier la fenêtre de retour (return_policy_days)
    if product and getattr(product, 'return_policy_days', None):
        days_limit = product.return_policy_days
        initiated_at = item.return_initiated_at or utc_now()
        # Utiliser la date de livraison ou de création de commande comme référence
        ref_date = order.updated_at or order.created_at
        if ref_date:
            if ref_date.tzinfo is None:
                ref_date = ref_date.replace(tzinfo=timezone.utc)
            deadline = ref_date + timedelta(days=days_limit)
            if utc_now() > deadline:
                raise HTTPException(
                    status_code=400,
                    detail=f"La fenêtre de retour de {days_limit} jours est expirée."
                )

    # 6. Valider et nettoyer la raison
    reason = sanitize_reason(request.reason)
    if not reason:
        raise HTTPException(status_code=400, detail="Une raison de retour est obligatoire.")
    request.reason      = reason
    request.description = sanitize_reason(request.description)

    # 7. Générer le code retour RET-XXXX-YYYY
    short_uuid = str(uuid.uuid4()).split('-')[0].upper()
    user_part  = current_user.id.split('-')[0].upper()[:4]
    return_code = f"RET-{user_part}-{short_uuid}"

    # 8. Mettre à jour l'article
    item.return_code        = return_code
    item.return_status      = "INITIATED"
    item.return_initiated_at = utc_now()
    steps = list(item.delivery_tracking_steps or [])
    steps.append({
        "status":    "RETURN_INITIATED",
        "label":     f"Retour demandé : {request.reason}",
        "note":      request.description or "",
        "timestamp": utc_now().isoformat(),
    })

    # 9. Créer une mission retour dans TransporteurPro si livraison via transporteur
    return_mission_id = None
    shipping_info     = order.shipping_info or {}
    store_shipping    = shipping_info.get(item.store_id, {}) if isinstance(shipping_info, dict) else {}

    if isinstance(store_shipping, dict) and store_shipping.get("transporteur_mission_id"):
        try:
            from services.transporteur_service import create_shipping_mission
            store_obj = await session.get(Store, item.store_id)

            # Adresse client (expéditeur retour)
            ship = order.shipping_address or {}
            client_name    = ship.get("name", f"{ship.get('first_name','')} {ship.get('last_name','')}").strip() or "Client"
            client_address = (ship.get("address", "") + (f", {ship.get('city','')}" if ship.get("city") else "")).strip(", ")
            client_coords  = ship.get("coordinates") or {}
            client_lat     = client_coords.get("lat")
            client_lng     = client_coords.get("lng") or client_coords.get("lon")

            # Adresse boutique (destinataire retour)
            store_address = getattr(store_obj, "address", None) or (store_obj.name if store_obj else "Boutique")
            store_coords  = getattr(store_obj, "coordinates", {}) or {}
            store_lat     = store_coords.get("lat")
            store_lng     = store_coords.get("lon") or store_coords.get("lng")

            return_mission = await create_shipping_mission(
                order_ref      = order.order_number,
                store_name     = store_obj.name if store_obj else None,
                sender_name    = client_name,
                from_address   = client_address or "Adresse client",
                from_lat       = client_lat,
                from_lng       = client_lng,
                recipient_name = store_obj.name if store_obj else "Boutique",
                to_address     = store_address,
                to_lat         = store_lat,
                to_lng         = store_lng,
                fee            = 0.0,
                urgency        = "normal",
                notes          = f"RETOUR {return_code} — {item.product_title} ({request.reason})",
                product_info   = {"items": [{"name": item.product_title, "quantity": item.quantity}]},
                mission_type   = "return",
                initial_status = "waiting",
            )
            if return_mission:
                return_mission_id = return_mission["id"]
                steps.append({
                    "status":     "RETURN_MISSION_CREATED",
                    "label":      "Mission retour créée — en attente d'assignation livreur",
                    "mission_id": return_mission_id,
                    "timestamp":  utc_now().isoformat(),
                })
        except Exception as e_ret:
            logger.warning(f"Mission retour non créée (non-bloquant): {e_ret}")

    item.delivery_tracking_steps = steps
    flag_modified(item, "delivery_tracking_steps")
    session.add(item)
    await session.commit()
    await session.refresh(item)

    return {
        "return_code":        item.return_code,
        "status":             item.return_status,
        "message":            "Demande de retour initiée. Notez ce code.",
        "return_initiated_at": item.return_initiated_at,
        "return_mission_id":  return_mission_id,
    }


@router.get("/store/{store_id}")
async def get_store_returns(
    store_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Liste tous les retours d'une boutique (vue vendeur)."""
    store = (await session.exec(select(Store).where(Store.id == store_id))).first()
    if not store or store.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Non autorisé.")

    items = (await session.exec(
        select(OrderItem)
        .where(OrderItem.store_id == store_id, OrderItem.return_code != None)
        .order_by(OrderItem.return_initiated_at.desc())
    )).all()

    order_ids  = list({i.order_id for i in items})
    orders_map = {}
    if order_ids:
        for o in (await session.exec(select(Order).where(col(Order.id).in_(order_ids)))).all():
            orders_map[o.id] = o.order_number

    return [
        {
            "id":                   item.id,
            "order_id":             item.order_id,
            "order_number":         orders_map.get(item.order_id, "N/A"),
            "product_title":        item.product_title,
            "product_image":        item.product_image,
            "quantity":             item.quantity,
            "unit_price":           item.unit_price,
            "return_code":          item.return_code,
            "return_status":        item.return_status,
            "return_initiated_at":  item.return_initiated_at,
            # Raison extraite des tracking steps
            "return_reason": next(
                (s.get("label", "").replace("Retour demandé : ", "")
                 for s in (item.delivery_tracking_steps or [])
                 if s.get("status") == "RETURN_INITIATED"),
                "—"
            ),
            # Mission retour TransporteurPro si créée
            "return_mission_id": next(
                (s.get("mission_id") for s in (item.delivery_tracking_steps or [])
                 if s.get("status") == "RETURN_MISSION_CREATED"),
                None,
            ),
            # Montant offre partielle si existante
            "partial_offer_amount": next(
                (s.get("amount") for s in (item.delivery_tracking_steps or [])
                 if s.get("status") == "PARTIAL_OFFER"),
                None,
            ),
        }
        for item in items
    ]


@router.post("/{return_code}/process")
async def process_return(
    return_code: str,
    request: ProcessReturnRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Vendeur traite un retour : ACCEPT | PARTIAL_REFUND | REJECT."""
    item  = (await session.exec(select(OrderItem).where(OrderItem.return_code == return_code))).first()
    if not item:
        raise HTTPException(status_code=404, detail="Retour introuvable.")

    store = (await session.exec(select(Store).where(Store.id == item.store_id))).first()
    if not store or store.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Non autorisé.")

    if item.return_status != "INITIATED":
        raise HTTPException(status_code=400, detail=f"Retour non traitable (statut : {item.return_status}).")

    order = await session.get(Order, item.order_id)
    steps = list(item.delivery_tracking_steps or [])

    if request.action == "ACCEPT":
        # ── Accepter intégralement → rembourser + COMPLETED ──────────────────
        refund = round(item.unit_price * item.quantity, 2)
        await _refund_client_wallet(
            session, order, refund,
            note=f"Remboursement retour #{return_code} — {item.product_title}"
        )
        await _debit_seller_for_return(session, order, item, refund)
        item.return_status    = "COMPLETED"
        item.delivery_status  = DeliveryStatus.REFUNDED
        steps.append({
            "status":    "RETURN_ACCEPTED",
            "label":     f"Retour accepté — {refund:.2f} HTG remboursés",
            "timestamp": utc_now().isoformat(),
        })

    elif request.action == "PARTIAL_REFUND":
        # ── Offre partielle → le client doit répondre ────────────────────────
        amount = request.refund_amount or 0
        if amount <= 0 or amount > item.unit_price * item.quantity:
            raise HTTPException(status_code=400, detail="Montant invalide.")
        item.return_status = "PARTIAL_OFFER"
        steps.append({
            "status":    "PARTIAL_OFFER",
            "label":     f"Offre partielle du vendeur : {amount:.2f} HTG",
            "amount":    amount,
            "timestamp": utc_now().isoformat(),
        })

    elif request.action == "REJECT":
        # ── Refuser → ouvrir un litige ────────────────────────────────────────
        if not request.reason:
            raise HTTPException(status_code=400, detail="Un motif est obligatoire.")
        item.return_status = "DISPUTED"
        steps.append({
            "status":    "RETURN_REJECTED",
            "label":     f"Retour refusé : {request.reason}",
            "timestamp": utc_now().isoformat(),
        })

        # Deadline vendeur : 3 jours pour répondre au litige
        from datetime import timedelta
        seller_deadline = utc_now() + timedelta(days=3)

        dispute = Dispute(
            order_id=item.order_id,
            user_id=current_user.id,
            store_id=item.store_id,
            reason="Retour refusé par le vendeur",
            description=request.reason,
            item_id=item.id,
            status="OPEN",
            seller_deadline=seller_deadline,
        )
        session.add(dispute)

        # Annuler la mission retour dans Sure More si elle a été créée
        return_mission_id = next(
            (s.get("mission_id") for s in steps
             if s.get("status") == "RETURN_MISSION_CREATED"),
            None,
        )
        if return_mission_id:
            try:
                from services.transporteur_service import cancel_mission
                await cancel_mission(return_mission_id)
                steps.append({
                    "status":    "RETURN_MISSION_CANCELLED",
                    "label":     "Mission retour annulée (retour refusé)",
                    "timestamp": utc_now().isoformat(),
                })
                logger.info(f"Mission retour {return_mission_id} annulée suite au refus")
            except Exception as e_cancel:
                logger.warning(f"Annulation mission retour non-bloquante: {e_cancel}")
    else:
        raise HTTPException(status_code=400, detail="Action invalide. Utilisez ACCEPT, PARTIAL_REFUND ou REJECT.")

    item.delivery_tracking_steps = steps
    flag_modified(item, "delivery_tracking_steps")
    session.add(item)
    await session.commit()

    return {"message": "Retour traité.", "new_status": item.return_status}


@router.post("/{return_code}/respond")
async def client_respond_partial(
    return_code: str,
    request: RespondPartialRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Client répond à une offre de remboursement partiel du vendeur.
    accept=True  → remboursement partiel crédité, retour COMPLETED
    accept=False → refus, retour passe en DISPUTED (litige ouvert)
    """
    item  = (await session.exec(select(OrderItem).where(OrderItem.return_code == return_code))).first()
    if not item:
        raise HTTPException(status_code=404, detail="Retour introuvable.")

    order = await session.get(Order, item.order_id)
    if not order or order.customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Non autorisé.")

    if item.return_status != "PARTIAL_OFFER":
        raise HTTPException(status_code=400, detail="Aucune offre partielle en attente.")

    # Retrouver le montant proposé dans les tracking steps
    partial_amount = next(
        (s.get("amount") for s in (item.delivery_tracking_steps or [])
         if s.get("status") == "PARTIAL_OFFER"),
        None,
    )
    if partial_amount is None:
        raise HTTPException(status_code=400, detail="Montant de l'offre introuvable.")

    steps = list(item.delivery_tracking_steps or [])

    if request.accept:
        # Client accepte → créditer le montant partiel
        amount_f = float(partial_amount)
        await _refund_client_wallet(
            session, order, amount_f,
            note=f"Remboursement partiel retour #{return_code} — {item.product_title}"
        )
        await _debit_seller_for_return(session, order, item, amount_f)
        item.return_status   = "COMPLETED"
        item.delivery_status = DeliveryStatus.REFUNDED
        steps.append({
            "status":    "PARTIAL_ACCEPTED",
            "label":     f"Offre partielle acceptée — {partial_amount:.2f} HTG remboursés",
            "timestamp": utc_now().isoformat(),
        })
    else:
        # Client refuse → escalader en litige
        item.return_status = "DISPUTED"
        steps.append({
            "status":    "PARTIAL_REJECTED",
            "label":     "Offre partielle refusée par le client — litige ouvert",
            "timestamp": utc_now().isoformat(),
        })
        dispute = Dispute(
            order_id=item.order_id,
            user_id=current_user.id,
            store_id=item.store_id,
            reason="Offre de remboursement partiel refusée",
            description=f"Le client a refusé l'offre de {partial_amount} HTG.",
            item_id=item.id,
            status="OPEN",
        )
        session.add(dispute)

    item.delivery_tracking_steps = steps
    flag_modified(item, "delivery_tracking_steps")
    session.add(item)
    await session.commit()

    return {
        "message":    "Réponse enregistrée.",
        "new_status": item.return_status,
        "refunded":   float(partial_amount) if request.accept else 0,
    }
