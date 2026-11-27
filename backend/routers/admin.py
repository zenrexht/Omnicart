from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, func, desc
from typing import List, Optional
from datetime import datetime, timezone
from pydantic import BaseModel
import logging

from database import get_session
from models import (
    User, Store, Order, StoreStatus, Notification, StoreType, Product,
    OrderItem, Dispute, StoreAlert, WalletTransaction, Withdrawal,
    WalletTransactionType, WalletTransactionReason, OrderStatus,
    ProductReport, ShopSubscription, ProductStatus,
)
from services.wallet_service import release_disputed_funds, _record_wallet_tx

from auth import get_current_user_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])

async def verify_admin(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    logger.info(f"[ADMIN AUTH] Checking admin access for user_id: {user_id}")
    
    user = await db.get(User, user_id)
    if not user:
        logger.warning(f"[ADMIN AUTH] User not found in database: {user_id}")
        raise HTTPException(status_code=401, detail="Non authentifié")
    
    logger.info(f"[ADMIN AUTH] User found: {user.email}, roles: {user.roles}")
    
    # JSON Role Check (case-insensitive: "admin" ou "ADMIN")
    is_admin = False
    if user.roles:
        for r in user.roles:
            if r.get("role_type", "").lower() == "admin":
                is_admin = True
                logger.info(f"[ADMIN AUTH] Admin role found for {user.email}")
                break
                
    if not is_admin:
        logger.warning(f"[ADMIN AUTH] Access denied for {user.email} - not an admin")
        raise HTTPException(status_code=403, detail="Accès réservé aux administrateurs")
    
    logger.info(f"[ADMIN AUTH] Admin access granted to {user.email}")
    return user

# --- STATS ---
@router.get("/stats")
async def get_admin_stats(db: AsyncSession = Depends(get_session), admin=Depends(verify_admin)):
    # SQLModel Count queries
    total_users = (await db.exec(select(func.count(User.id)))).one()
    total_stores = (await db.exec(select(func.count(Store.id)))).one()
    pending_stores = (await db.exec(select(func.count(Store.id)).where(Store.status == StoreStatus.PENDING_APPROVAL))).one()
    total_orders = (await db.exec(select(func.count(Order.id)))).one()
    
    # Total Revenue
    revenue_query = select(func.sum(Order.total_amount))
    total_volume = (await db.exec(revenue_query)).one() or 0.0
    
    return {
        "total_users": total_users,
        "total_stores": total_stores,
        "pending_stores": pending_stores,
        "total_orders": total_orders,
        "total_volume": total_volume,
        "pending_withdrawals": 0 # Placeholder until model exists
    }

# --- STORE MANAGEMENT ---
@router.get("/stores")
async def get_admin_stores(db: AsyncSession = Depends(get_session), admin=Depends(verify_admin)):
    statement = select(Store).order_by(desc(Store.created_at))
    results = await db.exec(statement)
    return results.all()

@router.post("/stores/{store_id}/approve")
async def approve_store(store_id: str, db: AsyncSession = Depends(get_session), admin=Depends(verify_admin)):
    store = await db.get(Store, store_id)
    if not store:
        raise HTTPException(404, "Boutique introuvable")
        
    store.status = StoreStatus.ACTIVE
    store.is_verified = True
    store.rejection_reason = None
    db.add(store)
    
    # Notify
    notification = Notification(
        user_id=store.owner_id,
        notification_type="store_approved",
        title="Boutique Approuvée !",
        message=f"Votre boutique {store.name} est maintenant active."
    )
    db.add(notification)
    
    await db.commit()
    return {"message": "Store approved"}

@router.post("/stores/{store_id}/reject")
async def reject_store(store_id: str, reason: str = Query(...), db: AsyncSession = Depends(get_session), admin=Depends(verify_admin)):
    store = await db.get(Store, store_id)
    if not store:
        raise HTTPException(404, "Boutique introuvable")
        
    # Cast to StoreStatus enum if possible, or just string if mixed
    # StoreStatus is Enum, so we should assign Enum member or string matching it.
    # Assuming StoreStatus.REJECTED exists?
    # In models.py: DRAFT, PENDING_APPROVAL, ACTIVE, SUSPENDED, CLOSED.
    # NO "REJECTED" in Enum! 
    # I will set to SUSPENDED for now or just match the string if SQLModel allows.
    # Or maybe Add REJECTED to Enum? Ideally yes, but changing models requires migration.
    # For now, I'll use "closed" or "suspended". Or just update the string manually if validation allows.
    # Actually, in admin_routes.py it used "rejected". This implies Enum might be out of sync with code logic.
    # I'll try to set it, if it fails validation, I'll need to update Enum.
    # Let's check models.py again. StoreStatus has: DRAFT, PENDING_APPROVAL, ACTIVE, SUSPENDED, CLOSED.
    # "rejected" is NOT valid.
    # I will likely need to update models.py to add REJECTED, but that's a schema change.
    # I will use SUSPENDED as closest proxy for now to avoid crashes.
    store.status = StoreStatus.REJECTED
    store.rejection_reason = reason
    
    # Refund if store was paid
    if store.is_paid:
        # Fetch user
        user = await db.get(User, store.owner_id)
        if user:
            refund_amount = 2500.0 # Standard fee, or fetch from config/transaction history
            user.wallet_balance += refund_amount
            db.add(user)
            
            # Create Refund Transaction (if Transaction model exists)
            # transaction = Transaction(
            #     user_id=user.id,
            #     amount=refund_amount,
            #     currency="HTG",
            #     payment_method=PaymentMethodType.WALLET, # Refund to wallet
            #     status=TransactionStatus.COMPLETED,
            #     description=f"Refund for rejected store: {store.name}",
            #     meta_data={"store_id": store.id, "reason": reason}
            # )
            # db.add(transaction)
            
            store.is_paid = False # Reset paid status since refunded
            logger.info(f"Refunded {refund_amount} HTG to user {user.id} for rejected store {store.id}")
            
    db.add(store)
    await db.commit()
    return {"message": "Store rejected and refunded if applicable"}

# ── Badges boutique (13.x) ───────────────────────────────────────────────────

class StoreBadgeRequest(BaseModel):
    is_omnicart_visited: Optional[bool] = None
    has_legal_docs: Optional[bool] = None


@router.patch("/stores/{store_id}/badges")
async def set_store_badges(
    store_id: str,
    data: StoreBadgeRequest,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin),
):
    """Attribue ou retire les badges de confiance d'une boutique (modérateur uniquement)."""
    store = await db.get(Store, store_id)
    if not store:
        raise HTTPException(404, "Boutique introuvable")
    if data.is_omnicart_visited is not None:
        store.is_omnicart_visited = data.is_omnicart_visited
    if data.has_legal_docs is not None:
        store.has_legal_docs = data.has_legal_docs
    db.add(store)
    await db.commit()
    return {
        "store_id": store_id,
        "is_omnicart_visited": store.is_omnicart_visited,
        "has_legal_docs": store.has_legal_docs,
    }


