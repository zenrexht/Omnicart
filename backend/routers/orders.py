import logging
from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile, File
from pydantic import BaseModel
from sqlmodel.ext.asyncio.session import AsyncSession

logger = logging.getLogger(__name__)
from sqlmodel import select, col
from typing import List, Dict, Optional
from datetime import datetime, timezone, timedelta

from database import get_session
from models import (
    Order, OrderItem, Product, Store, User, Notification, Dispute,
    OrderStatus, DeliveryStatus, Transaction, TransactionStatus,
    PaymentMethodType, ProductType, WalletTransactionReason, WalletTransactionType,
    DELIVERY_TRANSITIONS, can_transition,
)
from schemas import OrderCreate, OrderResponse, OrderStatusUpdate, DisputeCreate, DisputeResponse
from auth import get_current_user_id, generate_order_number
from sqlalchemy.orm import selectinload
from geopy.distance import geodesic
from services.wallet_service import (
    release_sale_funds_to_seller, release_shipping_fee_for_item,
    refund_to_client, _record_wallet_tx,
)
from services.pdf_service import PDFService
try:
    from mailing.sender import send_email_background
    from mailing.templates import EmailTemplates
except ImportError:
    try:
        from backend.mailing.sender import send_email_background
        from backend.mailing.templates import EmailTemplates
    except ImportError:
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from mailing.sender import send_email_background
        from mailing.templates import EmailTemplates

router = APIRouter(prefix="/orders", tags=["orders"])
store_router = APIRouter(prefix="/store-orders", tags=["store-orders"])

# -----------------DEBUG ENDPOINT -----------------

