"""
wallet_service.py
-----------------
Centralized service for all wallet operations:
- Release sale funds to seller (buyer clicks "Satisfied" or tacit auto-release)
- Release shipping fee to seller (on SHIPPED)
- Refund to client wallet (return accepted)
- Hold/unblock funds (dispute management)
"""

from datetime import datetime, timezone
from typing import Optional
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select

from models import (
    User, Order, OrderItem, Store, WalletTransaction,
    WalletTransactionType, WalletTransactionReason
)


def utc_now():
    return datetime.now(timezone.utc)


async def _record_wallet_tx(
    session: AsyncSession,
    user_id: str,
    amount: float,
    tx_type: WalletTransactionType,
    reason: WalletTransactionReason,
    order_id: Optional[str] = None,
    order_item_id: Optional[str] = None,
    store_id: Optional[str] = None,
    note: Optional[str] = None,
    created_by: Optional[str] = None,
) -> WalletTransaction:
    """Record a wallet movement and update the user's balance."""
    user = await session.get(User, user_id)
    if not user:
        raise ValueError(f"User {user_id} not found")

    balance_before = user.wallet_balance
    if tx_type == WalletTransactionType.CREDIT:
        user.wallet_balance += amount
    else:
        user.wallet_balance = max(0.0, user.wallet_balance - amount)

    balance_after = user.wallet_balance
    user.updated_at = utc_now()
    session.add(user)

    tx = WalletTransaction(
        user_id=user_id,
        order_id=order_id,
        order_item_id=order_item_id,
        store_id=store_id,
        transaction_type=tx_type,
        reason=reason,
        amount=round(amount, 2),
        balance_before=round(balance_before, 2),
        balance_after=round(balance_after, 2),
        note=note,
        created_by=created_by,
    )
    session.add(tx)
    await session.flush()
    return tx


