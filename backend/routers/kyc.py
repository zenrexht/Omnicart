"""
Router: KYC (Know Your Customer)
Gestion des soumissions d'identité pour l'ouverture de boutique OmniCart.
Vérification manuelle par les modérateurs — aucun prestataire tiers automatisé.
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from auth import get_current_user_id
from database import get_session
from models import KycSubmission, Store, StoreStatus, User, utc_now

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/kyc", tags=["kyc"])

REJECTION_REASONS = {
    "illegible_document": "Photo de la pièce d'identité illisible ou floue",
    "expired_document": "Pièce d'identité expirée",
    "selfie_mismatch": "Le selfie ne correspond pas visiblement à la pièce d'identité",
    "invalid_document_type": "Type de document non accepté ou non reconnu",
    "illegible_address_proof": "Justificatif d'adresse illisible ou non conforme",
    "inconsistent_information": "Informations incohérentes entre les documents fournis",
    "other": "Autre motif",
}


class KycSubmitRequest(BaseModel):
    id_document_url: str
    selfie_url: str
    proof_of_address_url: str


class KycReviewRequest(BaseModel):
    action: str          # "verify" | "reject"
    rejection_reason: Optional[str] = None
    rejection_note: Optional[str] = None


# ── Endpoints Vendeur ─────────────────────────────────────────────────────────

@router.post("/submit")
async def submit_kyc(
    data: KycSubmitRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Soumet ou re-soumet les documents KYC d'un utilisateur."""
    # Vérifier s'il existe déjà une soumission pending
    result = await db.exec(
        select(KycSubmission)
        .where(KycSubmission.user_id == user_id)
        .where(KycSubmission.status == "pending")
    )
    existing = result.first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Une soumission KYC est déjà en attente de vérification.",
        )

    submission = KycSubmission(
        user_id=user_id,
        id_document_url=data.id_document_url,
        selfie_url=data.selfie_url,
        proof_of_address_url=data.proof_of_address_url,
        status="pending",
        submitted_at=utc_now(),
    )
    db.add(submission)

    # Mettre la boutique en PENDING_KYC si elle existe et est en DRAFT
    result_store = await db.exec(
        select(Store)
        .where(Store.owner_id == user_id)
        .where(Store.status.in_([StoreStatus.DRAFT, StoreStatus.REJECTED_KYC]))
    )
    store = result_store.first()
    if store:
        store.status = StoreStatus.PENDING_KYC

    await db.commit()
    await db.refresh(submission)
    return {"status": "submitted", "kyc_id": submission.id}


@router.get("/status")
async def get_kyc_status(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Retourne le statut KYC de l'utilisateur connecté."""
    result = await db.exec(
        select(KycSubmission)
        .where(KycSubmission.user_id == user_id)
        .order_by(KycSubmission.submitted_at.desc())
    )
    submission = result.first()
    if not submission:
        return {"status": "not_submitted"}

    response = {
        "status": submission.status,
        "submitted_at": submission.submitted_at,
        "reviewed_at": submission.reviewed_at,
    }
    if submission.status == "rejected":
        response["rejection_reason"] = submission.rejection_reason
        response["rejection_reason_label"] = REJECTION_REASONS.get(
            submission.rejection_reason or "", ""
        )
        if submission.rejection_note:
            response["rejection_note"] = submission.rejection_note
    return response


# ── Endpoints Modérateur ──────────────────────────────────────────────────────

async def _require_moderator(user_id: str, db: AsyncSession) -> User:
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
    is_mod = any(
        r.get("role_type") in ("ADMIN",) for r in (user.roles or [])
    )
    if not is_mod:
        raise HTTPException(status_code=403, detail="Accès modérateur requis")
    return user


@router.get("/admin/pending")
async def list_pending_kyc(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Liste toutes les soumissions KYC en attente (modérateurs uniquement)."""
    await _require_moderator(user_id, db)
    result = await db.exec(
        select(KycSubmission)
        .where(KycSubmission.status == "pending")
        .order_by(KycSubmission.submitted_at.asc())
    )
    submissions = result.all()
    return [
        {
            "id": s.id,
            "user_id": s.user_id,
            "id_document_url": s.id_document_url,
            "selfie_url": s.selfie_url,
            "proof_of_address_url": s.proof_of_address_url,
            "submitted_at": s.submitted_at,
        }
        for s in submissions
    ]


@router.post("/admin/{submission_id}/review")
async def review_kyc(
    submission_id: str,
    data: KycReviewRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Valide ou rejette une soumission KYC (modérateurs uniquement)."""
    mod = await _require_moderator(user_id, db)

    submission = await db.get(KycSubmission, submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Soumission KYC introuvable")
    if submission.status != "pending":
        raise HTTPException(status_code=400, detail="Cette soumission n'est plus en attente")

    if data.action == "verify":
        submission.status = "verified"
        # Activer la boutique du vendeur
        result_store = await db.exec(
            select(Store)
            .where(Store.owner_id == submission.user_id)
            .where(Store.status == StoreStatus.PENDING_KYC)
        )
        store = result_store.first()
        if store:
            store.status = StoreStatus.ACTIVE

    elif data.action == "reject":
        if not data.rejection_reason or data.rejection_reason not in REJECTION_REASONS:
            raise HTTPException(
                status_code=400,
                detail=f"rejection_reason doit être l'un de : {', '.join(REJECTION_REASONS)}",
            )
        if data.rejection_reason == "other" and not data.rejection_note:
            raise HTTPException(
                status_code=400,
                detail="rejection_note est requis quand rejection_reason = 'other'",
            )
        submission.status = "rejected"
        submission.rejection_reason = data.rejection_reason
        submission.rejection_note = data.rejection_note

        # Repasser la boutique en REJECTED_KYC
        result_store = await db.exec(
            select(Store)
            .where(Store.owner_id == submission.user_id)
            .where(Store.status == StoreStatus.PENDING_KYC)
        )
        store = result_store.first()
        if store:
            store.status = StoreStatus.REJECTED_KYC
    else:
        raise HTTPException(status_code=400, detail="action doit être 'verify' ou 'reject'")

    submission.reviewed_by = user_id
    submission.reviewed_at = utc_now()
    await db.commit()

    return {
        "status": submission.status,
        "kyc_id": submission.id,
        "user_id": submission.user_id,
    }