# --- USER MANAGEMENT ---
@router.get("/users")
async def get_users(search: Optional[str] = None, db: AsyncSession = Depends(get_session), admin=Depends(verify_admin)):
    query = select(User).limit(50)
    if search:
        # Simple search - SQLModel/SQLAlchemy style
        # SQLite uses LIKE.
        query = query.where(
            (User.email.like(f"%{search}%")) | 
            (User.first_name.like(f"%{search}%")) |
            (User.last_name.like(f"%{search}%"))
        )
    
    results = await db.exec(query)
    return results.all()

@router.put("/users/{user_id}/status")
async def toggle_user_status(user_id: str, active: bool, db: AsyncSession = Depends(get_session), admin=Depends(verify_admin)):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(404, "User not found")
        
    user.is_active = active
    db.add(user)
    await db.commit()
    return {"message": "User status updated"}

# --- WITHDRAWALS ---

@router.get("/withdrawals")
async def get_withdrawals(
    status: Optional[str] = None,   # PENDING | COMPLETED | REJECTED
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin),
):
    """Liste toutes les demandes de retrait (admin uniquement)."""
    stmt = select(Withdrawal).order_by(desc(Withdrawal.created_at))
    if status:
        stmt = stmt.where(Withdrawal.status == status.upper())
    result = await db.exec(stmt)
    withdrawals = result.all()

    # Enrichir avec le nom de l'utilisateur
    user_ids = list({w.user_id for w in withdrawals})
    users_map: dict[str, User] = {}
    if user_ids:
        u_res = await db.exec(select(User).where(User.id.in_(user_ids)))
        for u in u_res.all():
            users_map[u.id] = u

    return [
        {
            "id":         w.id,
            "user_id":    w.user_id,
            "user_name":  f"{users_map[w.user_id].first_name} {users_map[w.user_id].last_name}" if w.user_id in users_map else "—",
            "user_email": users_map[w.user_id].email if w.user_id in users_map else "—",
            "amount":     w.amount,
            "method":     w.method,
            "details":    w.details,
            "status":     w.status,
            "created_at": w.created_at.isoformat() if w.created_at else None,
            "updated_at": w.updated_at.isoformat() if w.updated_at else None,
        }
        for w in withdrawals
    ]