async def release_sale_funds_to_seller(
    session: AsyncSession,
    order: Order,
    released_by: Optional[str] = None,
) -> dict:
    """
    Release the sale amount (product total) from escrow to the seller's wallet,
    AND créditer les frais de livraison :
      - Si livraison boutique (STORE_DELIVERY/EXPRESS) → wallet vendeur
      - Si livraison Sure More (TRANSPORT) → DeliveryPayable (facture tiers)
    Called when: buyer confirms OR tacit_validation_at is reached.
    """
    if order.funds_released:
        return {"status": "already_released"}

    COMMISSION_RATE = 0.05
    commission_total = 0.0
    items = order.items

    # ── Montants produits : utiliser payment_splits si disponible ─────────────
    # payment_splits est calculé correctement à la création même pour le dropshipping
    # (supplier reçoit cost_price, revendeur reçoit la marge)
    payment_splits = order.payment_splits or {}
    transfers      = payment_splits.get("transfers", [])

    if transfers:
        # Utiliser payment_splits comme source de vérité (gère dropshipping correctement)
        for t in transfers:
            uid          = t.get("user_id")
            amount       = float(t.get("amount", 0) or 0)        # montant produits
            delivery_fee = float(t.get("delivery_fee", 0) or 0)  # frais livraison boutique (sans commission)
            sid          = t.get("store_id")
            if not uid or (amount <= 0 and delivery_fee <= 0):
                continue

            # ── Montant produits : commission 5% prélevée à la libération ──
            if amount > 0:
                commission = round(amount * COMMISSION_RATE, 2)
                net_amount = round(amount - commission, 2)
                commission_total += commission

                label_type = "Vente" if not t.get("is_supplier") else "Vente fournisseur (dropshipping)"
                await _record_wallet_tx(
                    session=session, user_id=uid, amount=net_amount,
                    tx_type=WalletTransactionType.CREDIT,
                    reason=WalletTransactionReason.SALE_RELEASE,
                    order_id=order.id, store_id=sid,
                    note=f"{label_type} #{order.order_number} (−5%) → {net_amount:.2f} HTG",
                    created_by=released_by,
                )
                await _record_wallet_tx(
                    session=session, user_id=uid, amount=commission,
                    tx_type=WalletTransactionType.DEBIT,
                    reason=WalletTransactionReason.COMMISSION,
                    order_id=order.id, store_id=sid,
                    note=f"Commission 5% commande #{order.order_number}",
                    created_by="SYSTEM",
                )

            # ── Frais livraison boutique : 0% commission (Option A) ──
            if delivery_fee > 0:
                await _record_wallet_tx(
                    session=session, user_id=uid, amount=delivery_fee,
                    tx_type=WalletTransactionType.CREDIT,
                    reason=WalletTransactionReason.DELIVERY_FEE,
                    order_id=order.id, store_id=sid,
                    note=f"Frais livraison #{order.order_number} → {delivery_fee:.2f} HTG (sans commission)",
                    created_by=released_by,
                )
    else:
        # Fallback : calcul depuis les items (sans dropshipping)
        store_totals: dict[str, float] = {}
        for item in items:
            status_val = item.delivery_status.value if hasattr(item.delivery_status, 'value') else str(item.delivery_status)
            if status_val in ("DELIVERED", "DELIVERY_CONFIRMED") and not getattr(item, 'cancelled_at', None):
                sid = item.store_id
                store_totals[sid] = store_totals.get(sid, 0.0) + (item.unit_price * item.quantity)

        for store_id, gross_amount in store_totals.items():
            store = await session.get(Store, store_id)
            if not store:
                continue
            commission = round(gross_amount * COMMISSION_RATE, 2)
            net_amount = round(gross_amount - commission, 2)
            commission_total += commission
            await _record_wallet_tx(
                session=session, user_id=store.owner_id, amount=net_amount,
                tx_type=WalletTransactionType.CREDIT,
                reason=WalletTransactionReason.SALE_RELEASE,
                order_id=order.id, store_id=store_id,
                note=f"Vente #{order.order_number} (−5%) → {net_amount:.2f} HTG",
                created_by=released_by,
            )
            await _record_wallet_tx(
                session=session, user_id=store.owner_id, amount=commission,
                tx_type=WalletTransactionType.DEBIT,
                reason=WalletTransactionReason.COMMISSION,
                order_id=order.id, store_id=store_id,
                note=f"Commission 5% commande #{order.order_number}",
                created_by="SYSTEM",
            )

    # ── Frais de livraison (travel_fee) par boutique ─────────────────────────
    # Répartir le travel_fee selon le mode de livraison
    shipping_info = order.shipping_info or {}
    delivery_payables_created = []

    # Construire un index store_id → items pour détecter le dropshipping
    _items_by_store: dict[str, list] = {}
    for item in items:
        _items_by_store.setdefault(item.store_id, []).append(item)

    for store_id, si in shipping_info.items():
        if not isinstance(si, dict):
            continue

        # Prix client (peut être 0 si "transporteur offert")
        client_price = float(si.get("price", 0) or 0)
        # Tarif réel Sure More (peut être > 0 même si client paie 0)
        carrier_fee  = float(si.get("carrier_fee", 0) or si.get("transporteur_fee", 0) or 0)
        # Contribution boutique (part payée par la boutique)
        store_contribution = float(si.get("store_contribution", 0) or 0)

        # Montant total dû à Sure More = ce que Sure More facture réellement
        sure_more_total = carrier_fee if carrier_fee > 0 else client_price
        if sure_more_total <= 0:
            continue

        via_transporteur = bool(si.get("transporteur_mission_id"))
        # Utiliser sure_more_total comme delivery_fee pour la suite
        delivery_fee = sure_more_total

        if via_transporteur:
            # ── Frais dus à Sure More → créer le payable dans TransporteurPro ──
            import httpx as _httpx, os as _os
            _tp_url   = _os.getenv("TRANSPORTEUR_API_URL", "http://localhost:8004")
            _tp_key   = _os.getenv("TRANSPORTEUR_ADMIN_KEY", "")
            try:
                import asyncio as _aio
                async def _create():
                    async with _httpx.AsyncClient(timeout=5.0) as c:
                        r = await c.post(
                            f"{_tp_url}/api/billing/internal/create",
                            headers={"X-Admin-Key": _tp_key},
                            json={
                                "order_id":      order.id,
                                "order_number":  order.order_number,
                                "store_id":      store_id,
                                "mission_id":    si.get("transporteur_mission_id"),
                                "delivery_type": "sure_more",
                                "amount":        delivery_fee,
                                "currency":      "HTG",
                            },
                        )
                        r.raise_for_status()
                        return r.json()
                result = await _create()
                delivery_payables_created.append({"store_id": store_id, "amount": delivery_fee, "payable_id": result.get("id")})

                # ── Si le client n'a pas payé tout le tarif (transporteur offert),
                # débiter la contribution boutique de son wallet ────────────────
                if store_contribution > 0:
                    store_obj = await session.get(Store, store_id)
                    if store_obj:
                        await _record_wallet_tx(
                            session    = session,
                            user_id    = store_obj.owner_id,
                            amount     = store_contribution,
                            tx_type    = WalletTransactionType.DEBIT,
                            reason     = WalletTransactionReason.DELIVERY_FEE,
                            order_id   = order.id,
                            store_id   = store_id,
                            note       = (f"Contribution livraison Sure More #{order.order_number}"
                                         f" — boutique couvre {store_contribution:.2f} HTG"),
                            created_by = "SYSTEM",
                        )
            except Exception as e_pay:
                import logging as _log
                _log.getLogger(__name__).warning(f"[wallet] Payable Sure More non créé (non-bloquant): {e_pay}")
                delivery_payables_created.append({"store_id": store_id, "amount": delivery_fee, "error": str(e_pay)})
        # Frais livraison boutique (non-Sure More) : déjà crédités via payment_splits.delivery_fee
        # lors de la libération des fonds ci-dessus. Pas de double crédit ici.

    order.funds_released = True
    order.updated_at = utc_now()
    session.add(order)
    await session.flush()
    return {
        "status":            "released",
        "commission_total":  round(commission_total, 2),
        "delivery_payables": delivery_payables_created,
    }


