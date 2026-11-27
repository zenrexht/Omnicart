"""
Router: Shipping Label
Génère des étiquettes d'expédition PDF (format A6) avec QR Code dynamique.
Le QR Code pointe vers la page de tracking OmniCart.
"""

import io
import qrcode
from fpdf import FPDF
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from sqlalchemy.orm import selectinload

from database import get_session
from auth import get_current_user_id
from models import Order, OrderItem, Store, User

router = APIRouter(prefix="/shipping", tags=["shipping-labels"])


def _generate_qr_bytes(data: str) -> bytes:
    """Génère un QR code en mémoire et retourne les bytes PNG."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=6,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.read()


def _build_label_pdf(
    order_number: str,
    item_title: str,
    item_qty: int,
    tracking_number: str | None,
    store_name: str,
    store_address: str,
    recipient_name: str,
    recipient_address: str,
    tracking_url: str,
) -> bytes:
    """
    Construit un PDF A6 (105 x 148 mm) contenant :
    - Infos expéditeur (boutique)
    - Infos destinataire (client)
    - Contenu de la commande
    - QR Code de tracking
    - Numéro de commande + numéro de suivi
    """
    pdf = FPDF(orientation="P", unit="mm", format="A6")
    pdf.set_auto_page_break(auto=False)
    pdf.add_page()

    # ── Bandeau d'en-tête ──────────────────────────────────────────
    pdf.set_fill_color(30, 30, 60)           # Bleu nuit OmniCart
    pdf.rect(0, 0, 105, 14, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_xy(3, 3)
    pdf.cell(60, 7, "OmniCart", ln=0)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_xy(65, 5)
    pdf.cell(37, 5, "BORDEREAU D'EXPEDITION", ln=0, align="R")

    # ── Numéro de commande ─────────────────────────────────────────
    pdf.set_text_color(30, 30, 60)
    pdf.set_fill_color(235, 235, 245)
    pdf.rect(0, 14, 105, 8, "F")
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_xy(3, 16)
    pdf.cell(50, 4, f"Commande: #{order_number}", ln=0)
    if tracking_number:
        pdf.set_font("Helvetica", "", 7)
        pdf.set_xy(55, 16)
        pdf.cell(47, 4, f"Suivi: {tracking_number}", ln=0, align="R")

    # ── Zone expéditeur ────────────────────────────────────────────
    y_start = 24
    pdf.set_font("Helvetica", "B", 7)
    pdf.set_text_color(100, 100, 100)
    pdf.set_xy(3, y_start)
    pdf.cell(49, 4, "EXPEDITEUR", ln=1)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(30, 30, 60)
    pdf.set_xy(3, y_start + 4)
    pdf.multi_cell(49, 4, store_name[:40], ln=1)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(60, 60, 60)
    pdf.set_xy(3, y_start + 9)
    pdf.multi_cell(49, 3.5, store_address[:80], ln=1)

    # ── Séparateur vertical ────────────────────────────────────────
    pdf.set_draw_color(200, 200, 210)
    pdf.line(55, 24, 55, 75)

    # ── Zone destinataire ──────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 7)
    pdf.set_text_color(100, 100, 100)
    pdf.set_xy(57, y_start)
    pdf.cell(45, 4, "DESTINATAIRE", ln=1)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(30, 30, 60)
    pdf.set_xy(57, y_start + 4)
    pdf.multi_cell(45, 4, recipient_name[:40], ln=1)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(60, 60, 60)
    pdf.set_xy(57, y_start + 9)
    pdf.multi_cell(45, 3.5, recipient_address[:100], ln=1)

    # ── Ligne de séparation horizontale ───────────────────────────
    pdf.set_draw_color(200, 200, 210)
    pdf.line(3, 75, 102, 75)

    # ── Contenu de la commande ─────────────────────────────────────
    pdf.set_font("Helvetica", "B", 7)
    pdf.set_text_color(100, 100, 100)
    pdf.set_xy(3, 77)
    pdf.cell(60, 4, "CONTENU", ln=0)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(30, 30, 60)
    pdf.set_xy(3, 82)
    pdf.multi_cell(55, 4, f"{item_qty}x  {item_title[:50]}", ln=1)

    # ── QR Code ────────────────────────────────────────────────────
    qr_bytes = _generate_qr_bytes(tracking_url)
    qr_tmp = io.BytesIO(qr_bytes)

    # fpdf2 accepte un objet BytesIO directement pour les images
    pdf.image(qr_tmp, x=70, y=77, w=30, h=30, type="PNG")

    # Légende sous le QR Code
    pdf.set_font("Helvetica", "", 5.5)
    pdf.set_text_color(120, 120, 120)
    pdf.set_xy(63, 108)
    pdf.cell(38, 3, "Scanner pour suivre", align="C")

    # ── Pied de page ───────────────────────────────────────────────
    pdf.set_fill_color(240, 240, 250)
    pdf.rect(0, 112, 105, 10, "F")
    pdf.set_font("Helvetica", "I", 6)
    pdf.set_text_color(130, 130, 150)
    pdf.set_xy(3, 115)
    pdf.cell(100, 4, "www.omnicart.ht — Plateforme de commerce en Haiti", align="C")

    return bytes(pdf.output())


@router.get("/label/{order_id}")
async def generate_shipping_label(
    order_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """
    Génère et retourne un PDF A6 d'étiquette d'expédition pour une commande.
    Accessible par le vendeur concerné ou par un admin.
    """
    # 1. Charger la commande avec ses items et relations
    stmt = (
        select(Order)
        .options(
            selectinload(Order.items),
            selectinload(Order.customer),
        )
        .where(Order.id == order_id)
    )
    result = await db.exec(stmt)
    order = result.first()

    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    # 2. Identifier la boutique de l'item principal
    if not order.items:
        raise HTTPException(status_code=400, detail="Commande sans articles")

    primary_item: OrderItem = order.items[0]
    store = await db.get(Store, primary_item.store_id)

    if not store:
        raise HTTPException(status_code=404, detail="Boutique introuvable")

    # 3. Vérifier que l'utilisateur a le droit (propriétaire boutique ou admin)
    if store.owner_id != user_id:
        # Vérifier si admin
        caller = await db.get(User, user_id)
        is_admin = caller and any(
            r.get("type") == "ADMIN" for r in (caller.roles or [])
        )
        if not is_admin:
            raise HTTPException(status_code=403, detail="Non autorisé")

    # 4. Construire les données de l'étiquette
    customer = order.customer
    recipient_name = f"{customer.first_name} {customer.last_name}" if customer else "Client"

    shipping_addr = order.shipping_address or {}
    addr_parts = [
        shipping_addr.get("street", ""),
        shipping_addr.get("city", ""),
        shipping_addr.get("region", ""),
        shipping_addr.get("country", "Haiti"),
    ]
    recipient_address = ", ".join(p for p in addr_parts if p) or "Adresse non renseignée"

    store_address_parts = [
        store.address or "",
        store.city or "",
        store.region or "",
        store.country_code or "Haiti",
    ]
    store_full_address = ", ".join(p for p in store_address_parts if p) or "Adresse boutique"

    tracking_number = primary_item.tracking_number or None

    # URL QR = page tracking simplifiée OmniCart
    tracking_url = f"https://omnicart.ht/track/{order.order_number}"

    # Résumé du contenu (tous les items de la boutique)
    store_items = [i for i in order.items if i.store_id == store.id]
    if len(store_items) == 1:
        item_title = store_items[0].product_title
        item_qty = store_items[0].quantity
    else:
        item_title = f"{len(store_items)} articles"
        item_qty = sum(i.quantity for i in store_items)

    # 5. Générer le PDF
    pdf_bytes = _build_label_pdf(
        order_number=order.order_number,
        item_title=item_title,
        item_qty=item_qty,
        tracking_number=tracking_number,
        store_name=store.name,
        store_address=store_full_address,
        recipient_name=recipient_name,
        recipient_address=recipient_address,
        tracking_url=tracking_url,
    )

    filename = f"etiquette_{order.order_number}.pdf"
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@router.get("/label/{order_id}/item/{item_id}")
async def generate_item_shipping_label(
    order_id: str,
    item_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """
    Génère une étiquette PDF A6 pour un article spécifique d'une commande.
    Utile quand une commande contient plusieurs articles de boutiques différentes.
    """
    stmt = (
        select(Order)
        .options(
            selectinload(Order.items),
            selectinload(Order.customer),
        )
        .where(Order.id == order_id)
    )
    result = await db.exec(stmt)
    order = result.first()

    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    # Trouver l'item spécifique
    target_item = next((i for i in order.items if i.id == item_id), None)
    if not target_item:
        raise HTTPException(status_code=404, detail="Article introuvable dans cette commande")

    store = await db.get(Store, target_item.store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Boutique introuvable")

    # Vérifier accès
    if store.owner_id != user_id:
        caller = await db.get(User, user_id)
        is_admin = caller and any(
            r.get("type") == "ADMIN" for r in (caller.roles or [])
        )
        if not is_admin:
            raise HTTPException(status_code=403, detail="Non autorisé")

    customer = order.customer
    recipient_name = f"{customer.first_name} {customer.last_name}" if customer else "Client"

    shipping_addr = order.shipping_address or {}
    addr_parts = [
        shipping_addr.get("street", ""),
        shipping_addr.get("city", ""),
        shipping_addr.get("region", ""),
        shipping_addr.get("country", "Haiti"),
    ]
    recipient_address = ", ".join(p for p in addr_parts if p) or "Adresse non renseignée"

    store_address_parts = [
        store.address or "",
        store.city or "",
        store.region or "",
        store.country_code or "Haiti",
    ]
    store_full_address = ", ".join(p for p in store_address_parts if p) or "Adresse boutique"

    tracking_url = f"https://omnicart.ht/track/{order.order_number}"

    pdf_bytes = _build_label_pdf(
        order_number=order.order_number,
        item_title=target_item.product_title,
        item_qty=target_item.quantity,
        tracking_number=target_item.tracking_number,
        store_name=store.name,
        store_address=store_full_address,
        recipient_name=recipient_name,
        recipient_address=recipient_address,
        tracking_url=tracking_url,
    )

    filename = f"etiquette_{order.order_number}_{item_id[:8]}.pdf"
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )
