import os
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, func
from typing import List, Optional

from database import get_session
from models import Order, OrderItem, User, Store, Withdrawal, WalletTransaction, WalletTransactionType, WalletTransactionReason
from auth import get_current_user_id
from services.wallet_service import _record_wallet_tx

# ── Frais de retrait ──────────────────────────────────────────────────────────
# Exprimés en USD, convertis en HTG via la variable d'environnement USD_TO_HTG_RATE
_USD_RATE = float(os.getenv("USD_TO_HTG_RATE", "130"))

WITHDRAWAL_FEES: dict[str, dict] = {
    "moncash":    {"usd": 0,   "htg": 0,                           "label": "Gratuit"},
    "natcash":    {"usd": 0,   "htg": 0,                           "label": "Gratuit"},
    "bank_local": {"usd": 5,   "htg": round(5   * _USD_RATE, 2),  "label": f"5 USD (≈ {round(5*_USD_RATE)} HTG)"},
    "bank_intl":  {"usd": 50,  "htg": round(50  * _USD_RATE, 2),  "label": f"50 USD (≈ {round(50*_USD_RATE)} HTG)"},
}


class WithdrawalRequest(BaseModel):
    amount: float
    method: str   # moncash | natcash | bank_local | bank_intl
    details: dict = {}

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
wallet_router = APIRouter(prefix="/wallet", tags=["wallet"])

@router.get("/stats")
async def get_dashboard_stats(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    # ... existing code ...
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
    
    # ... existing logic ...
    orders_stmt = select(Order).where(Order.customer_id == user_id)
    res = await db.exec(orders_stmt)
    my_orders = res.all()
    
    # Revenue logic ...
    stores_stmt = select(Store).where(Store.owner_id == user_id)
    res = await db.exec(stores_stmt)
    my_stores = res.all()
    store_ids = [s.id for s in my_stores]
    
    total_rev = 0.0
    if store_ids:
        stmt = select(OrderItem).join(Order).where(OrderItem.store_id.in_(store_ids)).where(Order.payment_status == "paid")
        res = await db.exec(stmt)
        for item in res.all():
            total_rev += (item.unit_price * item.quantity)

    return {
        "total_orders": len(my_orders),
        "total_spent": sum(o.total_amount for o in my_orders if o.payment_status == "paid"),
        "total_revenue": total_rev,
        "total_commissions": 0.0,
        "wallet_balance": user.wallet_balance
    }

@router.get("/wallet/history")
async def get_wallet_history(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Retourne l'historique des transactions du portefeuille avec contexte enrichi."""
    from models import WalletTransaction

    REASON_LABELS = {
        "SALE_RELEASE":       "Vente libérée",
        "DELIVERY_FEE":       "Frais de livraison",
        "REFUND_CLIENT":      "Remboursement client",
        "REFUND_SELLER":      "Remboursement vendeur",
        "ESCROW_HOLD":        "Fonds en attente",
        "COMMISSION":         "Commission parrainage",
        "PLATFORM_FEE":       "Commission plateforme",
        "WITHDRAWAL":         "Retrait de fonds",
        "WITHDRAWAL_REVERSAL":"Annulation retrait",
        "MANUAL_CREDIT":      "Crédit manuel",
        "MANUAL_DEBIT":       "Débit manuel",
        "RETURN_REFUND":      "Remboursement retour",
    }

    stmt = (
        select(WalletTransaction)
        .where(WalletTransaction.user_id == user_id)
        .order_by(WalletTransaction.created_at.desc())
        .limit(100)
    )
    result = await db.exec(stmt)
    txs = result.all()

    # Collect order IDs to enrich with order numbers
    order_ids = list({tx.order_id for tx in txs if tx.order_id})
    order_map = {}
    if order_ids:
        orders_stmt = select(Order).where(Order.id.in_(order_ids))
        orders_res = await db.exec(orders_stmt)
        for o in orders_res.all():
            order_map[o.id] = o.order_number

    def get_label(reason_val):
        if not reason_val:
            return "Transaction"
        key = str(reason_val).split(".")[-1]  # Handle enum "WalletTransactionReason.SALE_RELEASE"
        return REASON_LABELS.get(key, key.replace("_", " ").title())

    return [
        {
            "id": tx.id,
            "transaction_type": str(tx.transaction_type).split(".")[-1],
            "amount": tx.amount,
            "balance_before": tx.balance_before,
            "balance_after": tx.balance_after,
            "reason": str(tx.reason).split(".")[-1] if tx.reason else None,
            "reason_label": get_label(tx.reason),
            "note": tx.note,
            "order_id": tx.order_id,
            "order_number": order_map.get(tx.order_id) if tx.order_id else None,
            "store_id": tx.store_id,
            "created_at": tx.created_at.isoformat() if tx.created_at else None,
        }
        for tx in txs
    ]


# ── Retrait de fonds ──────────────────────────────────────────────────────────

@router.get("/wallet/withdrawal-fees")
@wallet_router.get("/withdrawal-fees")
async def get_withdrawal_fees():
    """Retourne les frais de retrait par méthode."""
    return {
        method: {"label": info["label"], "fee_htg": info["htg"], "fee_usd": info["usd"]}
        for method, info in WITHDRAWAL_FEES.items()
    }


@wallet_router.post("/withdraw")
async def request_withdrawal(
    data: WithdrawalRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """
    Demande de retrait de fonds.
    - Vérifie le solde disponible (montant + frais)
    - Débite le wallet immédiatement
    - Crée un Withdrawal en statut PENDING pour validation admin
    """
    if data.amount <= 0:
        raise HTTPException(status_code=400, detail="Montant invalide")

    method = data.method.lower()
    fee_info = WITHDRAWAL_FEES.get(method)
    if not fee_info:
        methods = ", ".join(WITHDRAWAL_FEES.keys())
        raise HTTPException(status_code=400, detail=f"Méthode non supportée. Choisir : {methods}")

    fee_htg    = fee_info["htg"]
    total_debit = round(data.amount + fee_htg, 2)

    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")

    if user.wallet_balance < total_debit:
        raise HTTPException(
            status_code=400,
            detail=f"Solde insuffisant. Requis : {total_debit:.2f} HTG (retrait {data.amount:.2f} + frais {fee_htg:.2f})"
        )

    # Débiter le wallet (montant + frais)
    await _record_wallet_tx(
        session=db, user_id=user_id, amount=total_debit,
        tx_type=WalletTransactionType.DEBIT,
        reason=WalletTransactionReason.WITHDRAWAL,
        note=(
            f"Retrait {data.amount:.2f} HTG via {method.upper()}"
            + (f" (frais {fee_htg:.2f} HTG)" if fee_htg > 0 else "")
        ),
        created_by=user_id,
    )

    # Enregistrer la demande de retrait
    withdrawal = Withdrawal(
        user_id=user_id,
        amount=data.amount,
        method=method,
        details={
            **data.details,
            "fee_htg":   fee_htg,
            "fee_label": fee_info["label"],
            "total_debit": total_debit,
        },
        status="PENDING",
    )
    db.add(withdrawal)
    await db.commit()

    return {
        "status":      "PENDING",
        "amount":      data.amount,
        "fee_htg":     fee_htg,
        "total_debit": total_debit,
        "method":      method,
        "message":     "Demande enregistrée. Traitement sous 24-48h.",
        "id":          withdrawal.id,
    }
