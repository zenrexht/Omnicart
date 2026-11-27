"""
Router: Contrat Vendeur/Artisan
Signature numérique du Contrat OmniCart via saisie du nom complet.
Obligatoire avant la création effective de la boutique (étape 3 du wizard).
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from auth import get_current_user_id
from database import get_session
from models import VendorContractSignature, utc_now

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/contract", tags=["contract"])

# Versions en vigueur (synchronisées avec les documents légaux dans /Legal)
CURRENT_CONTRACT_VERSION = "1.0"
CURRENT_COMMISSION_ANNEX_VERSION = "1.0"
CURRENT_FEE_ANNEX_VERSION = "1.0"

# Taux et montants en vigueur (lus depuis les annexes)
COMMISSION_RATE = 0.05          # 5 %
SUBSCRIPTION_FEE_HTG = 5000     # montant annuel en HTG (Annexe Frais Boutique)
SUBSCRIPTION_FREE_PRODUCTS = 1  # palier gratuit : 1 produit


class ContractSignRequest(BaseModel):
    full_name_signature: str     # nom complet saisi par le vendeur


@router.get("/terms")
async def get_contract_terms(
    user_id: str = Depends(get_current_user_id),
):
    """
    Retourne les versions et taux en vigueur à afficher sur l'écran de signature.
    Le frontend doit afficher ces valeurs explicitement (pas seulement les lier).
    """
    return {
        "contract_version": CURRENT_CONTRACT_VERSION,
        "commission_annex_version": CURRENT_COMMISSION_ANNEX_VERSION,
        "fee_annex_version": CURRENT_FEE_ANNEX_VERSION,
        "commission_rate_percent": int(COMMISSION_RATE * 100),
        "subscription_fee_htg": SUBSCRIPTION_FEE_HTG,
        "subscription_free_products": SUBSCRIPTION_FREE_PRODUCTS,
    }


@router.post("/sign")
async def sign_contract(
    request: Request,
    data: ContractSignRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """
    Enregistre la signature du Contrat Vendeur/Artisan.
    Un utilisateur ne peut signer qu'une seule fois par version de contrat.
    """
    if not data.full_name_signature or len(data.full_name_signature.strip()) < 2:
        raise HTTPException(
            status_code=400,
            detail="Le nom complet doit contenir au moins 2 caractères.",
        )

    # Vérifier signature déjà existante pour cette version
    result = await db.exec(
        select(VendorContractSignature)
        .where(VendorContractSignature.user_id == user_id)
        .where(VendorContractSignature.contract_version == CURRENT_CONTRACT_VERSION)
    )
    if result.first():
        raise HTTPException(
            status_code=400,
            detail="Vous avez déjà signé le Contrat Vendeur en vigueur.",
        )

    # Capturer l'IP de la requête
    client_ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    if not client_ip:
        client_ip = request.client.host if request.client else None

    signature = VendorContractSignature(
        user_id=user_id,
        contract_version=CURRENT_CONTRACT_VERSION,
        commission_annex_version=CURRENT_COMMISSION_ANNEX_VERSION,
        fee_annex_version=CURRENT_FEE_ANNEX_VERSION,
        full_name_signature=data.full_name_signature.strip(),
        ip_address=client_ip,
        signed_at=utc_now(),
    )
    db.add(signature)
    await db.commit()
    await db.refresh(signature)

    logger.info(
        f"[Contract] Signature enregistrée — user={user_id} "
        f"version={CURRENT_CONTRACT_VERSION} ip={client_ip}"
    )
    return {
        "signed": True,
        "signature_id": signature.id,
        "signed_at": signature.signed_at,
        "contract_version": signature.contract_version,
    }


@router.get("/status")
async def get_contract_status(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Vérifie si l'utilisateur a déjà signé le contrat en vigueur."""
    result = await db.exec(
        select(VendorContractSignature)
        .where(VendorContractSignature.user_id == user_id)
        .where(VendorContractSignature.contract_version == CURRENT_CONTRACT_VERSION)
    )
    signature = result.first()
    if not signature:
        return {"signed": False, "contract_version": CURRENT_CONTRACT_VERSION}
    return {
        "signed": True,
        "signature_id": signature.id,
        "signed_at": signature.signed_at,
        "contract_version": signature.contract_version,
    }