async def release_shipping_fee_for_item(
    session: AsyncSession,
    order_item: OrderItem,
    shipping_fee: float,
    released_by: Optional[str] = None,
) -> Optional[WalletTransaction]:
    """
    Release the shipping fee to the seller once the item is marked SHIPPED.
    Called from the order status update handler.
    """
    if order_item.shipping_fee_released or shipping_fee <= 0:
        return None

    # Get the store owner
    stmt = select(Store).where(Store.id == order_item.store_id)
    result = await session.exec(stmt)
    store = result.first()
    if not store:
        return None

    tx = await _record_wallet_tx(
        session=session,
        user_id=store.owner_id,
        amount=shipping_fee,
        tx_type=WalletTransactionType.CREDIT,
        reason=WalletTransactionReason.DELIVERY_FEE,
        order_id=order_item.order_id,
        order_item_id=order_item.id,
        store_id=order_item.store_id,
        note=f"Frais de livraison article #{order_item.id[:8]}",
        created_by=released_by,
    )

    order_item.shipping_fee_released = True
    session.add(order_item)
    await session.flush()
    return tx


async def refund_to_client(
    session: AsyncSession,
    order: Order,
    amount: float,
    reason: WalletTransactionReason = WalletTransactionReason.REFUND_CLIENT,
    note: Optional[str] = None,
    released_by: Optional[str] = None,
) -> WalletTransaction:
    """Refund an amount to the client's wallet (return accepted or partial cancel)."""
    return await _record_wallet_tx(
        session=session,
        user_id=order.customer_id,
        amount=amount,
        tx_type=WalletTransactionType.CREDIT,
        reason=reason,
        order_id=order.id,
        note=note or f"Remboursement commande #{order.order_number}",
        created_by=released_by,
    )


async def release_disputed_funds(
    session: AsyncSession,
    order: Order,
    verdict: str,  # "REFUND_CLIENT" | "RELEASE_SELLER" | "PARTIAL"
    store_id: str,
    amount: float,
    admin_id: str,
    partial_amount_buyer: Optional[float] = None,
    partial_amount_seller: Optional[float] = None,
    note: Optional[str] = None,
) -> dict:
    """
    Admin resolves a dispute.
    - REFUND_CLIENT  → full amount refunded to buyer
    - RELEASE_SELLER → full amount released to seller
    - PARTIAL        → split: partial_amount_buyer to buyer + partial_amount_seller to seller
    """
    resolution_note = note or "Résolution litige par administrateur"

    if verdict == "REFUND_CLIENT":
        await refund_to_client(
            session, order, amount,
            reason=WalletTransactionReason.DISPUTE_RESOLVED,
            note=f"{resolution_note} — remboursement intégral client",
            released_by=admin_id,
        )
        return {"status": "resolved", "verdict": verdict, "amount_buyer": amount, "amount_seller": 0}

    elif verdict == "RELEASE_SELLER":
        store = await session.get(Store, store_id)
        if not store:
            raise ValueError(f"Store {store_id} not found")
        await _record_wallet_tx(
            session=session,
            user_id=store.owner_id,
            amount=amount,
            tx_type=WalletTransactionType.CREDIT,
            reason=WalletTransactionReason.DISPUTE_RESOLVED,
            order_id=order.id,
            store_id=store_id,
            note=f"{resolution_note} — libération intégrale vendeur",
            created_by=admin_id,
        )
        return {"status": "resolved", "verdict": verdict, "amount_buyer": 0, "amount_seller": amount}

    elif verdict == "PARTIAL":
        buyer_amount = partial_amount_buyer or 0.0
        seller_amount = partial_amount_seller or 0.0
        results = {}

        if buyer_amount > 0:
            await refund_to_client(
                session, order, buyer_amount,
                reason=WalletTransactionReason.DISPUTE_RESOLVED,
                note=f"{resolution_note} — remboursement partiel client ({buyer_amount:.2f} HTG)",
                released_by=admin_id,
            )
            results["amount_buyer"] = buyer_amount

        if seller_amount > 0:
            store = await session.get(Store, store_id)
            if store:
                await _record_wallet_tx(
                    session=session,
                    user_id=store.owner_id,
                    amount=seller_amount,
                    tx_type=WalletTransactionType.CREDIT,
                    reason=WalletTransactionReason.DISPUTE_RESOLVED,
                    order_id=order.id,
                    store_id=store_id,
                    note=f"{resolution_note} — libération partielle vendeur ({seller_amount:.2f} HTG)",
                    created_by=admin_id,
                )
                results["amount_seller"] = seller_amount

        return {"status": "resolved", "verdict": "PARTIAL", **results}

    else:
        raise ValueError(f"Verdict invalide: {verdict}")

