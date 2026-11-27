"""
Router: Revente sans achat préalable (Flux C)
Fournisseur active allow_resale sur ses produits.
Vendeur Revendeur crée un ResaleListing à un prix ≥ wholesale_price / 0.95.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from auth import get_current_user_id
from database import get_session
from models import Product, ResaleListing, Store, utc_now

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/resale", tags=["resale"])

COMMISSION_RATE = 0.05  # 5 % — diviseur de prix plancher = 1 - 0.05 = 0.95


def _price_floor(wholesale_price: float) -> float:
    """Prix minimum de revente : wholesale_price / 0.95."""
    return round(wholesale_price / (1 - COMMISSION_RATE), 2)


# ── Fournisseur ───────────────────────────────────────────────────────────────

class ToggleResaleRequest(BaseModel):
    allow_resale: bool


@router.patch("/products/{product_id}/allow-resale")
async def toggle_allow_resale(
    product_id: str,
    data: ToggleResaleRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Active ou désactive la revente sur un produit (Fournisseur uniquement)."""
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Produit introuvable")

    store = await db.get(Store, product.store_id)
    if not store or store.owner_id != user_id:
        raise HTTPException(status_code=403, detail="Accès refusé")

    if data.allow_resale and not product.wholesale_price:
        raise HTTPException(
            status_code=400,
            detail="Définissez un prix de gros (wholesale_price) avant d'activer la revente.",
        )

    product.allow_resale = data.allow_resale
    product.updated_at = utc_now()
    await db.commit()

    return {
        "product_id": product_id,
        "allow_resale": product.allow_resale,
        "price_floor": _price_floor(product.wholesale_price) if product.wholesale_price else None,
    }


# ── Catalogue revendeur ───────────────────────────────────────────────────────

@router.get("/catalog")
async def get_resale_catalog(
    search: str = Query(None),
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Liste les produits disponibles à la revente (allow_resale = true, wholesale_price défini)."""
    query = (
        select(Product)
        .where(Product.allow_resale == True)
        .where(Product.wholesale_price.isnot(None))
        .offset(offset)
        .limit(limit)
    )
    if search:
        query = query.where(Product.title.ilike(f"%{search}%"))

    result = await db.exec(query)
    products = result.all()

    return [
        {
            "id": p.id,
            "title": p.title,
            "wholesale_price": p.wholesale_price,
            "price_floor": _price_floor(p.wholesale_price),
            "store_id": p.store_id,
            "images": p.images,
            "stock_quantity": p.stock_quantity,
        }
        for p in products
    ]


# ── Revendeur : créer un listing ──────────────────────────────────────────────

class CreateResaleListingRequest(BaseModel):
    supplier_product_id: str
    reseller_shop_id: str
    resale_price: float


@router.post("/listings")
async def create_resale_listing(
    data: CreateResaleListingRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """
    Crée un ResaleListing.
    Contrôle obligatoire : resale_price ≥ wholesale_price / 0.95.
    """
    # Vérifier que la boutique appartient au revendeur
    store = await db.get(Store, data.reseller_shop_id)
    if not store or store.owner_id != user_id:
        raise HTTPException(status_code=403, detail="Boutique introuvable ou accès refusé")

    # Vérifier le produit source
    product = await db.get(Product, data.supplier_product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Produit fournisseur introuvable")
    if not product.allow_resale:
        raise HTTPException(status_code=400, detail="Ce produit n'autorise pas la revente.")
    if not product.wholesale_price:
        raise HTTPException(status_code=400, detail="Prix de gros non défini par le fournisseur.")

    # Prix plancher
    floor = _price_floor(product.wholesale_price)
    if data.resale_price < floor:
        raise HTTPException(
            status_code=400,
            detail=f"Prix de revente trop bas. Minimum : {floor:.2f} HTG (= prix gros / 0.95).",
        )

    # Empêcher un double listing pour le même produit par la même boutique
    existing = await db.exec(
        select(ResaleListing)
        .where(ResaleListing.reseller_shop_id == data.reseller_shop_id)
        .where(ResaleListing.supplier_product_id == data.supplier_product_id)
        .where(ResaleListing.status == "active")
    )
    if existing.first():
        raise HTTPException(status_code=400, detail="Vous revendez déjà ce produit.")

    listing = ResaleListing(
        reseller_shop_id=data.reseller_shop_id,
        supplier_product_id=data.supplier_product_id,
        resale_price=data.resale_price,
    )
    db.add(listing)
    await db.commit()
    await db.refresh(listing)

    logger.info(f"[Resale] Listing créé: store={data.reseller_shop_id} product={data.supplier_product_id} price={data.resale_price}")
    return {
        "listing_id": listing.id,
        "resale_price": listing.resale_price,
        "price_floor": floor,
        "status": listing.status,
    }


@router.get("/my-listings")
async def get_my_resale_listings(
    shop_id: str = Query(...),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Liste les ResaleListing de la boutique du revendeur."""
    store = await db.get(Store, shop_id)
    if not store or store.owner_id != user_id:
        raise HTTPException(status_code=403, detail="Accès refusé")

    result = await db.exec(
        select(ResaleListing).where(ResaleListing.reseller_shop_id == shop_id)
    )
    listings = result.all()

    # Enrichir avec les infos produit
    enriched = []
    for l in listings:
        product = await db.get(Product, l.supplier_product_id)
        enriched.append({
            "listing_id": l.id,
            "supplier_product_id": l.supplier_product_id,
            "product_title": product.title if product else None,
            "wholesale_price": product.wholesale_price if product else None,
            "price_floor": _price_floor(product.wholesale_price) if product and product.wholesale_price else None,
            "resale_price": l.resale_price,
            "status": l.status,
            "created_at": l.created_at,
        })

    return enriched
