"""
Gestion des frais de livraison dus à Sure More (entité tiers).

Endpoints Sure More (X-Admin-Key Sure More) :
  GET  /payables/mine           → liste des montants dus par la plateforme
  POST /payables/{id}/request   → soumettre une demande de paiement (facture)

Endpoints Admin (OmniCart) :
  GET  /payables/admin          → toutes les dettes en attente
  POST /payables/admin/{id}/pay → approuver et marquer comme payé
"""
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Header, Query
from pydantic import BaseModel
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from database import get_session
from models import DeliveryPayable
from routers.auth import get_current_user
from models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/payables", tags=["payables"])

# ── Auth helpers ──────────────────────────────────────────────────────────────

import os
_ADMIN_KEY = os.getenv("TRANSPORTEUR_ADMIN_KEY", "")

def _check_sure_more_key(x_admin_key: Optional[str] = Header(default=None)):
    if not _ADMIN_KEY or x_admin_key != _ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Accès non autorisé")
    return True

def _check_platform_admin(current_user: User = Depends(get_current_user)):
    roles = current_user.roles if isinstance(current_user.roles, list) else []
    if "admin" not in roles:
        raise HTTPException(status_code=403, detail="Réservé aux administrateurs")
    return current_user


# ── Schémas ───────────────────────────────────────────────────────────────────

class InvoiceRequestBody(BaseModel):
    payable_ids: list[str]
    note:        Optional[str] = None


class PaymentApprovalBody(BaseModel):
    payment_reference: str          # N° transaction MonCash / virement
    note:              Optional[str] = None


# ── Endpoints Sure More ───────────────────────────────────────────────────────

@router.get("/mine")
async def sure_more_pending_payables(
    status: Optional[str] = Query(None, description="PENDING|INVOICE_REQUESTED|PAID"),
    db: AsyncSession = Depends(get_session),
    _: bool = Depends(_check_sure_more_key),
):
    """Sure More voit tous les montants que OmniCart lui doit."""
    q = select(DeliveryPayable).where(DeliveryPayable.delivery_type == "sure_more")
    if status:
        q = q.where(DeliveryPayable.status == status)
    q = q.order_by(DeliveryPayable.created_at.desc())
    items = (await db.exec(q)).all()

    total_pending    = sum(i.amount for i in items if i.status == "PENDING")
    total_requested  = sum(i.amount for i in items if i.status == "INVOICE_REQUESTED")
    total_paid       = sum(i.amount for i in items if i.status == "PAID")

    return {
        "summary": {
            "pending_amount":   round(total_pending, 2),
            "requested_amount": round(total_requested, 2),
            "paid_amount":      round(total_paid, 2),
            "currency":         "HTG",
        },
        "payables": [_payable_dict(p) for p in items],
    }


@router.post("/mine/request")
async def submit_invoice_request(
    body: InvoiceRequestBody,
    db: AsyncSession = Depends(get_session),
    _: bool = Depends(_check_sure_more_key),
):
    """
    Sure More soumet une demande de paiement pour une liste de payables.
    Statut : PENDING → INVOICE_REQUESTED (fonds "gelés" en attente de transfert).
    """
    if not body.payable_ids:
        raise HTTPException(status_code=400, detail="Aucun identifiant fourni")

    updated = []
    total   = 0.0
    now     = datetime.now(timezone.utc)

    for pid in body.payable_ids:
        p = await db.get(DeliveryPayable, pid)
        if not p or p.delivery_type != "sure_more":
            continue
        if p.status != "PENDING":
            continue  # déjà demandé ou payé

        p.status               = "INVOICE_REQUESTED"
        p.invoice_requested_at = now
        p.invoice_note         = body.note
        db.add(p)
        updated.append(pid)
        total += p.amount

    await db.commit()
    logger.info(f"[Payables] Sure More — facture soumise : {len(updated)} items, {total:.2f} HTG")
    return {
        "message":        f"Demande de paiement soumise pour {len(updated)} item(s).",
        "total_requested": round(total, 2),
        "currency":       "HTG",
        "items":          updated,
    }


# ── Endpoints Admin OmniCart ───────────────────────────────────────────────