class WithdrawalActionRequest(BaseModel):
    action: str          # "approve" | "reject"
    note: Optional[str] = None


@router.post("/withdrawals/{wid}/process")
async def process_withdrawal(
    wid: str,
    body: WithdrawalActionRequest,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin),
):
    """
    Valider ou rejeter une demande de retrait.
    - approve : passe le statut à COMPLETED (le wallet est déjà débité)
    - reject  : rembourse le montant + frais au wallet (statut REJECTED)
    """
    withdrawal = await db.get(Withdrawal, wid)
    if not withdrawal:
        raise HTTPException(status_code=404, detail="Demande de retrait introuvable")
    if withdrawal.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Demande déjà traitée ({withdrawal.status})")

    action = body.action.lower()
    if action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="Action invalide. Utiliser 'approve' ou 'reject'")

    from models import utc_now
    withdrawal.updated_at = utc_now()

    if action == "approve":
        withdrawal.status = "COMPLETED"
        if body.note:
            withdrawal.details = {**withdrawal.details, "admin_note": body.note}
        await db.commit()
        return {"status": "COMPLETED", "message": "Retrait validé"}

    # reject → rembourser montant + frais
    total_debit = float(withdrawal.details.get("total_debit", withdrawal.amount))
    withdrawal.status = "REJECTED"
    if body.note:
        withdrawal.details = {**withdrawal.details, "admin_note": body.note}
    db.add(withdrawal)

    # Rembourser le wallet
    await _record_wallet_tx(
        session=db,
        user_id=withdrawal.user_id,
        amount=total_debit,
        tx_type=WalletTransactionType.CREDIT,
        reason=WalletTransactionReason.WITHDRAWAL_REVERSAL,
        note=f"Retrait rejeté — remboursement {total_debit:.2f} HTG" + (f" : {body.note}" if body.note else ""),
        created_by="ADMIN",
    )
    await db.commit()
    return {"status": "REJECTED", "refunded_htg": total_debit, "message": "Retrait rejeté et remboursé"}


# --- SUPPLIER PRODUCT MOQ MANAGEMENT ---
@router.get("/supplier-products")
async def get_supplier_products(
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin)
):
    """List all products from Supplier stores with their MOQ info."""
    supplier_store_objects = (await db.exec(
        select(Store).where(Store.store_type == StoreType.SUPPLIER)
    )).all()
    supplier_store_ids = {s.id: s.name for s in supplier_store_objects}
    
    if not supplier_store_ids:
        return []
    
    all_products = (await db.exec(products_stmt)).all()
    
    result = []
    for p in all_products:
        result.append({
            "id": p.id,
            "title": p.title,
            "price": p.price,
            "stock_quantity": p.stock_quantity,
            "min_wholesale_quantity": p.min_wholesale_quantity,
            "status": p.status,
            "store_name": supplier_store_ids.get(p.store_id, "N/A"),
            "store_id": p.store_id,
            "images": p.images or [],
            "created_at": p.created_at,
        })
    return result