@router.get("/debug/bookings")
async def debug_bookings(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Endpoint de debug pour vérifier les rendez-vous stockés"""
    # Récupérer toutes les OrderItems avec booking_date
    stmt = select(OrderItem).where(OrderItem.booking_date.isnot(None))
    result = await db.exec(stmt)
    items = result.all()
    
    return {
        "total_bookings": len(items),
        "bookings": [
            {
                "id": item.id,
                "order_id": item.order_id,
                "product_title": item.product_title,
                "booking_date": item.booking_date.isoformat() if item.booking_date else None,
                "booking_start": item.booking_start.isoformat() if item.booking_start else None,
                "booking_end": item.booking_end.isoformat() if item.booking_end else None,
                "service_location_address": item.service_location_address
            }
            for item in items
        ]
    }

# ----------------- CUSTOMER ENDPOINTS (router) -----------------

@router.get("", response_model=List[OrderResponse])
async def get_my_orders(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Retrieve all orders for the current user (as customer)"""
    
    def e(val, default="PENDING"):
        """Extract clean enum value: 'DeliveryStatus.PENDING' → 'PENDING'"""
        if val is None:
            return default
        if hasattr(val, 'value'):
            return val.value
        s = str(val)
        return s.split('.')[-1] if '.' in s else s
    
    try:
        # Step 1: Fetch orders (no selectinload - Python 3.14 + SQLModel 0.0.22 compat)
        orders_stmt = (
            select(Order)
            .where(Order.customer_id == user_id)
            .order_by(Order.created_at.desc())
        )
        orders_result = await db.exec(orders_stmt)
        orders = orders_result.all()
        
        if not orders:
            return []
        
        # Step 2: Fetch all order items in one query
        order_ids = [o.id for o in orders]
        items_stmt = select(OrderItem).where(OrderItem.order_id.in_(order_ids))
        items_result = await db.exec(items_stmt)
        all_items = items_result.all()
        
        # Step 3: Fetch store names for display
        store_ids_set = {item.store_id for item in all_items if item.store_id}
        store_name_map = {}
        if store_ids_set:
            stores_stmt = select(Store).where(Store.id.in_(store_ids_set))
            stores_res = await db.exec(stores_stmt)
            for s in stores_res.all():
                store_name_map[s.id] = s.name

        # Step 3b: Fetch product return policies
        product_ids_set = {item.product_id for item in all_items if item.product_id}
        product_returnable_map = {}
        if product_ids_set:
            from models import Product as ProductModel
            products_stmt = select(ProductModel).where(ProductModel.id.in_(product_ids_set))
            products_res = await db.exec(products_stmt)
            for p in products_res.all():
                # NULL en DB = non renseigné → True par défaut (modèle a default=True)
                v = p.is_returnable
                product_returnable_map[p.id] = v if v is not None else True

        # Group items by order_id
        items_by_order: Dict[str, list] = {}
        for item in all_items:
            oid = item.order_id
            if oid not in items_by_order:
                items_by_order[oid] = []
            items_by_order[oid].append({
                "id": item.id,
                "product_id": item.product_id,
                "store_id": item.store_id,
                "store_name": store_name_map.get(item.store_id, "Boutique"),
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "item_type": getattr(item, "item_type", None),
                "product_title": getattr(item, "product_title", None),
                "product_image": getattr(item, "product_image", None),
                "delivery_mode": e(getattr(item, "delivery_mode", None), None),
                "delivery_status": e(item.delivery_status),
                "tracking_number": getattr(item, "tracking_number", None),
                "booking_date": item.booking_date,
                "booking_start": item.booking_start,
                "booking_end": item.booking_end,
                "service_location_address": getattr(item, "service_location_address", None),
                # Return management fields (critical for UI state)
                "return_code": getattr(item, "return_code", None),
                "return_status": getattr(item, "return_status", None),
                "return_initiated_at": getattr(item, "return_initiated_at", None),
                "is_returnable": product_returnable_map.get(item.product_id, False),
                "product": None,
            })
        
        # Step 4: Build response
        result = []
        for order in orders:
            result.append(OrderResponse(
                id=order.id,
                order_number=order.order_number,
                customer_id=order.customer_id,
                order_status=e(order.order_status, "PENDING"),
                total_amount=order.total_amount,
                initial_total_amount=getattr(order, "initial_total_amount", None),
                travel_fee=getattr(order, "travel_fee", 0) or 0,
                payment_method=e(getattr(order, "payment_method", None), None),
                payment_status=e(getattr(order, "payment_status", None), None),
                created_at=order.created_at,
                updated_at=getattr(order, "updated_at", None),
                status_history=getattr(order, "status_history", []) or [],
                shipping_address=getattr(order, "shipping_address", None),
                shipping_info=getattr(order, "shipping_info", None),
                items=items_by_order.get(order.id, []),
            ))
        
        return result
        
    except Exception as e_err:
        logger.error(f"get_my_orders error: {e_err}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(e_err)}")



@router.get("/{order_id}", response_model=OrderResponse)
async def get_order_by_id(
    order_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Retrieve a specific order by ID"""
    stmt = (
        select(Order)
        .options(
            selectinload(Order.items)
            .selectinload(OrderItem.product)
            .selectinload(Product.store)
        )
        .where(Order.id == order_id)
    )
    result = await db.exec(stmt)
    order = result.first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")
    
    # Verify user has access (customer or store owner)
    is_customer = order.customer_id == user_id
    is_store_owner = False
    
    if not is_customer:
        store_ids = list(set(item.store_id for item in order.items))
        stores_stmt = select(Store).where(col(Store.id).in_(store_ids)).where(Store.owner_id == user_id)
        stores_result = await db.exec(stores_stmt)
        if stores_result.first():
            is_store_owner = True
            
    if not (is_customer or is_store_owner):
        raise HTTPException(status_code=403, detail="Non autorisé")
    
    return order

@router.post("", response_model=OrderResponse)
async def create_order(
    data: OrderCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    try:
        total_amount = 0.0
        total_taxes = 0.0
        shipping_cost = 0.0
        travel_fees = 0.0
        payouts = {}           # montants produits (commission 5% à la libération)
        delivery_payouts = {}  # frais livraison boutique (0% commission — Option A)
        order_items_objs = []
        
        # Map items by store for proportional shipping distribution
        store_items_map = {}
        
        # 1. Process Items
        for item_data in data.items:
            product = await db.get(Product, item_data.product_id)
            if not product:
                raise HTTPException(status_code=404, detail=f"Produit {item_data.product_id} non trouvé")
                
            store = await db.get(Store, product.store_id)
            if not store:
                 raise HTTPException(status_code=404, detail="Boutique introuvable")

            if product.store_id not in store_items_map:
                store_items_map[product.store_id] = []
            store_items_map[product.store_id].append({
                "data": item_data,
                "product": product,
            })
                 
            if store.service_config:
                 if store.service_config.get("vacation_mode"):
                      raise HTTPException(status_code=400, detail=f"La boutique {store.name} est actuellement en mode vacances.")
                 
                 # Blocked Dates Check
                 if item_data.booking_date:
                     booking_dt = item_data.booking_start or item_data.booking_date
                     # Ensure we have a datetime object
                     if isinstance(booking_dt, str):
                         booking_dt = datetime.fromisoformat(booking_dt.replace("Z", "+00:00"))
                         
                     date_str = booking_dt.strftime("%Y-%m-%d")
                     blocked_dates = store.service_config.get("blocked_dates", [])
                     
                     if date_str in blocked_dates:
                          raise HTTPException(status_code=400, detail=f"La date du {date_str} est indisponible (bloquée pat l'artisan).")

            # Wholesale Min Qty Check
            if product.product_type == ProductType.WHOLESALE and item_data.quantity < product.min_wholesale_quantity:
                 raise HTTPException(status_code=400, detail=f"Quantité minimum pour {product.title} : {product.min_wholesale_quantity}")

            booking_start = None
            booking_end = None

            # Service Booking Logic
            if item_data.booking_date:
                booking_start = item_data.booking_start or item_data.booking_date
                if product.is_hourly and item_data.booking_end:
                     booking_end = item_data.booking_end
                else:
                     duration = product.service_duration or 60
                     booking_end = booking_start + timedelta(minutes=duration)

                # Overlap check : un service = toujours 1 client par créneau
                # (item_data.quantity peut être > 1 pour des produits physiques,
                #  mais pour un service on teste toujours +1)
                overlap_stmt = (
                    select(OrderItem)
                    .join(Order)
                    .where(
                        OrderItem.product_id == item_data.product_id,
                        OrderItem.booking_start < booking_end,
                        OrderItem.booking_end   > booking_start,
                        Order.order_status != OrderStatus.CANCELLED,
                    )
                )
                existing_count = len((await db.exec(overlap_stmt)).all())
                capacity = product.parallel_slots or 1
                # Correction : on ajoute 1 (un client), pas item_data.quantity
                if existing_count + 1 > capacity:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Créneau non disponible pour {product.title} "
                               f"({existing_count}/{capacity} créneaux utilisés)."
                    )

            # Pricing & Payouts
            unit_price = product.discount_price if product.discount_price else product.price
            
            # Calculate individual tax
            tax_rate = getattr(product, 'tax_rate', 0.0) or 0.0
            item_tax_amount = (unit_price * item_data.quantity) * (tax_rate / 100)
            total_taxes += item_tax_amount

            if product.is_hourly and booking_start and booking_end:
                duration_hours = (booking_end - booking_start).total_seconds() / 3600
                item_total = unit_price * duration_hours * item_data.quantity
            else:
                item_total = unit_price * item_data.quantity
                
            total_amount += item_total
            
            if item_data.travel_fee:
                travel_fees += item_data.travel_fee

            # Payout Logic (Complex)
            # Rule 1: Platform Fee (5%) default
            platform_fee_rate = 0.05
            
            if product.is_resell and product.original_product_id:
                # RESELL MODEL
                # Seller gets: (Selling Price - Supplier Cost)  [Full Margin]
                # Supplier gets: (Supplier Cost * 0.95)         [Pays Comm]
                # Platform gets: (Supplier Cost * 0.05)
                
                # Note: `product.cost_price` MUST hold the Supplier's Wholesale Price for this to work.
                # In `republish_product`, we set cost_price = original.wholesale_price.
                
                supplier_cost_unit = product.cost_price or 0.0
                supplier_cost_total = supplier_cost_unit * item_data.quantity
                
                # Safety check: Seller selling below cost?
                if item_total < supplier_cost_total:
                     # Loss for seller, but we must pay supplier.
                     # Warn? Proceed? Proceed.
                     pass
                     
                # 1. Supplier Payout
                supplier_comm = supplier_cost_total * 0.05
                supplier_net = supplier_cost_total - supplier_comm
                
                # Fetch Supplier Store Owner ID
                if product.supplier_store_id:
                    sup_store = await db.get(Store, product.supplier_store_id)
                    if sup_store:
                        payouts[sup_store.owner_id] = payouts.get(sup_store.owner_id, 0.0) + supplier_net
                
                # 2. Seller Payout (Margin)
                seller_margin = item_total - supplier_cost_total
                payouts[store.owner_id] = payouts.get(store.owner_id, 0.0) + seller_margin
                
                # 3. Stock Sync (Decrement Supplier Stock!)
                # We must fetch the original product and decrement it
                orig_prod = await db.get(Product, product.original_product_id)
                if orig_prod:
                    orig_prod.stock_quantity -= item_data.quantity
                    db.add(orig_prod)
                    
            else:
                # DIRECT SALE MODEL
                # Seller gets: Total * 0.95
                fee = item_total * platform_fee_rate
                net = item_total - fee
                payouts[store.owner_id] = payouts.get(store.owner_id, 0.0) + net
                
                # Update Stock (Direct)
                if product.product_type != "SERVICE":
                    product.stock_quantity -= item_data.quantity
                    db.add(product)
            
            # Détecter si c'est un produit revendu (dropshipping)
            _is_drop = bool(product.is_resell and product.original_product_id)
            _supplier_sid = product.supplier_store_id if _is_drop else None

            # Pour un service avec réservation confirmée (paiement wallet immédiat ou
            # simple réservation), passer directement en SCHEDULED.
            # Les autres produits restent en PENDING.
            _is_service = (product.product_type == ProductType.SERVICE
                           or (hasattr(product, 'product_type')
                               and str(product.product_type) in ("SERVICE", "ProductType.SERVICE")))
            _initial_status = (
                DeliveryStatus.SCHEDULED
                if _is_service and item_data.booking_date
                else DeliveryStatus.PENDING
            )

            # Create Order Item
            order_item = OrderItem(
                product_id=product.id,
                store_id=product.store_id,
                supplier_store_id=_supplier_sid,
                fulfilled_by="SUPPLIER" if _supplier_sid else "SELLER",
                quantity=item_data.quantity,
                unit_price=unit_price,
                tax_amount=item_tax_amount,
                product_title=product.title,
                product_image=product.images[0] if product.images else None,
                booking_date=item_data.booking_date,
                booking_start=item_data.booking_start or item_data.booking_date,
                booking_end=booking_end if item_data.booking_date else None,
                service_location_address=item_data.service_location_address,
                delivery_mode=item_data.delivery_mode,
                delivery_status=_initial_status,
            )
            order_items_objs.append(order_item)
            
            # Payout splits (Seller receives price - commission + tax)
            # Les taxes sont perçues par le vendeur pour son reversement à l'Etat
            commission = getattr(store, "commission_rate", 0.05) if store else 0.05
            # The previous line `item_total = unit_price * item_data.quantity` was a duplicate and has been removed.
            # The payout calculation for direct sales already includes `item_total`.
            # For resell, it's handled separately.
            # We need to add the tax amount to the seller's payout as they are responsible for remitting it.
            if not (product.is_resell and product.original_product_id): # Only for direct sales, resell payout is different
                payouts[store.owner_id] = payouts.get(store.owner_id, 0.0) + item_tax_amount

        for s_id, info in data.shipping_info.items():
            cost = float(info.get("price", 0))
            shipping_cost += cost

            # Fetch store for travel fees and fallback
            store = await db.get(Store, s_id)

            # Types transporteur tiers (Sure More) — la livraison est gérée via DeliveryPayable
            # à la libération (wallet_service). Pas de crédit wallet vendeur ici.
            _transport_types = {"TRANSPORT", "EXPRESS", "MORESURE", "CARRIER",
                                "CARRIER_PAID", "CARRIER_MARKETING"}
            delivery_via_transport = info.get("type", "STORE_STANDARD") in _transport_types

            # Distribute shipping cost proportionally among the items in this store chunk
            s_items = store_items_map.get(s_id, [])
            if s_items and not delivery_via_transport:
                total_s_price = sum((i["product"].discount_price or i["product"].price) * i["data"].quantity for i in s_items)
                for s_item in s_items:
                    prod = s_item["product"]
                    qty = s_item["data"].quantity
                    item_price = (prod.discount_price or prod.price) * qty
                    proportion = (item_price / total_s_price) if total_s_price > 0 else (1 / len(s_items))

                    # Option A : pas de commission sur la livraison boutique — 100% au vendeur
                    item_shipping_cost = cost * proportion

                    # Route vers fournisseur (dropshipping) ou vendeur direct
                    if prod.is_resell and prod.supplier_store_id:
                        sup_store = await db.get(Store, prod.supplier_store_id)
                        if sup_store:
                            delivery_payouts[sup_store.owner_id] = (
                                delivery_payouts.get(sup_store.owner_id, 0.0) + item_shipping_cost
                            )
                    else:
                        if store:
                            delivery_payouts[store.owner_id] = (
                                delivery_payouts.get(store.owner_id, 0.0) + item_shipping_cost
                            )
            
            # Process Travel Fees
            if store and store.service_config:
                price_per_km = float(store.service_config.get("price_per_km", 0))
                free_radius = float(store.service_config.get("free_zone_radius", 0))
                max_radius = float(store.service_config.get("service_zone_radius", 0))

                if store.coordinates and data.shipping_address and data.shipping_address.get("coordinates"):
                    store_coords = (store.coordinates.get("lat"), store.coordinates.get("lon"))
                    client_coords = (data.shipping_address["coordinates"].get("lat"), data.shipping_address["coordinates"].get("lon"))
                    
                    if all(v is not None for v in list(store_coords) + list(client_coords)):
                        distance_km = geodesic(store_coords, client_coords).km
                        if max_radius > 0 and distance_km > max_radius:
                             raise HTTPException(status_code=400, detail=f"Hors zone pour {store.name}")

                        if distance_km > free_radius and price_per_km > 0:
                            extra_km = distance_km - free_radius
                            fee = extra_km * price_per_km
                            travel_fees += fee
                            breakouts_sum = fee
                            payouts[store.owner_id] = payouts.get(store.owner_id, 0.0) + fee

        total_amount += total_taxes + shipping_cost + travel_fees

        # 3. Payment
        payment_status = "pending"
        if data.payment_method == "wallet":
            user = await db.get(User, user_id)
            if user.wallet_balance < total_amount:
                raise HTTPException(status_code=400, detail="Solde insuffisant")
            user.wallet_balance -= total_amount
            db.add(user)
            payment_status = "paid"

        # 4. Create Order
        # platform = total - produits vendeurs - frais livraison (livraison sans commission)
        platform_total = total_amount - sum(payouts.values()) - sum(delivery_payouts.values())

        # ESCROW : fonds conservés jusqu'à la confirmation / délai tacite.
        # transfers : montants produits (commission 5% appliquée à la libération)
        # delivery_fee : frais livraison boutique (0% commission, crédités en intégralité)
        all_uids = set(list(payouts.keys()) + list(delivery_payouts.keys()))
        payment_splits = {
            "platform": round(platform_total, 2),
            "transfers": [
                {
                    "user_id":      uid,
                    "amount":       round(payouts.get(uid, 0.0), 2),       # produits → commission 5% à la libération
                    "delivery_fee": round(delivery_payouts.get(uid, 0.0), 2),  # livraison → 0% commission
                }
                for uid in all_uids
            ],
            "status": "FUNDS_HELD",
        }

        order = Order(
            order_number=generate_order_number(),
            customer_id=user_id,
            total_amount=total_amount,
            initial_total_amount=total_amount,
            tax_amount=total_taxes,
            travel_fee=travel_fees,
            shipping_address=data.shipping_address,
            billing_address=data.billing_address,
            payment_method=data.payment_method,
            payment_status=payment_status,
            notes=data.notes,
            shipping_info=data.shipping_info,
            payment_splits=payment_splits,
            order_status=OrderStatus.PAID if payment_status == "paid" else OrderStatus.PENDING,
            status_history=[
                {
                    "status": "PAID" if payment_status == "paid" else "PENDING",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "note": "Commande créée"
                }
            ],
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            funds_released=False, # Explicitly False
            items=order_items_objs
        )
        
        db.add(order)
        await db.commit()
        # order.id is a Python-generated UUID — no refresh needed.
        # db.refresh() would expire order_items_objs attributes, triggering
        # a synchronous lazy-load when we access item.delivery_status below.

        for item in order_items_objs:
            item.order_id = order.id
            # Ajouter l'étape SCHEDULED dans le suivi pour les services confirmés
            if item.delivery_status == DeliveryStatus.SCHEDULED and item.booking_start:
                from sqlalchemy.orm.attributes import flag_modified as _fm
                item.delivery_tracking_steps = [{
                    "status":    "SCHEDULED",
                    "label":     f"Réservation confirmée — {item.booking_start.strftime('%d/%m/%Y à %H:%M') if hasattr(item.booking_start, 'strftime') else item.booking_start}",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }]
                _fm(item, "delivery_tracking_steps")
            db.add(item)

        await db.commit()

        # 5. Transporteur — créer les missions pour les items TRANSPORT/EXPRESS
        try:
            from services.transporteur_service import create_shipping_mission
            transport_modes = {"TRANSPORT", "EXPRESS"}
            # Group items by store that need a transporteur mission
            store_transport_items: Dict[str, list] = {}
            for item in order_items_objs:
                if item.delivery_mode and item.delivery_mode.upper() in transport_modes:
                    if item.store_id not in store_transport_items:
                        store_transport_items[item.store_id] = []
                    store_transport_items[item.store_id].append(item)

            if store_transport_items:
                shipping_addr = data.shipping_address or {}
                recipient_name = (
                    f"{shipping_addr.get('first_name', '')} {shipping_addr.get('last_name', '')}".strip()
                    or shipping_addr.get('name', 'Client')
                )
                recipient_phone = shipping_addr.get('phone') or shipping_addr.get('phoneNumber')
                to_address = (
                    shipping_addr.get('address', '')
                    + (f", {shipping_addr.get('city', '')}" if shipping_addr.get('city') else '')
                ).strip(', ') or 'Adresse de livraison'

                # Calculate straight-line distance from coordinates if available
                distance_km = None
                coords = shipping_addr.get('coordinates') or {}
                to_lat = coords.get('lat')
                to_lng = coords.get('lng') or coords.get('lon')

                updated_shipping_info = dict(data.shipping_info or {})

                for s_id, s_items in store_transport_items.items():
                    store_obj = await db.get(Store, s_id)
                    if not store_obj:
                        continue

                    sender_name = store_obj.name or "Boutique"
                    from_address = store_obj.address or store_obj.name or "Adresse boutique"

                    # Approximate distance from store coords → client coords
                    if to_lat and to_lng and store_obj.coordinates:
                        import math
                        s_lat = store_obj.coordinates.get('lat', 0)
                        s_lng = store_obj.coordinates.get('lon') or store_obj.coordinates.get('lng', 0)
                        if s_lat and s_lng:
                            R = 6371
                            phi1, phi2 = math.radians(s_lat), math.radians(to_lat)
                            a = (math.sin((to_lat - s_lat) * math.pi / 360) ** 2
                                 + math.cos(phi1) * math.cos(phi2)
                                 * math.sin((to_lng - s_lng) * math.pi / 360) ** 2)
                            distance_km = round(2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a)) * 1.3, 1)

                    # Detect urgency from items' delivery mode
                    urgency = "normal"
                    for it in s_items:
                        if it.delivery_mode and it.delivery_mode.upper() == "EXPRESS":
                            urgency = "express"
                            break

                    items_desc = ", ".join(it.product_title for it in s_items)
                    notes = f"Commande #{order.order_number} — {items_desc}"

                    mission = await create_shipping_mission(
                        order_ref=order.order_number,
                        store_name=store_obj.name,
                        sender_name=sender_name,
                        sender_phone=getattr(store_obj, 'phone', None),
                        from_address=from_address,
                        recipient_name=recipient_name,
                        recipient_phone=recipient_phone,
                        to_address=to_address,
                        distance_km=distance_km,
                        urgency=urgency,
                        notes=notes,
                    )

                    if mission:
                        # Store mission ID inside shipping_info for this store
                        store_info = dict(updated_shipping_info.get(s_id, {}))
                        store_info["transporteur_mission_id"] = mission["id"]
                        store_info["transporteur_status"]     = str(mission.get("status", "accepted"))
                        store_info["transporteur_fee"]        = mission.get("fee")
                        updated_shipping_info[s_id] = store_info

                # Persist updated shipping_info with mission IDs
                if updated_shipping_info != dict(data.shipping_info or {}):
                    order.shipping_info = updated_shipping_info
                    db.add(order)
                    await db.commit()

        except Exception as e_transport:
            logger.warning(f"Transporteur mission creation failed (non-blocking): {e_transport}")

        # 6. Email Notifications
        try:
            user = await db.get(User, user_id)
            if user and user.email:
                for item in order_items_objs:
                    # Booking Confirmation (Client)
                    if item.booking_start:
                        booking_date_str = item.booking_start.strftime("%d/%m/%Y")
                        booking_time_str = item.booking_start.strftime("%H:%M")
                        
                        email_html = EmailTemplates.get_booking_confirmation(
                            user.first_name, 
                            order.order_number, 
                            item.product_title, 
                            booking_date_str, 
                            booking_time_str, 
                            item.service_location_address or "Adresse enregistrée", 
                            item.unit_price * item.quantity
                        )
                        send_email_background(user.email, f"Confirmation réservation #{order.order_number}", email_html)

                        # Artisan Notification
                        store = await db.get(Store, item.store_id)
                        if store:
                            owner = await db.get(User, store.owner_id)
                            if owner and owner.email:
                                 email_artisan_html = EmailTemplates.get_artisan_notification(
                                     owner.first_name,
                                     f"{user.first_name} {user.last_name}",
                                     item.product_title,
                                     booking_date_str,
                                     booking_time_str,
                                     item.service_location_address or "Adresse enregistrée",
                                     (item.unit_price * item.quantity) * 0.95 
                                 )
                                 send_email_background(owner.email, f"Nouvelle réservation: {user.first_name}", email_artisan_html)

        except Exception as e:
            logger.info(f"Email notification failed (non-blocking): {e}")

        # Refresh to load relationships
        stmt = (
            select(Order)
            .options(
                selectinload(Order.items)
                .selectinload(OrderItem.product)
                .selectinload(Product.store)
            )
            .where(Order.id == order.id)
        )
        result = await db.exec(stmt)
        return result.one()

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        # Log payload debug
        logger.debug(f"Order payload: {data.model_dump()}")
        raise HTTPException(status_code=500, detail=f"Erreur création commande: {str(e)}")

@router.get("/{order_id}/shipping")
async def get_order_shipping_status(
    order_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """
    Retourne le statut de livraison transporteur pour une commande.
    Proxy vers le service TransporteurPro.
    """
    order = await db.get(Order, order_id)
    if not order or order.customer_id != user_id:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    shipping_info = order.shipping_info or {}
    missions = []

    from services.transporteur_service import get_mission_status

    for store_id, info in shipping_info.items():
        if not isinstance(info, dict):
            continue
        mission_id = info.get("transporteur_mission_id")
        if not mission_id:
            continue

        status_data = await get_mission_status(mission_id)

        # Fusion : données TransporteurPro (prioritaires) + fallback shipping_info local
        base = status_data or {
            "status": info.get("transporteur_status", "accepted"),
            "fee":    info.get("transporteur_fee"),
        }

        # tracking_code : priorité TransporteurPro, sinon shipping_info local
        if not base.get("tracking_code") and info.get("tracking_code"):
            base["tracking_code"] = info["tracking_code"]

        missions.append({
            "store_id":   store_id,
            "mission_id": mission_id,
            **base,
        })

    return {"order_id": order_id, "missions": missions}


@router.put("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: str,
    status_update: OrderStatusUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    stmt = select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    result = await db.exec(stmt)
    order = result.first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Commande non trouvée")

    is_customer = order.customer_id == user_id
    is_store_owner = False
    
    store_ids = list(set(item.store_id for item in order.items))
    if store_ids:
        store_stmt = select(Store).where(col(Store.id).in_(store_ids)).where(Store.owner_id == user_id)
        store_res = await db.exec(store_stmt)
        if store_res.first():
            is_store_owner = True

    if not (is_customer or is_store_owner):
        raise HTTPException(status_code=403, detail="Non autorisé")

    if is_customer and status_update.status != OrderStatus.CANCELLED:
        raise HTTPException(status_code=403, detail="Le client peut seulement annuler")
    
    if is_customer and order.order_status in [OrderStatus.SHIPPED, OrderStatus.DELIVERED]:
        raise HTTPException(status_code=400, detail="Déjà expédié/livré")

    # Cancellation Logic
    if status_update.status == OrderStatus.CANCELLED:
        now_utc = datetime.now(timezone.utc)

        # ── 1. Politique annulation service (24h) ─────────────────────────
        first_booking = next((item for item in order.items if item.booking_start), None)
        if first_booking and is_customer:
            booking_start = first_booking.booking_start
            if booking_start.tzinfo is None:
                booking_start = booking_start.replace(tzinfo=timezone.utc)
            if booking_start - now_utc < timedelta(hours=24):
                raise HTTPException(
                    status_code=400,
                    detail="Annulation impossible moins de 24h avant le rendez-vous. Contactez l'artisan directement."
                )

        # ── 2. Annuler la mission transporteur si elle existe ─────────────
        shipping_info = dict(order.shipping_info or {})
        for sid, sinfo in shipping_info.items():
            if isinstance(sinfo, dict):
                mission_id = sinfo.get("transporteur_mission_id")
                if mission_id:
                    try:
                        from services.transporteur_service import cancel_mission
                        await cancel_mission(mission_id)
                        sinfo["transporteur_status"] = "cancelled"
                    except Exception as te:
                        logger.warning(f"Impossible d'annuler la mission {mission_id}: {te}")
        if order.shipping_info:
            from sqlalchemy.orm.attributes import flag_modified
            order.shipping_info = shipping_info
            flag_modified(order, "shipping_info")

        # ── 3. Restaurer le stock pour tous les articles non-service ──────
        for item in order.items:
            if item.delivery_status not in (DeliveryStatus.CANCELLED, DeliveryStatus.DELIVERED):
                product = await db.get(Product, item.product_id)
                if product and getattr(product, 'product_type', None) != ProductType.SERVICE:
                    product.stock_quantity = (product.stock_quantity or 0) + item.quantity
                    db.add(product)
                item.delivery_status = DeliveryStatus.CANCELLED
                db.add(item)

        # ── 4. Remboursement selon le mode de paiement ────────────────────
        refund_amount = float(order.total_amount or 0)

        if order.payment_status == "paid" and refund_amount > 0:
            payment_method = getattr(order.payment_method, 'value', str(order.payment_method or ''))

            if payment_method == "wallet":
                # Remboursement immédiat sur le wallet
                await refund_to_client(
                    session=db,
                    order=order,
                    amount=refund_amount,
                    reason=WalletTransactionReason.REFUND_CLIENT,
                    note=f"Remboursement annulation commande #{order.order_number}",
                )
                order.payment_status = "refunded"

            else:
                # MonCash / autre : remboursement manuel requis
                order.payment_status = "pending_refund"
                logger.info(
                    f"Commande {order.order_number} annulée — remboursement manuel requis "
                    f"({payment_method}, {refund_amount} HTG)"
                )

        # ── 5. Débit vendeur si fonds déjà libérés ────────────────────────
        if order.funds_released:
            from sqlalchemy.orm.attributes import flag_modified as _fm
            store_ids_seen = set()
            for item in order.items:
                if item.store_id in store_ids_seen:
                    continue
                store_ids_seen.add(item.store_id)
                store_obj = await db.get(Store, item.store_id)
                if not store_obj:
                    continue
                # Montant brut pour ce store
                store_gross = sum(
                    i.unit_price * i.quantity
                    for i in order.items
                    if i.store_id == item.store_id
                )
                net_received = round(store_gross * 0.95, 2)   # ce que le vendeur a reçu
                await _record_wallet_tx(
                    session=db,
                    user_id=store_obj.owner_id,
                    amount=net_received,
                    tx_type=WalletTransactionType.DEBIT,
                    reason=WalletTransactionReason.REFUND_CLIENT,
                    order_id=order.id,
                    store_id=item.store_id,
                    note=f"Remboursement client — annulation commande #{order.order_number}",
                    created_by="SYSTEM",
                )

        # ── 6. Notification email client + vendeurs ───────────────────────
        try:
            c_user = await db.get(User, order.customer_id)
            if c_user and c_user.email:
                from email_service import send_email
                refund_note = (
                    "Votre wallet a été crédité immédiatement."
                    if order.payment_status == "refunded"
                    else "Un remboursement sera effectué sous 2-5 jours ouvrés."
                )
                html = (
                    f"<h2>Commande #{order.order_number} annulée</h2>"
                    f"<p>Bonjour {c_user.first_name or 'Client'},</p>"
                    f"<p>Votre commande a été annulée. Montant : <strong>{refund_amount:.2f} HTG</strong></p>"
                    f"<p>{refund_note}</p>"
                )
                await send_email(c_user.email, f"Commande #{order.order_number} annulée", html)
        except Exception as mail_err:
            logger.warning(f"Email annulation non-bloquant: {mail_err}")

    # Auto-Validation Timer Logic
    if status_update.status == OrderStatus.DELIVERED and order.order_status != OrderStatus.DELIVERED:
        # Set timer to 3 days from now
        now = datetime.now(timezone.utc)
        order.tacit_validation_at = now + timedelta(days=3)
        
    order.order_status = status_update.status
    
    # Update History
    new_history_entry = {
        "status": status_update.status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "note": status_update.reason if hasattr(status_update, 'reason') else "Mise à jour du statut"
    }
    # Ensure current is list
    current_history = order.status_history if order.status_history else []
    order.status_history = current_history + [new_history_entry]

    order.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(order)
    return order

@router.post("/{order_id}/items/{item_id}/cancel", response_model=OrderResponse)
async def cancel_order_item(
    order_id: str,
    item_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Client cancels a specific item from their order (Partial Cancellation)."""
    # 1. Fetch item and order
    item_stmt = select(OrderItem).where(OrderItem.id == item_id, OrderItem.order_id == order_id)
    item_res = await db.exec(item_stmt)
    item = item_res.first()
    
    if not item:
        raise HTTPException(status_code=404, detail="Article introuvable dans cette commande")
    
    order_stmt = select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    order_res = await db.exec(order_stmt)
    order = order_res.first()
    
    if not order or order.customer_id != user_id:
        raise HTTPException(status_code=403, detail="Non autorisé")
    
    # 2. Verification: Can it be cancelled?
    if item.delivery_status in [DeliveryStatus.SHIPPED, DeliveryStatus.DELIVERED, DeliveryStatus.COMPLETED]:
        raise HTTPException(status_code=400, detail="L'article est déjà en cours d'expédition ou livré")
    
    if item.delivery_status == DeliveryStatus.CANCELLED:
        raise HTTPException(status_code=400, detail="L'article est déjà annulé")

    # 3. Calculate refund (unit_price * quantity)
    refund_amount = item.unit_price * item.quantity
    
    # 4. Restore Stock
    product = await db.get(Product, item.product_id)
    if product and product.product_type != "SERVICE":
        product.stock_quantity += item.quantity
        db.add(product)

    # 5. Mark Item as CANCELLED
    item.delivery_status = DeliveryStatus.CANCELLED
    item.cancelled_at = datetime.now(timezone.utc)
    item.cancel_reason = "Annulation partielle par le client"
    db.add(item)

    # 6. Refund Client (Wallet)
    await refund_to_client(
        session=db,
        order=order,
        amount=refund_amount,
        note=f"Remboursement article annulé: {item.product_title}"
    )

    # 7. Update Order Metadata
    order.total_amount = max(0.0, order.total_amount - refund_amount)
    
    # Update payment splits (remove this item's share)
    # 95% of unit_price * quantity went to the store owner
    store_owner_payout_deduction = round(refund_amount * 0.95, 2)
    
    if order.payment_splits and "transfers" in order.payment_splits:
        # Find store owner in splits
        store = await db.get(Store, item.store_id)
        if store:
            for t in order.payment_splits["transfers"]:
                if t["user_id"] == store.owner_id:
                    t["amount"] = max(0.0, t["amount"] - store_owner_payout_deduction)
                    break
            # Also reduce platform share
            platform_share_deduction = refund_amount - store_owner_payout_deduction
            order.payment_splits["platform"] = max(0.0, order.payment_splits["platform"] - platform_share_deduction)

    # 8. Update Status History
    new_history = {
        "status": order.order_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "note": f"L'article '{item.product_title}' a été annulé par le client."
    }
    order.status_history = (order.status_history or []) + [new_history]

    # 9. Check if all items are cancelled -> Cancel Order
    all_cancelled = True
    for o_item in order.items:
        if o_item.id != item_id and o_item.delivery_status != DeliveryStatus.CANCELLED:
            all_cancelled = False
            break
            
    if all_cancelled:
        order.order_status = OrderStatus.CANCELLED
        order.payment_status = "refunded"

    order.updated_at = datetime.now(timezone.utc)
    db.add(order)
    await db.commit()
    
    # Return refreshed order with relationships
    stmt = (
        select(Order)
        .options(
            selectinload(Order.items)
            .selectinload(OrderItem.product)
            .selectinload(Product.store)
        )
        .where(Order.id == order.id)
    )
    res = await db.exec(stmt)
    return res.one()


@router.post("/{order_id}/confirm", response_model=OrderResponse)
async def confirm_reception(
    order_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Client explicitly confirms reception and satisfaction. Releases funds immediately."""
    order = await db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")
        
    if order.customer_id != user_id:
        raise HTTPException(status_code=403, detail="Non autorisé")
        
    # Accepter si DELIVERED en DB OU si le transporteur confirme la livraison
    # (cas où le webhook n'a pas encore mis à jour order_status)
    transporteur_delivered = any(
        isinstance(info, dict) and info.get("transporteur_status") == "delivered"
        for info in (order.shipping_info or {}).values()
    )

    if order.order_status not in (OrderStatus.DELIVERED, OrderStatus.SHIPPED) and not transporteur_delivered:
        raise HTTPException(status_code=400, detail="La commande doit être livrée pour confirmer")

    # Si le transporteur a livré mais order_status n'est pas encore DELIVERED, corriger
    if order.order_status != OrderStatus.DELIVERED and transporteur_delivered:
        order.order_status = OrderStatus.DELIVERED
        from sqlalchemy.orm.attributes import flag_modified as _fm
        _fm(order, "order_status")

    # Release Funds Logic (Copy of cron logic or call shared function)
    # Ideally shared. For MVP, inline.
    if not order.funds_released:
        splits = order.payment_splits or {}
        transfers = splits.get("transfers", [])
        
        for transfer in transfers:
            uid = transfer.get("user_id")
            amt = transfer.get("amount", 0.0)
            if amt > 0:
                user = await db.get(User, uid)
                if user:
                    user.wallet_balance += amt
                    db.add(user)
        
        order.funds_released = True
        order.order_status = OrderStatus.COMPLETED
        if not splits.get("status"):
             splits["status"] = "FUNDS_RELEASED_MANUAL"
        else:
             splits["status_history"] = splits.get("status_history", []) + ["FUNDS_RELEASED_MANUAL"]
        order.payment_splits = splits
        
    db.add(order)
    await db.commit()
    await db.refresh(order)
    return order

@router.post("/{order_id}/dispute", response_model=DisputeResponse)
async def create_dispute(
    order_id: str,
    dispute_data: DisputeCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Client opens a dispute. Stops auto-release timer."""
    order = await db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")
        
    if order.customer_id != user_id:
        raise HTTPException(status_code=403, detail="Non autorisé")
        
    # Allowed statuses for dispute: PAID, PREPARING, SHIPPED, DELIVERED
    # Not COMPLETED or CANCELLED
    if order.order_status in [OrderStatus.COMPLETED, OrderStatus.CANCELLED, OrderStatus.REFUNDED]:
        raise HTTPException(status_code=400, detail="Impossible d'ouvrir un litige sur une commande terminée/annulée")
        
    # Check existing dispute
    stmt = select(Dispute).where(Dispute.order_id == order_id).where(Dispute.status.in_(["OPEN", "RETURN_REQUESTED"]))
    existing = await db.exec(stmt)
    if existing.first():
        raise HTTPException(status_code=400, detail="Un litige est déjà ouvert pour cette commande")
        
    # Create Dispute
    # Store ID? Order might have multiple stores. Usually dispute against specific item or whole order?
    # Simplification: Dispute against the first store found in items (Primary store).
    # Or we require item_id in DisputeCreate? User req didn't specify granular dispute.
    # Let's verify store ownership from order items.
    store_id = order.items[0].store_id if order.items else None
    if not store_id:
         raise HTTPException(status_code=400, detail="Erreur système: Commande sans boutique")
         
    # Deadline vendeur : 3 jours pour répondre, sinon auto-escalade
    seller_deadline = datetime.now(timezone.utc) + timedelta(days=3)

    dispute = Dispute(
        order_id=order_id,
        user_id=user_id,
        store_id=store_id,
        reason=dispute_data.reason,
        description=dispute_data.description,
        evidence_images=dispute_data.evidence_images,
        status="OPEN",
        seller_deadline=seller_deadline,
    )

    # Update Order
    order.order_status = OrderStatus.DISPUTE
    order.tacit_validation_at = None  # Arrêter le timer d'auto-confirmation
    order.escrow_status = "disputed"   # Bloquer la libération des fonds (Flux D)
    
    db.add(dispute)
    db.add(order)
    await db.commit()
    await db.refresh(dispute)

    # Notify the store owner about the dispute
    try:
        store_obj = await db.get(Store, store_id)
        if store_obj:
            notification = Notification(
                user_id=store_obj.owner_id,
                notification_type="dispute_opened",
                title="⚠️ Litige ouvert sur une commande",
                message=f"Un client a ouvert un litige sur la commande #{order.order_number}. Motif : {dispute_data.reason}"
            )
            db.add(notification)
            await db.commit()
    except Exception as notif_err:
        logger.info(f"Notification error (non-blocking): {notif_err}")

    return dispute


@router.get("/{order_id}/dispute")
async def get_order_dispute(
    order_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Buyer or seller can check if a dispute exists for an order and see its status."""
    order = await db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    # Verify access
    is_customer = order.customer_id == user_id
    is_store_owner = False
    if not is_customer:
        store_ids_stmt = select(Store).where(Store.owner_id == user_id)
        my_stores = (await db.exec(store_ids_stmt)).all()
        my_store_ids = {s.id for s in my_stores}
        items_stmt = select(OrderItem).where(OrderItem.order_id == order_id)
        items = (await db.exec(items_stmt)).all()
        if any(i.store_id in my_store_ids for i in items):
            is_store_owner = True

    if not (is_customer or is_store_owner):
        raise HTTPException(status_code=403, detail="Non autorisé")

    stmt = select(Dispute).where(Dispute.order_id == order_id).order_by(Dispute.created_at.desc())
    result = await db.exec(stmt)
    dispute = result.first()

    if not dispute:
        return {"dispute": None}

    buyer = await db.get(User, dispute.user_id)
    store_obj = await db.get(Store, dispute.store_id)

    return {
        "dispute": {
            "id":                    dispute.id,
            "status":                dispute.status,
            "reason":                dispute.reason,
            "description":           dispute.description,
            "evidence_images":       dispute.evidence_images or [],
            "seller_response":       dispute.seller_response,
            "seller_evidence_images": dispute.seller_evidence_images or [],
            "seller_responded_at":   dispute.seller_responded_at.isoformat() if dispute.seller_responded_at else None,
            "seller_deadline":       dispute.seller_deadline.isoformat() if getattr(dispute, "seller_deadline", None) else None,
            "admin_verdict":         dispute.admin_verdict,
            "resolution_notes":      dispute.resolution_notes,
            "partial_amount_buyer":  dispute.partial_amount_buyer,
            "partial_amount_seller": dispute.partial_amount_seller,
            "total_amount":          order.total_amount,
            "created_at":            dispute.created_at.isoformat(),
            "resolved_at":           dispute.resolved_at.isoformat() if dispute.resolved_at else None,
            "buyer_name":            f"{buyer.first_name} {buyer.last_name}" if buyer else "Client",
            "store_name":            store_obj.name if store_obj else "Boutique",
        }
    }


class DisputeEvidenceUpdate(BaseModel):
    evidence_images: List[str]

@router.post("/{order_id}/dispute/evidence")
async def add_dispute_evidence(
    order_id: str,
    body: DisputeEvidenceUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Buyer adds more evidence to an existing open dispute."""
    order = await db.get(Order, order_id)
    if not order or order.customer_id != user_id:
        raise HTTPException(status_code=403, detail="Non autorisé")

    stmt = select(Dispute).where(Dispute.order_id == order_id, Dispute.status.in_(["OPEN", "SELLER_RESPONDED", "INVESTIGATION"]))
    result = await db.exec(stmt)
    dispute = result.first()
    if not dispute:
        raise HTTPException(status_code=404, detail="Litige actif introuvable")

    existing = dispute.evidence_images or []
    dispute.evidence_images = existing + body.evidence_images
    db.add(dispute)
    await db.commit()
    return {"status": "evidence_added", "total_images": len(dispute.evidence_images)}


class SellerDisputeResponse(BaseModel):
    response: str
    evidence_images: Optional[List[str]] = []

@store_router.post("/{order_id}/dispute/respond")
async def seller_respond_to_dispute(
    order_id: str,
    body: SellerDisputeResponse,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Seller submits their response to a dispute."""
    # Verify seller owns a store that's part of this order
    stores_stmt = select(Store).where(Store.owner_id == user_id)
    my_stores = (await db.exec(stores_stmt)).all()
    my_store_ids = {s.id for s in my_stores}

    items_stmt = select(OrderItem).where(OrderItem.order_id == order_id)
    items = (await db.exec(items_stmt)).all()
    order_store_ids = {i.store_id for i in items}

    if not (my_store_ids & order_store_ids):
        raise HTTPException(status_code=403, detail="Non autorisé — commande non associée à votre boutique")

    stmt = select(Dispute).where(Dispute.order_id == order_id, Dispute.status.in_(["OPEN", "INVESTIGATION"]))
    result = await db.exec(stmt)
    dispute = result.first()
    if not dispute:
        raise HTTPException(status_code=404, detail="Litige actif introuvable ou déjà résolu")

    dispute.seller_response = body.response
    dispute.seller_evidence_images = body.evidence_images or []
    dispute.seller_responded_at = datetime.now(timezone.utc)
    dispute.status = "SELLER_RESPONDED"
    db.add(dispute)

    # Notify the buyer
    try:
        order = await db.get(Order, order_id)
        notification = Notification(
            user_id=order.customer_id,
            notification_type="dispute_seller_responded",
            title="💬 Le vendeur a répondu à votre litige",
            message=f"Votre litige sur la commande #{order.order_number if order else order_id[:8]} a reçu une réponse du vendeur. Un arbitrage admin sera effectué prochainement."
        )
        db.add(notification)
    except Exception as ne:
        logger.info(f"Notification error: {ne}")

    await db.commit()
    return {"status": "response_submitted", "dispute_status": dispute.status}


@store_router.get("/disputes")
async def get_store_disputes(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Seller sees all disputes related to their stores."""
    stores_stmt = select(Store).where(Store.owner_id == user_id)
    my_stores = (await db.exec(stores_stmt)).all()
    store_ids = [s.id for s in my_stores]

    if not store_ids:
        return []

    stmt = select(Dispute).where(col(Dispute.store_id).in_(store_ids)).order_by(Dispute.created_at.desc())
    result = await db.exec(stmt)
    disputes = result.all()

    output = []
    for d in disputes:
        order = await db.get(Order, d.order_id)
        buyer = await db.get(User, d.user_id)
        store_obj = await db.get(Store, d.store_id)
        output.append({
            "id": d.id,
            "order_id": d.order_id,
            "order_number": order.order_number if order else "N/A",
            "store_name": store_obj.name if store_obj else "Boutique",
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
            "total_amount": order.total_amount if order else 0,
        })
    return output


# ── Upload preuves (photos) pour un litige ───────────────────────────────────

@router.post("/{order_id}/dispute/upload-evidence")
async def upload_dispute_evidence(
    order_id: str,
    files: List[UploadFile] = File(...),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Acheteur uploade des photos comme preuve (max 5 fichiers, 5 MB chacun)."""
    order = await db.get(Order, order_id)
    if not order or order.customer_id != user_id:
        raise HTTPException(status_code=403, detail="Non autorisé")

    stmt = select(Dispute).where(
        Dispute.order_id == order_id,
        Dispute.status.in_(["OPEN", "SELLER_RESPONDED", "INVESTIGATION"])
    )
    dispute = (await db.exec(stmt)).first()
    if not dispute:
        raise HTTPException(status_code=404, detail="Litige actif introuvable")

    return await _save_dispute_files(dispute, files, "evidence_images", db)


@store_router.post("/{order_id}/dispute/upload-evidence")
async def seller_upload_dispute_evidence(
    order_id: str,
    files: List[UploadFile] = File(...),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Vendeur uploade des photos comme contre-preuve."""
    stores_stmt = select(Store).where(Store.owner_id == user_id)
    my_store_ids = {s.id for s in (await db.exec(stores_stmt)).all()}
    items = (await db.exec(select(OrderItem).where(OrderItem.order_id == order_id))).all()
    if not ({i.store_id for i in items} & my_store_ids):
        raise HTTPException(status_code=403, detail="Non autorisé")

    stmt = select(Dispute).where(
        Dispute.order_id == order_id,
        Dispute.status.in_(["OPEN", "INVESTIGATION", "SELLER_RESPONDED"])
    )
    dispute = (await db.exec(stmt)).first()
    if not dispute:
        raise HTTPException(status_code=404, detail="Litige actif introuvable")

    return await _save_dispute_files(dispute, files, "seller_evidence_images", db)


async def _save_dispute_files(
    dispute: Dispute,
    files: List[UploadFile],
    field: str,
    db: AsyncSession,
) -> dict:
    import aiofiles, os as _os
    MAX_FILES = 5
    MAX_SIZE  = 5 * 1024 * 1024  # 5 MB
    ALLOWED   = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}

    upload_dir = _os.path.join(_os.path.dirname(_os.path.dirname(__file__)), "static", "uploads", "dispute_evidence")
    _os.makedirs(upload_dir, exist_ok=True)

    existing: List[str] = getattr(dispute, field) or []
    if len(existing) + len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"Maximum {MAX_FILES} fichiers par partie")

    saved_urls = []
    for f in files:
        ext = _os.path.splitext(f.filename or "")[-1].lower()
        if ext not in ALLOWED:
            raise HTTPException(status_code=400, detail=f"Format non autorisé : {ext}. Acceptés : {', '.join(ALLOWED)}")
        content = await f.read()
        if len(content) > MAX_SIZE:
            raise HTTPException(status_code=400, detail="Fichier trop grand (max 5 MB)")
        fname = f"{generate_uuid()}{ext}"
        path  = _os.path.join(upload_dir, fname)
        async with aiofiles.open(path, "wb") as out:
            await out.write(content)
        saved_urls.append(f"/static/uploads/dispute_evidence/{fname}")

    updated = existing + saved_urls
    if field == "evidence_images":
        dispute.evidence_images = updated
        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(dispute, "evidence_images")
    else:
        dispute.seller_evidence_images = updated
        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(dispute, "seller_evidence_images")

    if dispute.status == "OPEN" and field == "seller_evidence_images":
        dispute.status = "SELLER_RESPONDED"
        from datetime import datetime, timezone as _tz
        dispute.seller_responded_at = datetime.now(_tz.utc)

    db.add(dispute)
    await db.commit()
    return {"uploaded": saved_urls, "total": len(updated)}


# ── Verdict admin sur un litige ───────────────────────────────────────────────

class DisputeVerdictBody(BaseModel):
    verdict: str                          # REFUND_CLIENT | RELEASE_SELLER | PARTIAL
    notes: Optional[str] = None
    partial_amount_buyer: Optional[float] = None
    partial_amount_seller: Optional[float] = None


@router.post("/{order_id}/dispute/verdict")
async def admin_dispute_verdict(
    order_id: str,
    body: DisputeVerdictBody,
    db: AsyncSession = Depends(get_session),
    admin_id: str = Depends(get_current_user_id),
):
    """Admin rend un verdict définitif sur un litige."""
    from services.wallet_service import release_disputed_funds
    from models import utc_now as _now
    from sanitize import sanitize_reason

    admin = await db.get(User, admin_id)
    if not admin or "admin" not in [r.get("role_type") for r in (admin.roles or [])]:
        raise HTTPException(status_code=403, detail="Acces admin requis")

    if body.verdict not in ("REFUND_CLIENT", "RELEASE_SELLER", "PARTIAL"):
        raise HTTPException(status_code=400, detail="Verdict invalide")

    stmt = select(Dispute).where(
        Dispute.order_id == order_id,
        Dispute.status.in_(["OPEN", "SELLER_RESPONDED", "INVESTIGATION"])
    )
    dispute = (await db.exec(stmt)).first()
    if not dispute:
        raise HTTPException(status_code=404, detail="Litige introuvable ou déjà résolu")

    order = await db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    dispute.admin_verdict        = body.verdict
    dispute.resolution_notes     = sanitize_reason(body.notes)
    dispute.partial_amount_buyer = body.partial_amount_buyer
    dispute.partial_amount_seller= body.partial_amount_seller
    dispute.status               = "RESOLVED"
    dispute.resolved_at          = _now()
    db.add(dispute)

    # Appliquer le verdict financier
    result = await release_disputed_funds(
        session=db,
        order=order,
        verdict=body.verdict,
        partial_buyer=body.partial_amount_buyer or 0,
        partial_seller=body.partial_amount_seller or 0,
        admin_id=admin_id,
    )

    # Réinitialiser le timer tacite si les fonds sont relâchés
    order.tacit_validation_at = None
    db.add(order)

    # Notifier acheteur + vendeur
    buyer_msg  = {"REFUND_CLIENT": "Votre litige a été résolu en votre faveur — remboursement effectué.",
                  "RELEASE_SELLER": "Votre litige a été refusé. Les fonds ont été relâchés au vendeur.",
                  "PARTIAL": f"Verdict partiel : {body.partial_amount_buyer or 0:.2f} HTG remboursés."}.get(body.verdict, "Litige résolu.")
    seller_msg = {"REFUND_CLIENT": "Le litige a été résolu en faveur du client.",
                  "RELEASE_SELLER": "Le litige a été résolu en votre faveur — fonds relâchés.",
                  "PARTIAL": "Verdict partiel rendu sur le litige."}.get(body.verdict, "Litige résolu.")

    for uid, msg in [(order.customer_id, buyer_msg), (dispute.store_id, seller_msg)]:
        try:
            n = Notification(user_id=uid, notification_type="dispute_resolved",
                             title="⚖️ Verdict litige", message=msg + (f" Note : {body.notes}" if body.notes else ""))
            db.add(n)
        except Exception:
            pass

    await db.commit()
    return {"status": "RESOLVED", "verdict": body.verdict, "financial_result": result}


# ----------------- STORE ENDPOINTS (store_router) -----------------


@store_router.get("", response_model=List[dict])
async def get_store_orders(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """
    Retrieve orders that contain items from the current vendor's stores.
    IMPORTANT: Only returns items belonging to this vendor's stores (not other vendors' items).
    """
    # 1. Get all stores owned by this vendor
    stores_stmt = select(Store).where(Store.owner_id == user_id)
    stores_res = await db.exec(stores_stmt)
    my_stores = stores_res.all()
    store_ids = [s.id for s in my_stores]

    if not store_ids:
        return []

    # 2. Get items from this vendor's stores OR items where this vendor is the supplier
    items_stmt = (
        select(OrderItem)
        .where(
            (col(OrderItem.store_id).in_(store_ids)) |
            ((col(OrderItem.supplier_store_id).in_(store_ids)) & (OrderItem.fulfilled_by == "SUPPLIER"))
        )
        .order_by(OrderItem.order_id)
    )
    items_res = await db.exec(items_stmt)
    all_my_items = items_res.all()

    if not all_my_items:
        return []

    # 3. Get the corresponding orders
    order_ids = list({item.order_id for item in all_my_items})
    orders_stmt = (
        select(Order)
        .where(Order.id.in_(order_ids))
        .order_by(Order.created_at.desc())
    )
    orders_res = await db.exec(orders_stmt)
    orders = orders_res.all()

    # 4. Get customer infos
    customer_ids = list({o.customer_id for o in orders})
    customers_stmt = select(User).where(User.id.in_(customer_ids))
    customers_res = await db.exec(customers_stmt)
    customers_all = customers_res.all()
    customer_map = {c.id: c for c in customers_all}

    # 5. Fetch product return policies for store-orders too (B01 fix)
    store_product_ids = {item.product_id for item in all_my_items if item.product_id}
    store_product_returnable_map = {}
    if store_product_ids:
        from models import Product as ProductModel
        sp_stmt = select(ProductModel).where(ProductModel.id.in_(store_product_ids))
        sp_res = await db.exec(sp_stmt)
        for p in sp_res.all():
            v = p.is_returnable
            store_product_returnable_map[p.id] = v if v is not None else True

    # Charger le owner_id des boutiques pour permettre le contact vendeur
    unique_store_ids = {item.store_id for item in all_my_items if item.store_id}
    store_owner_map: dict[str, str] = {}
    if unique_store_ids:
        store_obj_res = await db.exec(select(Store).where(Store.id.in_(unique_store_ids)))
        for s in store_obj_res.all():
            store_owner_map[s.id] = s.owner_id

    # 6. Group items by order
    items_by_order: Dict[str, list] = {}
    for item in all_my_items:
        if item.order_id not in items_by_order:
            items_by_order[item.order_id] = []
        items_by_order[item.order_id].append({
            "id": item.id,
            "product_id": item.product_id,
            "store_id": item.store_id,
            "supplier_store_id": getattr(item, "supplier_store_id", None),
            "fulfilled_by": getattr(item, "fulfilled_by", "SELLER"),
            "product_title": item.product_title,
            "product_image": item.product_image,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "delivery_mode": (lambda v: v.value if hasattr(v, 'value') else (str(v).split('.')[-1] if v and '.' in str(v) else v))(getattr(item, "delivery_mode", None)),
            "delivery_status": (lambda v: v.value if hasattr(v, 'value') else (str(v).split('.')[-1] if v and '.' in str(v) else (v or "PENDING")))(item.delivery_status),
            "tracking_number": getattr(item, "tracking_number", None),
            "booking_date": item.booking_date.isoformat() if item.booking_date else None,
            "booking_start": item.booking_start.isoformat() if item.booking_start else None,
            "booking_end": item.booking_end.isoformat() if item.booking_end else None,
            "service_location_address": getattr(item, "service_location_address", None),
            # Return fields (B01 fix — needed for seller UI return management)
            "return_code": getattr(item, "return_code", None),
            "return_status": getattr(item, "return_status", None),
            "return_initiated_at": getattr(item, "return_initiated_at", None),
            "is_returnable": store_product_returnable_map.get(item.product_id, False),
            "store_owner_id": store_owner_map.get(item.store_id),
        })

    # 6. Build response
    response = []
    for order in orders:
        my_items = items_by_order.get(order.id, [])
        if not my_items:
            continue

        customer = customer_map.get(order.customer_id)
        response.append({
            "id": order.id,
            "order_number": order.order_number,
            "customer_id": order.customer_id,
            "customer_name": f"{customer.first_name} {customer.last_name}" if customer else "Client",
            "customer_email": customer.email if customer else None,
            "customer_phone": customer.phone if customer else None,
            "order_status": (lambda v: v.value if hasattr(v, 'value') else (str(v).split('.')[-1] if '.' in str(v) else str(v)))(order.order_status),
            "payment_status": (lambda v: v.value if hasattr(v, 'value') else (str(v).split('.')[-1] if v and '.' in str(v) else v))(getattr(order, "payment_status", None)),
            "payment_method": (lambda v: v.value if hasattr(v, 'value') else (str(v).split('.')[-1] if v and '.' in str(v) else v))(getattr(order, "payment_method", None)),
            "shipping_address": order.shipping_address,
            "shipping_info": getattr(order, "shipping_info", None) or {},
            "travel_fee": getattr(order, "travel_fee", 0) or 0,
            "notes": getattr(order, "notes", None),
            "created_at": order.created_at.isoformat() if order.created_at else None,
            "updated_at": order.updated_at.isoformat() if order.updated_at else None,
            "status_history": getattr(order, "status_history", []) or [],
            "total_amount": round(sum(i["unit_price"] * i["quantity"] for i in my_items), 2),
            # B05 fix: travel_fee and tax_amount guarded against None
            "travel_fee": float(getattr(order, "travel_fee", 0) or 0),
            "tax_amount": float(getattr(order, "tax_amount", 0) or 0),
            "items": my_items,
        })

    return response



class OrderItemStatusUpdate(BaseModel):
    status: str
    tracking_number: Optional[str] = None

class ItemRefusalBody(BaseModel):
    reason: Optional[str] = "Refusé par le vendeur"

@store_router.post("/{order_id}/dispatch-to-deliverer")
async def dispatch_order_to_deliverer(
    order_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """
    Le vendeur marque le colis comme prêt pour la collecte :
    - crée la mission dans TransporteurPro avec statut 'ready' (visible opérateur, pas encore livreurs)
    - passe les items en PREPARING (en attente du livreur)
    - L'opérateur doit ensuite assigner un livreur ou rendre la mission disponible
    - SHIPPED se déclenchera automatiquement quand le livreur récupère le colis (pickup_mission → webhook)
    """
    from services.transporteur_service import create_shipping_mission
    import json as _json

    # 1. Récupérer l'ordre + les stores du vendeur
    stores_stmt = select(Store).where(Store.owner_id == user_id)
    my_stores   = (await db.exec(stores_stmt)).all()
    my_store_ids = {s.id: s for s in my_stores}
    if not my_store_ids:
        raise HTTPException(status_code=403, detail="Aucune boutique associée")

    order_stmt = (
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
        .where(Order.id == order_id)
    )
    order = (await db.exec(order_stmt)).first()
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    # 2. Filtrer les articles appartenant au vendeur (exclu déjà en transit ou livré)
    store_items: dict[str, list] = {}
    for item in order.items:
        if item.store_id in my_store_ids and item.delivery_status not in (
            DeliveryStatus.PREPARING, DeliveryStatus.SHIPPED,
            DeliveryStatus.DELIVERED, DeliveryStatus.CANCELLED
        ):
            store_items.setdefault(item.store_id, []).append(item)

    if not store_items:
        raise HTTPException(status_code=400, detail="Aucun article à dispatcher pour cette commande")

    shipping_info = dict(order.shipping_info or {})
    results = []

    shipping_addr = order.shipping_address or {}
    coords        = shipping_addr.get("coordinates") or {}
    to_lat        = coords.get("lat")
    to_lng        = coords.get("lng") or coords.get("lon")
    recipient_name = (
        f"{shipping_addr.get('first_name', '')} {shipping_addr.get('last_name', '')}".strip()
        or shipping_addr.get("name", "Client")
    )
    to_address = (
        shipping_addr.get("address", "")
        + (f", {shipping_addr.get('city', '')}" if shipping_addr.get("city") else "")
    ).strip(", ") or "Adresse de livraison"

    for s_id, items in store_items.items():
        store = my_store_ids[s_id]
        store_info = dict(shipping_info.get(s_id) or {})
        mission_id = store_info.get("transporteur_mission_id")

        # Déterminer urgence
        urgency = "express" if any(
            (i.delivery_mode or "").upper() == "EXPRESS" for i in items
        ) else "normal"

        # Coordonnées boutique
        s_coords = store.coordinates or {}
        from_lat = s_coords.get("lat")
        from_lng = s_coords.get("lon") or s_coords.get("lng")

        # Distance approx si dispo
        distance_km = None
        if from_lat and from_lng and to_lat and to_lng:
            import math
            R = 6371
            phi1, phi2 = math.radians(from_lat), math.radians(to_lat)
            a = (math.sin((to_lat - from_lat) * math.pi / 360) ** 2
                 + math.cos(phi1) * math.cos(phi2)
                 * math.sin((to_lng - from_lng) * math.pi / 360) ** 2)
            distance_km = round(2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a)) * 1.3, 1)

        # Fee = travel_fee de la commande ou fallback 0
        fee = float(order.travel_fee or 0) or 150.0

        # Info produits enrichie (poids, prix unitaire, total)
        def _item_weight(it) -> float:
            prod = getattr(it, 'product', None)
            if not prod:
                return 0.0
            ds    = prod.delivery_settings or {}
            specs = prod.specifications or {}
            return float(ds.get('weight') or specs.get('weight_lb') or 0.0)

        product_items = []
        total_weight  = 0.0
        order_total   = 0.0
        for it in items:
            w_lb         = _item_weight(it)
            total_weight += w_lb * it.quantity
            order_total  += float(it.unit_price or 0) * it.quantity
            product_items.append({
                "name":       it.product_title,
                "quantity":   it.quantity,
                "unit_price": float(it.unit_price or 0),
                "weight_lb":  round(w_lb, 3),
            })

        product_info = {
            "items":           product_items,
            "order_total":     round(order_total, 2),
            "currency":        "HTG",
            "total_weight_lb": round(total_weight, 3),
        }
        notes = f"Commande #{order.order_number} — " + ", ".join(it.product_title for it in items)

        if not mission_id:
            # Créer la mission avec statut 'ready' — l'opérateur TransporteurPro
            # assignera le livreur ensuite (individual ou global "set-available")
            mission = await create_shipping_mission(
                order_ref=order.order_number,
                store_name=store.name,
                sender_name=store.name or "Boutique",
                from_address=store.address or store.name or "Adresse boutique",
                from_lat=from_lat,
                from_lng=from_lng,
                recipient_name=recipient_name,
                to_address=to_address,
                to_lat=to_lat,
                to_lng=to_lng,
                distance_km=distance_km,
                fee=fee,
                urgency=urgency,
                notes=notes,
                product_info=product_info,
                total_weight_lb=product_info.get("total_weight_lb"),
                initial_status="ready",   # ← PAS available, l'opérateur doit valider
            )
            if not mission:
                results.append({"store_id": s_id, "error": "Transporteur inaccessible"})
                continue
            mission_id = mission["id"]
            store_info["transporteur_mission_id"] = mission_id

        store_info["transporteur_status"] = "ready"
        shipping_info[s_id] = store_info

        # Marquer les items comme PREPARING (en attente du livreur)
        for it in items:
            it.delivery_status = DeliveryStatus.PREPARING
            db.add(it)

        results.append({"store_id": s_id, "mission_id": mission_id, "status": "ready"})

    # Sauvegarder shipping_info mis à jour
    from sqlalchemy.orm.attributes import flag_modified
    order.shipping_info = shipping_info
    flag_modified(order, "shipping_info")
    db.add(order)
    await db.commit()

    return {"order_id": order_id, "dispatched": results}


@store_router.post("/items/{item_id}/refuse")
async def refuse_order_item(
    item_id: str,
    body: ItemRefusalBody,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Vendeur refuse un article et déclenche un remboursement immédiat"""
    stmt = select(OrderItem).where(OrderItem.id == item_id)
    res = await db.exec(stmt)
    item = res.first()
    if not item:
        raise HTTPException(404, "Article introuvable")
        
    store_res = await db.get(Store, item.store_id)
    if not store_res or store_res.owner_id != user_id:
        raise HTTPException(403, "Non autorisé")
        
    if item.delivery_status in [DeliveryStatus.CANCELLED, DeliveryStatus.DELIVERED, DeliveryStatus.COMPLETED, DeliveryStatus.SHIPPED]:
        raise HTTPException(400, "Impossible d'annuler cet article dans son état actuel")
        
    order = await db.get(Order, item.order_id)
    if not order:
        raise HTTPException(404, "Commande introuvable")

    # Calcul du montant à rembourser pour l'article
    refund_amount = item.unit_price * item.quantity

    # Mise à jour de l'article
    item.delivery_status = DeliveryStatus.CANCELLED
    item.cancelled_at = datetime.now(timezone.utc)
    item.cancel_reason = body.reason
    db.add(item)
    
    # Mise à jour de la commande
    order.total_amount -= refund_amount
    db.add(order)
    
    # Vérifier si tous les articles sont annulés
    stmt_all = select(OrderItem).where(OrderItem.order_id == order.id)
    all_res = await db.exec(stmt_all)
    all_items = all_res.all()
    active_items = [i for i in all_items if i.delivery_status != DeliveryStatus.CANCELLED and i.id != item_id]
    
    if not active_items:
        order.order_status = OrderStatus.CANCELLED
        
    # Remboursement client de la valeur de l'article
    if refund_amount > 0:
        await refund_to_client(
            db, order, refund_amount,
            reason=WalletTransactionReason.PARTIAL_CANCEL,
            note=f"Article refusé par le vendeur : {body.reason}",
            released_by=user_id
        )
    
    await db.commit()
    return {
        "status": "cancelled", 
        "refund_amount": refund_amount, 
        "message": "Article refusé et remboursé"
    }

@store_router.put("/items/{item_id}/status")
async def update_item_status(
    item_id: str,
    status_update: OrderItemStatusUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Update the status of a specific order item (service or product)"""
    # 1. Get Item
    try:
        # 1. Get Item
        logger.debug(f"update_item_status: item_id={item_id}")
        stmt = select(OrderItem).where(OrderItem.id == item_id)
        result = await db.exec(stmt)
        item = result.first()
        
        if not item:
            logger.warning(f"Item {item_id} not found in DB")
            all_ids_res = await db.exec(select(OrderItem.id))
            all_ids = all_ids_res.all()
            logger.debug(f"Available item IDs: {all_ids[:5]}")
            # TRUNCATE list for simple display
            ids_str = ", ".join([str(i) for i in all_ids[:5]])
            if len(all_ids) > 5:
                ids_str += f", ... ({len(all_ids)} total)"
            
            raise HTTPException(status_code=404, detail=f"Item not found: {item_id}. Available: {ids_str}")

        # 2. Verify Ownership
        store = await db.get(Store, item.store_id)
        if not store or store.owner_id != user_id:
            raise HTTPException(status_code=403, detail="Not authorized")

        # 3. Valider la transition via la machine d'état
        current = str(item.delivery_status).split(".")[-1].upper()
        target  = str(status_update.status).split(".")[-1].upper()
        if current == target:
            raise HTTPException(status_code=400, detail=f"L'article est déjà en statut {current}")
        if not can_transition(current, target):
            raise HTTPException(
                status_code=400,
                detail=f"Transition impossible : {current} → {target}. "
                       f"Statuts suivants autorisés : {', '.join(sorted(DELIVERY_TRANSITIONS.get(current, set()))) or 'aucun (statut terminal)'}"
            )

        item.delivery_status = status_update.status
        if status_update.tracking_number:
             item.tracking_number = status_update.tracking_number
        db.add(item)

        # --- SHIPPING FEE RELEASE + MISSION TRANSPORTEUR : trigger on SHIPPED ---
        if status_update.status == DeliveryStatus.SHIPPED:
            order_for_fee = await db.get(Order, item.order_id)
            shipping_info = dict(order_for_fee.shipping_info or {}) if order_for_fee else {}

            # Frais de livraison
            shipping_fee = 0.0
            if shipping_info:
                sid = item.store_id
                si  = shipping_info
                if isinstance(si, dict):
                    if sid in si and isinstance(si[sid], dict):
                        shipping_fee = float(si[sid].get("price", 0.0))
                    elif "price" in si:
                        shipping_fee = float(si.get("price", 0.0))
            try:
                await release_shipping_fee_for_item(db, item, shipping_fee, released_by=user_id)
            except Exception as fee_err:
                logger.warning(f"[warn] Could not release shipping fee: {fee_err}")

            # Créer mission Sure More uniquement si le mode de livraison le requiert.
            # STORE_DELIVERY et PICKUP = vendeur livre lui-même → pas de mission transporteur.
            _seller_modes = {"STORE_DELIVERY", "PICKUP", "SELLER", "STORE_STANDARD", "STORE_FREE_ZONE"}
            _needs_transport = (item.delivery_mode or "").upper() not in _seller_modes

            if order_for_fee and _needs_transport:
                store_info = dict(shipping_info.get(item.store_id) or {})
                if not store_info.get("transporteur_mission_id"):
                    try:
                        from services.transporteur_service import create_shipping_mission
                        import math as _math

                        store_obj    = await db.get(Store, item.store_id)
                        ship_addr    = order_for_fee.shipping_address or {}
                        coords       = ship_addr.get("coordinates") or {}
                        to_lat       = coords.get("lat")
                        to_lng       = coords.get("lng") or coords.get("lon")
                        from_lat = from_lng = None
                        distance_km  = None
                        if store_obj and store_obj.coordinates:
                            sc = store_obj.coordinates
                            from_lat = sc.get("lat")
                            from_lng = sc.get("lon") or sc.get("lng")
                            if from_lat and from_lng and to_lat and to_lng:
                                phi1, phi2 = _math.radians(from_lat), _math.radians(to_lat)
                                a = (_math.sin((to_lat - from_lat) * _math.pi / 360) ** 2
                                     + _math.cos(phi1) * _math.cos(phi2)
                                     * _math.sin((to_lng - from_lng) * _math.pi / 360) ** 2)
                                distance_km = round(2 * 6371 * _math.atan2(_math.sqrt(a), _math.sqrt(1 - a)) * 1.3, 1)

                        recipient = (
                            f"{ship_addr.get('first_name', '')} {ship_addr.get('last_name', '')}".strip()
                            or ship_addr.get("name", "Client")
                        )
                        to_address = (
                            ship_addr.get("address", "")
                            + (f", {ship_addr.get('city', '')}" if ship_addr.get("city") else "")
                        ).strip(", ") or "Adresse de livraison"

                        urgency = "express" if (item.delivery_mode or "").upper() == "EXPRESS" else "normal"
                        fee     = float(order_for_fee.travel_fee or 0) or 150.0

                        mission = await create_shipping_mission(
                            order_ref      = order_for_fee.order_number,
                            store_name     = store_obj.name if store_obj else None,
                            sender_name    = store_obj.name if store_obj else "Boutique",
                            from_address   = (store_obj.address or store_obj.name or "Adresse boutique") if store_obj else "Boutique",
                            from_lat       = from_lat,
                            from_lng       = from_lng,
                            recipient_name = recipient,
                            to_address     = to_address,
                            to_lat         = to_lat,
                            to_lng         = to_lng,
                            distance_km    = distance_km,
                            fee            = fee,
                            urgency        = urgency,
                            notes          = f"Commande #{order_for_fee.order_number} — {item.product_title}",
                            product_info   = {
                                "items": [{
                                    "name":       item.product_title,
                                    "quantity":   item.quantity,
                                    "unit_price": float(item.unit_price or 0),
                                    "weight_lb":  float(
                                        (getattr(item, 'product', None) and
                                         ((item.product.delivery_settings or {}).get('weight') or
                                          (item.product.specifications or {}).get('weight_lb') or 0))
                                        or 0
                                    ),
                                }],
                                "order_total":     float(item.unit_price or 0) * item.quantity,
                                "currency":        "HTG",
                                "total_weight_lb": float(
                                    (getattr(item, 'product', None) and
                                     ((item.product.delivery_settings or {}).get('weight') or
                                      (item.product.specifications or {}).get('weight_lb') or 0))
                                    or 0
                                ) * item.quantity,
                            },
                            total_weight_lb = float(
                                (getattr(item, 'product', None) and
                                 ((item.product.delivery_settings or {}).get('weight') or
                                  (item.product.specifications or {}).get('weight_lb') or 0))
                                or 0
                            ) * item.quantity,
                            initial_status = "ready",
                        )
                        if mission:
                            store_info["transporteur_mission_id"] = mission["id"]
                            store_info["transporteur_status"]     = mission.get("status", "ready")
                            shipping_info[item.store_id]          = store_info
                            order_for_fee.shipping_info           = shipping_info
                            db.add(order_for_fee)
                    except Exception as mission_err:
                        logger.warning(f"[warn] Mission transporteur non creee: {mission_err}")
        
        # 4. Check if we should update global Order status
        # If all items are DELIVERED or COMPLETED, update Order to COMPLETED/DELIVERED
        stmt = select(OrderItem).where(OrderItem.order_id == item.order_id)
        all_items_res = await db.exec(stmt)
        all_items = all_items_res.all()
        
        active_items = [
            i for i in all_items 
            if i.delivery_status not in [DeliveryStatus.CANCELLED, "CANCELLED", "REFUNDED"]
        ]
        
        if active_items:
            all_done = all(i.delivery_status in [DeliveryStatus.DELIVERED, OrderStatus.COMPLETED, "COMPLETED", "DELIVERED", "DELIVERY_CONFIRMED"] for i in active_items)
        else:
            all_done = False # Handled by cancel logic
        
        if all_done:
            order = await db.get(Order, item.order_id)
            if order and order.order_status not in [OrderStatus.COMPLETED, OrderStatus.DELIVERED]:
                order.order_status = OrderStatus.DELIVERED
                # Business Rule: 7-day return window + 3-day buffer = 10 days
                order.tacit_validation_at = datetime.now(timezone.utc) + timedelta(days=10)
                db.add(order)

        await db.commit()
        return {"message": "Status updated", "new_status": item.delivery_status}

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.error(f"update_item_status error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")


# =================== LIFECYCLE ENDPOINTS ===================

class SatisfiedRequest(BaseModel):
    order_id: str

@router.post("/{order_id}/satisfied")
async def mark_satisfied(
    order_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Buyer confirms satisfaction → escrow released immediately to seller."""
    stmt = select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    result = await db.exec(stmt)
    order = result.first()
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")
    if order.customer_id != user_id:
        raise HTTPException(status_code=403, detail="Non autorisé")
    if order.order_status not in [OrderStatus.DELIVERED]:
        raise HTTPException(status_code=400, detail="La commande doit d'abord être livrée")

    res = await release_sale_funds_to_seller(db, order, released_by=user_id)
    order.order_status = OrderStatus.SATISFIED
    order.satisfied_at = datetime.now(timezone.utc)
    db.add(order)
    await db.commit()
    return {"status": "ok", "message": "Fonds libérés au vendeur", "detail": res}


class ReturnRequestBody(BaseModel):
    reason: str
    description: str
    item_ids: Optional[List[str]] = None  # None = toute la commande
    evidence_images: Optional[List[str]] = []

@router.post("/{order_id}/return-request")
async def request_return(
    order_id: str,
    body: ReturnRequestBody,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Client soumet une demande de retour avec preuves photos."""
    order = await db.get(Order, order_id)
    if not order or order.customer_id != user_id:
        raise HTTPException(status_code=404, detail="Commande introuvable")
    if order.order_status not in [OrderStatus.DELIVERED, OrderStatus.SATISFIED]:
        raise HTTPException(status_code=400, detail="Retour impossible sur ce statut")

    # Create dispute record
    dispute = Dispute(
        order_id=order_id,
        user_id=user_id,
        store_id=order.items[0].store_id if order.items else "",
        status="OPEN",
        reason=body.reason,
        description=body.description,
        return_evidence=body.evidence_images or [],
        evidence_images=body.evidence_images or [],
    )
    db.add(dispute)
    order.order_status = OrderStatus.RETURN_REQUESTED
    db.add(order)

    # Notify seller
    stmt = select(Store).where(Store.id == dispute.store_id)
    res_s = await db.exec(stmt)
    store = res_s.first()
    if store:
        notif = Notification(
            user_id=store.owner_id,
            notification_type="RETURN_REQUESTED",
            title="Demande de retour",
            message=f"Le client a soumis une demande de retour pour la commande #{order.order_number}.",
        )
        db.add(notif)

    await db.commit()
    return {"status": "return_requested", "dispute_id": dispute.id}


class CancelItemsBody(BaseModel):
    item_ids: List[str]
    reason: Optional[str] = "Annulation par le client"

@router.post("/{order_id}/cancel-items")
async def cancel_items(
    order_id: str,
    body: CancelItemsBody,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Partial cancellation: client picks which items to cancel."""
    stmt = select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    res = await db.exec(stmt)
    order = res.first()
    if not order or order.customer_id != user_id:
        raise HTTPException(status_code=404, detail="Commande introuvable")
    if order.order_status not in [OrderStatus.PENDING, OrderStatus.PAID, OrderStatus.CONFIRMED]:
        raise HTTPException(status_code=400, detail="Annulation impossible: commande déjà en cours de livraison")

    refund_total = 0.0
    now = datetime.now(timezone.utc)
    cancelled_count = 0

    for item in order.items:
        if item.id in body.item_ids:
            item.cancelled_at = now
            item.cancel_reason = body.reason
            item.delivery_status = DeliveryStatus.CANCELLED
            db.add(item)
            refund_total += item.unit_price * item.quantity
            cancelled_count += 1

    if cancelled_count == 0:
        raise HTTPException(status_code=400, detail="Aucun article valide trouvé dans la liste")

    # Check if all items cancelled → cancel full order
    active_items = [i for i in order.items if i.id not in body.item_ids and i.delivery_status != DeliveryStatus.CANCELLED]
    if not active_items:
        order.order_status = OrderStatus.CANCELLED
    
    order.total_amount -= refund_total
    db.add(order)

    # Refund partial amount to client wallet
    if refund_total > 0:
        await refund_to_client(
            db, order, refund_total,
            reason=WalletTransactionReason.PARTIAL_CANCEL,
            note=f"Annulation partielle ({cancelled_count} article(s)) — commande #{order.order_number}",
            released_by=user_id
        )

    await db.commit()
    return {
        "status": "cancelled",
        "items_cancelled": cancelled_count,
        "refund_amount": round(refund_total, 2),
        "order_status": order.order_status
    }


# =================== SELLER RETURN MANAGEMENT (store_router) ===================

@store_router.get("", response_model=List[OrderResponse])
async def get_seller_orders(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Retrieve all orders containing items from any store owned by the current user"""
    try:
        stores_stmt = select(Store).where(Store.owner_id == user_id)
        stores_res = await db.exec(stores_stmt)
        store_objs = stores_res.all()
        store_ids = [s.id for s in store_objs]
        
        if not store_ids:
            return []
            
        # 2. Get orders that have items from these stores
        stmt = (
            select(Order)
            .distinct()
            .join(OrderItem)
            .options(
                selectinload(Order.items)
                .selectinload(OrderItem.product)
                .selectinload(Product.store)
            )
            .where(OrderItem.store_id.in_(store_ids))
            .order_by(Order.created_at.desc())
        )
        result = await db.exec(stmt)
        orders = result.all()
        
        # 3. Filter items for security and UX (seller only sees their items)
        response = []
        for order in orders:
            # Defensive check
            actual_order = order[0] if isinstance(order, tuple) else order
            filtered_items = [
                (i[0] if isinstance(i, tuple) else i) 
                for i in (actual_order.items if hasattr(actual_order, "items") else [])
                if (i[0].store_id if isinstance(i, tuple) else i.store_id) in store_ids
            ]
            if filtered_items:
                # We can't easily modify the object's relationship list because of SQLModel/SA state
                # So we return a list of dicts or the objects if we don't mind extra items.
                # But for consistency with get_store_orders, let's return objects or formatted response.
                # For now, let's just return the orders but ensure they are scalars.
                response.append(actual_order)
        
        return response
    except Exception as e:
        import logging
        logging.getLogger("orders").error(f"Error fetching seller orders: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class ReturnDecisionBody(BaseModel):
    refund_amount: float
    note: Optional[str] = None

@store_router.post("/returns/{order_id}/accept")
async def seller_accept_return(
    order_id: str,
    body: ReturnDecisionBody,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Vendeur accepte le retour → remboursement immédiat au client sur son wallet."""
    stmt = select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    res = await db.exec(stmt)
    order = res.first()
    if not order:
        raise HTTPException(404, "Commande introuvable")

    # Verify seller owns one of the items in this order
    sellers_stores = await db.exec(select(Store).where(Store.owner_id == user_id))
    my_store_ids = {s.id for s in sellers_stores.all()}
    if not any(i.store_id in my_store_ids for i in order.items):
        raise HTTPException(403, "Non autorisé")

    if order.order_status != OrderStatus.RETURN_REQUESTED:
        raise HTTPException(400, "Aucune demande de retour en attente")

    # Refund client
    await refund_to_client(
        db, order, body.refund_amount,
        note=body.note or f"Retour accepté par le vendeur — commande #{order.order_number}",
        released_by=user_id,
    )
    order.order_status = OrderStatus.REFUNDED
    db.add(order)

    # Close open dispute if any
    disp_res = await db.exec(select(Dispute).where(Dispute.order_id == order_id, Dispute.status == "OPEN"))
    disp = disp_res.first()
    if disp:
        disp.status = "RESOLVED"
        disp.admin_verdict = "REFUND_CLIENT"
        disp.resolved_at = datetime.now(timezone.utc)
        db.add(disp)

    # Notify client
    notif = Notification(
        user_id=order.customer_id,
        notification_type="RETURN_ACCEPTED",
        title="Retour accepté",
        message=f"Votre retour a été accepté. {body.refund_amount:.2f} HTG remboursé sur votre wallet.",
    )
    db.add(notif)
    await db.commit()
    return {"status": "refunded", "refund_amount": body.refund_amount}


class ReturnRejectBody(BaseModel):
    reason: str

@store_router.post("/returns/{order_id}/reject")
async def seller_reject_return(
    order_id: str,
    body: ReturnRejectBody,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Vendeur refuse le retour → litige ouvert, fonds bloqués jusqu'à décision admin."""
    stmt = select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    res = await db.exec(stmt)
    order = res.first()
    if not order:
        raise HTTPException(404, "Commande introuvable")

    sellers_stores = await db.exec(select(Store).where(Store.owner_id == user_id))
    my_store_ids = {s.id for s in sellers_stores.all()}
    if not any(i.store_id in my_store_ids for i in order.items):
        raise HTTPException(403, "Non autorisé")

    if order.order_status != OrderStatus.RETURN_REQUESTED:
        raise HTTPException(400, "Aucune demande de retour en attente")

    order.order_status = OrderStatus.DISPUTE
    db.add(order)

    # Escalate existing dispute or create new one
    disp_res = await db.exec(select(Dispute).where(Dispute.order_id == order_id, Dispute.status == "OPEN"))
    disp = disp_res.first()
    if disp:
        disp.status = "INVESTIGATION"
        disp.description += f"\n[Vendeur] Refus: {body.reason}"
        db.add(disp)
    else:
        # Edge case: no dispute record yet
        new_disp = Dispute(
            order_id=order_id,
            user_id=order.customer_id,
            store_id=next((i.store_id for i in order.items if i.store_id in my_store_ids), ""),
            status="INVESTIGATION",
            reason="RETURN_REJECTED",
            description=f"Vendeur a refusé le retour. Raison: {body.reason}",
        )
        db.add(new_disp)

    # Notify client AND generate admin alert
    notif_client = Notification(
        user_id=order.customer_id,
        notification_type="RETURN_REJECTED",
        title="Retour refusé",
        message=f"Votre demande de retour a été refusée. Un litige a été ouvert.",
    )
    db.add(notif_client)

    await db.commit()
    return {"status": "dispute_opened", "message": "Litige ouvert. L'admin sera notifié."}


@store_router.get("/{order_id}/label")
async def get_order_label(
    order_id: str,
    store_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """
    Génère un bon de livraison PDF pour une commande spécifique d'une boutique.
    """
    # 1. Verify store ownership
    store = await db.get(Store, store_id)
    if not store or store.owner_id != user_id:
        raise HTTPException(status_code=403, detail="Non autorisé")
        
    # 2. Get Order
    stmt = (
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
        .where(Order.id == order_id)
    )
    res = await db.exec(stmt)
    order = res.first()
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    # 3. Filter items for this store
    items = [i for i in order.items if i.store_id == store_id]
    if not items:
        raise HTTPException(status_code=404, detail="Aucun article lié à votre boutique")

    # 4. Calculate total weight
    total_weight_lb = 0.0
    for item in items:
        p = item.product
        if p:
            ds = p.delivery_settings or {}
            specs = p.specifications or {}
            w = ds.get('weight') or specs.get('weight_lb', 0.5)
            total_weight_lb += float(w or 0.5) * item.quantity
        else:
            total_weight_lb += 0.5 * item.quantity

    # Mission ID + tracking code pour le QR et la saisie manuelle
    store_shipping = (order.shipping_info or {}).get(store_id, {})
    mission_id    = store_shipping.get('transporteur_mission_id')
    tracking_code = store_shipping.get('tracking_code')

    # 5. Generate PDF
    try:
        pdf_content = bytes(PDFService.generate_delivery_label(
            order, store, items,
            total_weight_lb=total_weight_lb,
            mission_id=mission_id,
            tracking_code=tracking_code,
        ))
    except Exception as e:
        logger.error(f"PDF generation error: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur génération PDF: {str(e)}")
    
    return Response(
        content=pdf_content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"inline; filename=Bon_Livraison_{order.order_number}.pdf"
        }
    )