@router.get("/admin")
async def admin_list_payables(
    status:        Optional[str] = Query(None),
    delivery_type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_session),
    _: User = Depends(_check_platform_admin),
):
    """Admin voit toutes les dettes de livraison (Sure More + vendeurs si applicable)."""
    q = select(DeliveryPayable)
    if status:
        q = q.where(DeliveryPayable.status == status)
    if delivery_type:
        q = q.where(DeliveryPayable.delivery_type == delivery_type)
    q = q.order_by(DeliveryPayable.created_at.desc())
    items = (await db.exec(q)).all()

    by_status = {}
    for p in items:
        by_status[p.status] = by_status.get(p.status, 0.0) + p.amount

    return {
        "summary": {k: round(v, 2) for k, v in by_status.items()},
        "payables": [_payable_dict(p) for p in items],
    }


@router.post("/admin/{payable_id}/pay")
async def admin_mark_paid(
    payable_id: str,
    body: PaymentApprovalBody,
    db: AsyncSession = Depends(get_session),
    admin: User = Depends(_check_platform_admin),
):
    """
    Admin confirme qu'un paiement a été effectué (virement MonCash/banque).
    Statut : INVOICE_REQUESTED → PAID.
    """
    p = await db.get(DeliveryPayable, payable_id)
    if not p:
        raise HTTPException(status_code=404, detail="Payable introuvable")
    if p.status not in ("INVOICE_REQUESTED", "PENDING"):
        raise HTTPException(status_code=400, detail=f"Statut actuel : {p.status} — non payable")

    p.status             = "PAID"
    p.paid_at            = datetime.now(timezone.utc)
    p.paid_by            = admin.id
    p.payment_reference  = body.payment_reference
    if body.note:
        p.invoice_note = (p.invoice_note or "") + f"\n[Admin] {body.note}"

    db.add(p)
    await db.commit()
    logger.info(f"[Payables] Admin — paiement confirmé {payable_id} : {body.payment_reference}")
    return {
        "message":   "Paiement confirmé.",
        "payable":   _payable_dict(p),
    }


class BatchPayBody(BaseModel):
    payable_ids:       list[str]
    payment_reference: str
    note:              Optional[str] = None


@router.post("/admin/batch-pay")
async def admin_batch_pay(
    body: BatchPayBody,
    db: AsyncSession = Depends(get_session),
    admin: User = Depends(_check_platform_admin),
):
    """Admin paie plusieurs payables en une seule opération."""
    now = datetime.now(timezone.utc)
    paid = []
    total = 0.0

    for pid in body.payable_ids:
        p = await db.get(DeliveryPayable, pid)
        if not p or p.status not in ("INVOICE_REQUESTED", "PENDING"):
            continue
        p.status            = "PAID"
        p.paid_at           = now
        p.paid_by           = admin.id
        p.payment_reference = body.payment_reference
        if body.note:
            p.invoice_note = (p.invoice_note or "") + f"\n[Admin] {body.note}"
        db.add(p)
        paid.append(pid)
        total += p.amount

    await db.commit()
    logger.info(f"[Payables] Admin — batch paiement : {len(paid)} items, {total:.2f} HTG")
    return {"message": f"{len(paid)} paiement(s) confirmé(s).", "total": round(total, 2), "paid_ids": paid}


# ── Helper ────────────────────────────────────────────────────────────────────

def _payable_dict(p: DeliveryPayable) -> dict:
    return {
        "id":                   p.id,
        "order_id":             p.order_id,
        "order_number":         p.order_number,
        "store_id":             p.store_id,
        "mission_id":           p.mission_id,
        "delivery_type":        p.delivery_type,
        "amount":               p.amount,
        "currency":             p.currency,
        "status":               p.status,
        "invoice_note":         p.invoice_note,
        "invoice_requested_at": p.invoice_requested_at.isoformat() if p.invoice_requested_at else None,
        "paid_at":              p.paid_at.isoformat() if p.paid_at else None,
        "paid_by":              p.paid_by,
        "payment_reference":    p.payment_reference,
        "created_at":           p.created_at.isoformat(),
    }