@router.put("/products/{product_id}/moq")
async def update_product_moq(
    product_id: str,
    moq: int = Query(..., description="New minimum wholesale quantity", ge=1),
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin)
):
    """Admin override: update the min_wholesale_quantity of a supplier product."""
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(404, "Produit introuvable")
    
    product.min_wholesale_quantity = moq
    db.add(product)
    await db.commit()
    await db.refresh(product)
    
    logger.info(f"[ADMIN] Updated MOQ for product {product_id} to {moq} by admin {admin.email}")
    return {"message": "MOQ mis à jour", "product_id": product_id, "new_moq": moq}


# =================== DELIVERY MONITORING ===================

@router.get("/alerts")
async def get_store_alerts(
    store_id: Optional[str] = None,
    is_resolved: Optional[bool] = False,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin)
):
    """List store SLA violation alerts for admin monitoring."""
    query = select(StoreAlert).order_by(desc(StoreAlert.triggered_at))
    if store_id:
        query = query.where(StoreAlert.store_id == store_id)
    if is_resolved is not None:
        query = query.where(StoreAlert.is_resolved == is_resolved)
    results = await db.exec(query)
    alerts = results.all()
    return [
        {
            "id": a.id,
            "store_id": a.store_id,
            "order_id": a.order_id,
            "alert_type": a.alert_type,
            "description": a.description,
            "severity": a.severity,
            "triggered_at": a.triggered_at,
            "is_resolved": a.is_resolved,
        }
        for a in alerts
    ]


@router.post("/alerts/{alert_id}/resolve")
async def resolve_alert(
    alert_id: str,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin)
):
    """Mark a store alert as resolved."""
    alert = await db.get(StoreAlert, alert_id)
    if not alert:
        raise HTTPException(404, "Alerte introuvable")
    alert.is_resolved = True
    alert.resolved_at = datetime.now(timezone.utc)
    alert.resolved_by = admin.id
    db.add(alert)
    await db.commit()
    return {"status": "resolved"}


# =================== DISPUTE / LITIGATION MANAGEMENT ===================

class DisputeVerdict(BaseModel):
    verdict: str  # "REFUND_CLIENT" | "RELEASE_SELLER" | "PARTIAL"
    amount: float          # Total amount in dispute
    note: Optional[str] = None
    partial_amount_buyer: Optional[float] = None   # Required if verdict == PARTIAL
    partial_amount_seller: Optional[float] = None  # Required if verdict == PARTIAL

@router.post("/disputes/{dispute_id}/resolve")
async def admin_resolve_dispute(
    dispute_id: str,
    body: DisputeVerdict,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin)
):
    """Admin arbitrates a dispute and releases funds to the appropriate party."""
    dispute = await db.get(Dispute, dispute_id)
    if not dispute:
        raise HTTPException(404, "Litige introuvable")

    if dispute.status == "RESOLVED":
        raise HTTPException(400, "Ce litige est déjà résolu")

    order = await db.get(Order, dispute.order_id)
    if not order:
        raise HTTPException(404, "Commande introuvable")

    # Validate PARTIAL amounts
    if body.verdict == "PARTIAL":
        if body.partial_amount_buyer is None and body.partial_amount_seller is None:
            raise HTTPException(400, "Pour un verdict PARTIAL, indiquez au moins un montant (acheteur ou vendeur)")

    result = await release_disputed_funds(
        session=db,
        order=order,
        verdict=body.verdict,
        store_id=dispute.store_id,
        amount=body.amount,
        admin_id=admin.id,
        partial_amount_buyer=body.partial_amount_buyer,
        partial_amount_seller=body.partial_amount_seller,
        note=body.note,
    )

    # Update dispute record
    dispute.status = "RESOLVED"
    dispute.admin_verdict = body.verdict
    dispute.resolved_at = datetime.now(timezone.utc)
    dispute.resolution_notes = body.note
    dispute.partial_amount_buyer = body.partial_amount_buyer
    dispute.partial_amount_seller = body.partial_amount_seller
    db.add(dispute)

    order.order_status = OrderStatus.DISPUTE_RESOLVED
    order.funds_released = True
    db.add(order)

    # Notify buyer
    try:
        verdict_labels = {
            "REFUND_CLIENT": "Remboursement intégral accordé ✅",
            "RELEASE_SELLER": "Décision en faveur du vendeur ❌",
            "PARTIAL": f"Remboursement partiel : {body.partial_amount_buyer or 0:.2f} HTG",
        }
        verdict_label = verdict_labels.get(body.verdict, body.verdict)
        buyer_notif = Notification(
            user_id=order.customer_id,
            notification_type="dispute_resolved",
            title=f"⚖️ Litige résolu — {verdict_label}",
            message=body.note or "Votre litige a été traité par un administrateur."
        )
        db.add(buyer_notif)

        # Notify seller
        store = await db.get(Store, dispute.store_id)
        if store:
            seller_notif = Notification(
                user_id=store.owner_id,
                notification_type="dispute_resolved",
                title=f"⚖️ Litige résolu — {verdict_label}",
                message=body.note or "Un litige concernant votre boutique a été résolu par un administrateur."
            )
            db.add(seller_notif)
    except Exception as ne:
        print(f"Notification error: {ne}")

    await db.commit()
    return {"status": "dispute_resolved", "detail": result}


@router.get("/disputes")
async def list_disputes(
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin)
):
    """List all disputes with enriched info for admin dashboard."""
    query = select(Dispute).order_by(desc(Dispute.created_at))
    if status:
        query = query.where(Dispute.status == status)
    results = await db.exec(query)
    disputes = results.all()

    output = []
    for d in disputes:
        order = await db.get(Order, d.order_id)
        buyer = await db.get(User, d.user_id)
        store = await db.get(Store, d.store_id)
        store_owner = await db.get(User, store.owner_id) if store else None
        output.append({
            "id": d.id,
            "order_id": d.order_id,
            "order_number": order.order_number if order else "N/A",
            "total_amount": order.total_amount if order else 0,
            "status": d.status,
            "reason": d.reason,
            "description": d.description,
            "evidence_images": d.evidence_images or [],
            "seller_response": d.seller_response,
            "seller_evidence_images": d.seller_evidence_images or [],
            "seller_responded_at": d.seller_responded_at.isoformat() if d.seller_responded_at else None,
            "admin_verdict": d.admin_verdict,
            "resolution_notes": d.resolution_notes,
            "partial_amount_buyer": d.partial_amount_buyer,
            "partial_amount_seller": d.partial_amount_seller,
            "created_at": d.created_at.isoformat(),
            "resolved_at": d.resolved_at.isoformat() if d.resolved_at else None,
            "buyer_name": f"{buyer.first_name} {buyer.last_name}" if buyer else "Client",
            "buyer_email": buyer.email if buyer else None,
            "store_name": store.name if store else "Boutique",
            "seller_name": f"{store_owner.first_name} {store_owner.last_name}" if store_owner else "Vendeur",
            "seller_email": store_owner.email if store_owner else None,
        })
    return output



# =================== ORDER MONITORING ===================

@router.get("/orders")
async def admin_list_orders(
    status: Optional[str] = None,
    store_id: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin)
):
    """Full order list with filters for admin dashboard."""
    query = select(Order).order_by(desc(Order.created_at)).limit(limit).offset(offset)
    if status:
        query = query.where(Order.order_status == status)
    results = await db.exec(query)
    orders = results.all()

    if store_id:
        # Filter to orders containing items from that store
        filtered = []
        for o in orders:
            item_stmt = select(OrderItem).where(
                OrderItem.order_id == o.id,
                OrderItem.store_id == store_id
            )
            res = await db.exec(item_stmt)
            if res.first():
                filtered.append(o)
        orders = filtered

    return [
        {
            "id": o.id,
            "order_number": o.order_number,
            "customer_id": o.customer_id,
            "status": o.order_status,
            "total_amount": o.total_amount,
            "funds_released": o.funds_released,
            "created_at": o.created_at,
        }
        for o in orders
    ]


# =================== WALLET MONITORING ===================

@router.get("/wallets")
async def admin_list_wallets(
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin)
):
    """Show all seller wallet balances and recent transactions."""
    query = select(User).where(User.wallet_balance > 0).order_by(desc(User.wallet_balance))
    results = await db.exec(query)
    sellers = results.all()
    return [
        {
            "user_id": u.id,
            "name": f"{u.first_name} {u.last_name}",
            "email": u.email,
            "wallet_balance": u.wallet_balance,
        }
        for u in sellers
    ]


# ── Signalements produits interdits (13.6) ────────────────────────────────────

@router.get("/product-reports")
async def list_product_reports(
    status: Optional[str] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin),
):
    """Liste les signalements produits (filtrés par statut si fourni)."""
    query = select(ProductReport).order_by(desc(ProductReport.created_at)).limit(limit)
    if status:
        query = query.where(ProductReport.status == status)
    result = await db.exec(query)
    reports = result.all()
    enriched = []
    for r in reports:
        product = await db.get(Product, r.product_id)
        enriched.append({
            "id": r.id,
            "product_id": r.product_id,
            "product_title": product.title if product else None,
            "store_id": product.store_id if product else None,
            "reporter_id": r.reporter_id,
            "reason": r.reason,
            "description": r.description,
            "status": r.status,
            "created_at": r.created_at,
        })
    return enriched


class ReviewProductReportRequest(BaseModel):
    action: str     # "remove_product" | "dismiss"


@router.post("/product-reports/{report_id}/review")
async def review_product_report(
    report_id: str,
    data: ReviewProductReportRequest,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin),
):
    """Traite un signalement : retire le produit ou le classe sans suite."""
    report = await db.get(ProductReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Signalement introuvable")
    if report.status != "pending":
        raise HTTPException(status_code=400, detail="Signalement déjà traité")

    if data.action == "remove_product":
        product = await db.get(Product, report.product_id)
        if product:
            product.status = ProductStatus.DRAFT
            db.add(product)
        report.status = "removed"
    elif data.action == "dismiss":
        report.status = "dismissed"
    else:
        raise HTTPException(status_code=400, detail="action doit être 'remove_product' ou 'dismiss'")

    report.reviewed_by = admin.id
    report.reviewed_at = datetime.now(timezone.utc)
    db.add(report)
    await db.commit()
    return {"report_id": report_id, "status": report.status}


# ── Suivi abonnements boutique (13.5) ─────────────────────────────────────────

@router.get("/subscriptions/monitoring")
async def subscription_monitoring(
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin),
):
    """Liste les boutiques en grace_period ou expired pour relance proactive."""
    query = select(ShopSubscription)
    if status:
        query = query.where(ShopSubscription.status == status)
    else:
        query = query.where(ShopSubscription.status.in_(["grace_period", "expired"]))
    result = await db.exec(query)
    subs = result.all()
    enriched = []
    for s in subs:
        store = await db.get(Store, s.shop_id)
        enriched.append({
            "shop_id": s.shop_id,
            "shop_name": store.name if store else None,
            "subscription_status": s.status,
            "renews_at": s.renews_at,
            "grace_period_ends_at": s.grace_period_ends_at,
        })
    return enriched


@router.get("/wallet-transactions")
async def admin_wallet_transactions(
    user_id: Optional[str] = None,
    order_id: Optional[str] = None,
    limit: int = 100,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin)
):
    """Audit log of all wallet movements."""
    query = select(WalletTransaction).order_by(desc(WalletTransaction.created_at)).limit(limit)
    if user_id:
        query = query.where(WalletTransaction.user_id == user_id)
    if order_id:
        query = query.where(WalletTransaction.order_id == order_id)
    results = await db.exec(query)
    return results.all()
