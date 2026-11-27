from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel.ext.asyncio.session import AsyncSession
from typing import List, Optional

from database import get_session
from models import Product, Store, Category, ProductStatus, StoreStatus, ProductType, OrderItem, Order, OrderStatus, Notification, ProductReport
from schemas import ProductCreate, ProductUpdate, ProductResponse, StoreResponse, CategoryResponse, ServiceAvailabilityCreate
from sqlmodel import select, col
from sqlalchemy.orm import selectinload
from sqlalchemy.orm.attributes import flag_modified
from auth import get_current_user_id
import re
import uuid
import logging
from delivery_logic import calculate_carrier_rates, calculate_distance

# Setup logging
logger = logging.getLogger(__name__)

def calculate_product_dynamic_info(p: Product, user_lat: Optional[float] = None, user_lon: Optional[float] = None) -> ProductResponse:
    # 1. Rating Logic
    avg_rating = 0.0
    reviews_list = p.reviews if isinstance(p.reviews, list) else ([p.reviews] if p.reviews else [])
    total_revs = len(reviews_list)
    if total_revs > 0:
        avg_rating = sum(r.rating for r in reviews_list) / total_revs
        
    p_resp = ProductResponse.model_validate(p)
    p_resp.average_rating = avg_rating
    p_resp.total_reviews = total_revs
    
    # 2. Shipping Logic
    # The delivery_type returned MUST match what was saved in delivery_settings.type
    shipping_cost = 0.0
    delivery_type = "STORE_STANDARD"  # safe default
    
    if p.delivery_settings:
        # Read exactly what the seller saved
        dtype = p.delivery_settings.get("type", "STORE_STANDARD")
        weight = float(p.delivery_settings.get("weight", 0.0))
        fixed_price = float(p.delivery_settings.get("price", 0.0))
        
        delivery_type = dtype  # Always pass back the real type
        
        if dtype == "moresure_free":
            # MoreSure handles shipping, cost to buyer = 0
            shipping_cost = 0.0
            
        elif dtype == "moresure_client":
            # MoreSure handles shipping but buyer pays — use fixed price set by seller
            # (real rate will be calculated at checkout when address is known)
            shipping_cost = fixed_price if fixed_price > 0 else 0.0
            
        elif dtype == "store_free":
            # Seller offers free delivery themselves
            shipping_cost = 0.0
            
        elif dtype in ["CARRIER_PAID", "CARRIER_MARKETING"]:
            # Carrier integration (not active yet)
            shipping_cost = 0.0
            
        else:
            # STORE_STANDARD: seller-managed, distance/weight based pricing
            price_per_lb = 0.0
            price_per_km = 0.0
            free_radius = 0.0
            
            if p.store and p.store.delivery_criteria:
                price_per_km = float(p.store.delivery_criteria.get("price_per_km", 0.0))
                price_per_lb = float(p.store.delivery_criteria.get("price_per_lb", 0.0))
                free_radius = float(p.store.delivery_criteria.get("free_delivery_radius", 0.0))
            
            # Weight fee
            base_shipping_cost = weight * price_per_lb
            
            # Distance fee (only when user location is known)
            distance_fee_calculated = False
            if user_lat is not None and user_lon is not None and p.store and p.store.coordinates:
                store_lat = p.store.coordinates.get("lat")
                store_lon = p.store.coordinates.get("lng") or p.store.coordinates.get("lon")
                if store_lat and store_lon:
                    dist = calculate_distance(user_lat, user_lon, float(store_lat), float(store_lon))
                    if dist > free_radius:
                        chargeable_dist = dist - free_radius
                        base_shipping_cost += (chargeable_dist * price_per_km)
                    distance_fee_calculated = True
            
            # If we need distance but don't have it, cost is unknown (None)
            if price_per_km > 0 and not distance_fee_calculated:
                shipping_cost = None
            else:
                shipping_cost = base_shipping_cost
            
            # If seller set a fixed price and no distance calc is available, use that
            if (shipping_cost is None or shipping_cost == 0.0) and fixed_price > 0:
                shipping_cost = fixed_price
            
            # Check for free delivery threshold (subtotal based)
            # In catalog view, we check if the product ITSELF exceeds the threshold
            if p.store and p.store.delivery_criteria and shipping_cost is not None:
                threshold = float(p.store.delivery_criteria.get("free_delivery_threshold", 0.0))
                if threshold > 0 and float(p.price) >= threshold:
                    shipping_cost = 0.0

    p_resp.estimated_shipping_cost = shipping_cost
    p_resp.shipping_type = delivery_type   # real type, not always "STORE_STANDARD"
    p_resp.effective_price = float(p.price) + (shipping_cost if shipping_cost is not None else 0.0)
    
    return p_resp

router = APIRouter(
    prefix="/products",
    tags=["products"],
    responses={404: {"description": "Not found"}},
    redirect_slashes=False, # Allow both with and without slash to prevent 307 redirects that break CORS
)

# Also ensure get_products accepts both by using empty string
@router.get("", response_model=List[ProductResponse])
async def get_products_alias(
    category_id: Optional[str] = None,
    category_slug: Optional[str] = None,
    store_id: Optional[str] = None,
    search: Optional[str] = None,
    featured: Optional[bool] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user_lat: Optional[float] = None,
    user_lon: Optional[float] = None,
    db: AsyncSession = Depends(get_session)
):
    return await get_products(
        category_id=category_id,
        category_slug=category_slug,
        store_id=store_id,
        search=search,
        featured=featured,
        min_price=min_price,
        max_price=max_price,
        limit=limit,
        offset=offset,
        user_lat=user_lat,
        user_lon=user_lon,
        db=db
    )

def create_slug(text: str) -> str:
    slug = text.lower().strip()
    # Simple ASCII replacement for common French accents
    for char, repl in [('à','a'), ('á','a'), ('â','a'), ('ã','a'), ('ä','a'), ('å','a'),
                       ('è','e'), ('é','e'), ('ê','e'), ('ë','e'),
                       ('ì','i'), ('í','i'), ('î','i'), ('ï','i'),
                       ('ò','o'), ('ó','o'), ('ô','o'), ('õ','o'), ('ö','o'),
                       ('ù','u'), ('ú','u'), ('û','u'), ('ü','u'),
                       ('ç','c')]:
        slug = slug.replace(char, repl)
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    slug = re.sub(r'[\s_-]+', '-', slug)
    slug = slug.strip('-')
    return slug

@router.get("/", response_model=List[ProductResponse])
async def get_products(
    category_id: Optional[str] = None,
    category_slug: Optional[str] = None,
    store_id: Optional[str] = None,
    search: Optional[str] = None,
    featured: Optional[bool] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user_lat: Optional[float] = None,
    user_lon: Optional[float] = None,
    db: AsyncSession = Depends(get_session)
):
    query = select(Product).join(Store, Product.store_id == Store.id)

    # Filtering Logic matching server.py
    if not store_id:
        query = query.where(
            Product.status == ProductStatus.ACTIVE,
            Store.status == StoreStatus.ACTIVE,  # VACATION / SUSPENDED / DRAFT → exclus
        )
        
    if category_slug and not category_id:
        cat_result = await db.exec(select(Category).where(Category.slug == category_slug))
        cat = cat_result.first()
        if cat:
            category_id = cat.id
        else:
             return []
             
    if category_id:
        query = query.where(Product.category_id == category_id)
    if store_id:
        query = query.where(Product.store_id == store_id)
    if featured:
        query = query.where(Product.is_featured == True)
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)
    if search:
        # SQLModel contains/ilike logic
        query = query.where(col(Product.title).ilike(f"%{search}%") | col(Product.description).ilike(f"%{search}%"))
        
    # Eager load relationships to prevent MissingGreenlet error
    query = query.options(
        selectinload(Product.store),
        selectinload(Product.category),
        selectinload(Product.reviews)
    )
        
    query = query.order_by(Product.created_at.desc()).offset(offset).limit(limit)
    
    result = await db.exec(query)
    products = result.all()
    
    final_products = []
    for p in products:
         if not p.store:
             continue
             
         if not store_id:
             # Relaxed logic: Show if Store is ACTIVE. Payment/Sub is optional for visibility.
             is_active = p.store.status == StoreStatus.ACTIVE
             if not is_active:
                 continue
         
         p_resp = calculate_product_dynamic_info(p, user_lat, user_lon)
         final_products.append(p_resp)

         
    return final_products

@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: str, 
    user_lat: Optional[float] = None,
    user_lon: Optional[float] = None,
    db: AsyncSession = Depends(get_session)
):
    query = select(Product).options(
        selectinload(Product.store),
        selectinload(Product.category),
        selectinload(Product.reviews)
    ).where(Product.id == product_id)
    
    result = await db.exec(query)
    product = result.first()

    if not product:
        raise HTTPException(status_code=404, detail="Produit non trouvé")

    if not product.store or product.store.status not in (StoreStatus.ACTIVE,):
        raise HTTPException(status_code=404, detail="Produit non disponible")

    return calculate_product_dynamic_info(product, user_lat, user_lon)


@router.post("/{product_id}/availability", response_model=List[dict])
async def update_product_availability(
    product_id: str,
    availability: List[ServiceAvailabilityCreate],
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Produit non trouvé")
        
    store = await db.get(Store, product.store_id)
    if not store or store.owner_id != user_id:
        raise HTTPException(status_code=403, detail="Non autorisé")
        
    # Logic to save availability in specifications['availability']
    if not product.specifications:
        product.specifications = {}
        
    # Cast Pydantic models to dict
    avail_data = [a.model_dump() for a in availability]
    
    # Update specifications. We need to clone it to trigger SQLModel update detection sometimes
    specs = dict(product.specifications)
    specs['availability'] = avail_data
    product.specifications = specs
    
    db.add(product)
    await db.commit()
    
    return avail_data

@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: str,
    data: ProductUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    try:
        logger.info(f"UPDATE PRODUCT {product_id} by {user_id}")
        logger.info(f"Payload: {data.model_dump()}")
        
        # Use selectinload to avoid MissingGreenlet error on response model validation
        query = select(Product).options(
            selectinload(Product.store),
            selectinload(Product.category)
        ).where(Product.id == product_id)
        
        result = await db.exec(query)
        product = result.first()
        
        if not product:
            logger.error("Product not found")
            raise HTTPException(status_code=404, detail="Produit non trouvé")
            
        # Store is already loaded
        store = product.store
        if not store or store.owner_id != user_id:
            logger.error(f"Unauthorized: Store owner {store.owner_id if store else 'None'} != User {user_id}")
            raise HTTPException(status_code=403, detail="Non autorisé")
            
        update_data = data.model_dump(exclude_unset=True)
        
        # Variant Logic: Smart Merge
        if 'variants' in update_data:
            has_variants = update_data.get('has_variants', product.has_variants)
            incoming_variants = update_data['variants']
            
            if has_variants:
                existing_variants = list(product.variants) if product.variants else []
                
                # Map existing by ID for quick lookup
                existing_map = {v.get('id'): v for v in existing_variants if v.get('id')}
                
                merged_variants = []
                for incoming in incoming_variants:
                    vid = incoming.get('id')
                    if vid and vid in existing_map:
                        # Update existing variant with new fields
                        existing = existing_map[vid]
                        for k, v in incoming.items():
                            # Directly overwrite including 'attributes' to allow renaming keys/values
                            existing[k] = v
                        merged_variants.append(existing)
                    else:
                        # New variant or no ID
                        merged_variants.append(incoming)
                
                product.variants = merged_variants
                # Re-calculate total stock from merged variants
                total_stock = 0
                for v in merged_variants:
                    try:
                        total_stock += int(v.get('stock', 0) or 0)
                    except (ValueError, TypeError):
                        pass
                product.stock_quantity = total_stock
                
                flag_modified(product, "variants")
                
                # Clean up update_data to avoid redundant attribute assignments
                if 'stock_quantity' in update_data: del update_data['stock_quantity']
            else:
                product.variants = incoming_variants
                flag_modified(product, "variants")
                
            del update_data['variants']
            
        for key, value in update_data.items():
            setattr(product, key, value)
            
        db.add(product)
        
        # --- RESALE SYNC: Update -> Draft ---
        # If this product is resold by others, set their copies to DRAFT
        # This forces resellers to review changes
        reseller_products_result = await db.exec(
            select(Product).where(Product.original_product_id == product_id)
        )
        reseller_products = reseller_products_result.all()
        
        for rp in reseller_products:
            rp.status = ProductStatus.DRAFT
            db.add(rp)
            
            # Load reseller store owner for notification
            reseller_store = await db.get(Store, rp.store_id)
            if reseller_store:
                notif = Notification(
                    user_id=reseller_store.owner_id,
                    notification_type="PRODUCT_UPDATE",
                    title="Produit mis à jour",
                    message=f"Le produit '{product.title}' a été mis à jour par le fournisseur. Votre annonce a été passée en BROUILLON pour révision."
                )
                db.add(notif)
            
        await db.commit()
        await db.refresh(product)
        
        p_resp = ProductResponse.model_validate(product)
        p_resp.store = StoreResponse.model_validate(store)
        return p_resp
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating product: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{product_id}", status_code=204)
async def delete_product(
    product_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    logger.info(f"DELETE PRODUCT ATTEMPT: {product_id} by user {user_id}")
    # 1. Ownership check
    prod_res = await db.exec(select(Product).where(Product.id == product_id))
    product = prod_res.first()
    if not product:
        logger.warning(f"Product not found: {product_id}")
        raise HTTPException(status_code=404, detail="Produit non trouvé")
        
    store_res = await db.exec(select(Store).where(Store.id == product.store_id))
    store = store_res.first()
    if not store or store.owner_id != user_id:
        logger.warning(f"Unauthorized deletion attempt: Store {product.store_id} not owned by {user_id}")
        raise HTTPException(status_code=403, detail="Non autorisé")

    # 2. Get all product IDs (Original + Resale)
    # FIX: Use .scalars().all() to get List[str] instead of List[Row]
    resale_res = await db.exec(select(Product.id).where(Product.original_product_id == product_id))
    resale_ids = resale_res.all()
    all_pids = [product_id] + list(resale_ids)
    
    logger.info(f"Checking {len(all_pids)} related products for active orders: {all_pids}")

    # 3. Check active orders using RAW SQL to bypass any model magic
    from sqlmodel import text
    for pid in all_pids:
        sql = text("""
            SELECT 1 FROM order_items 
            JOIN orders ON order_items.order_id = orders.id 
            WHERE order_items.product_id = :pid 
            AND orders.order_status NOT IN ('SHIPPED', 'DELIVERED', 'COMPLETED', 'CANCELLED', 'REFUNDED', 'RETURN_REQUESTED', 'DISPUTE_RESOLVED')
            LIMIT 1
        """)
        check = await db.execute(sql, {"pid": str(pid)})
        if check.first():
            logger.warning(f"Blocked deletion: Product {pid} has active orders")
            raise HTTPException(
                status_code=400, 
                detail="Impossible de supprimer. Commandes en cours."
            )

    # 4. Success -> Archive
    product.status = ProductStatus.ARCHIVED
    db.add(product)
    
    # Also archive resale copies
    for rid in resale_ids:
        # Load full product to update status and get store info
        rp_res = await db.exec(select(Product).options(selectinload(Product.store)).where(Product.id == rid))
        rp = rp_res.first()
        if rp:
            logger.info(f"Archiving resale copy: {rid}")
            rp.status = ProductStatus.ARCHIVED
            db.add(rp)
            
            if rp.store:
                notif = Notification(
                    user_id=rp.store.owner_id,
                    notification_type="PRODUCT_ARCHIVED",
                    title="Produit retiré",
                    message=f"Le produit '{product.title}' a été retiré de la vente par le fournisseur. Votre annonce a été archivée."
                )
                db.add(notif)
            
    await db.commit()
    logger.info(f"PRODUCT ARCHIVED SUCCESSFULLY: {product_id}")
    return None


@router.get("/{product_id}/slots")
async def get_product_slots(
    product_id: str,
    date: str = Query(..., description="Date in YYYY-MM-DD format"),
    db: AsyncSession = Depends(get_session)
):
    """
    Calculate time slots for a specific product on a specific date.
    Returns a list of slot objects with availability status.
    """
    try:
        from datetime import datetime, timedelta, date as date_obj
        
        # 1. Fetch Product
        product = await db.get(Product, product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Produit non trouvé")
            
        if product.product_type != ProductType.SERVICE:
             return []

        # Check Vacation Mode
        store = await db.get(Store, product.store_id)
        if store and store.service_config and store.service_config.get("vacation_mode"):
             return []

        # 2. Parse Date
        try:
            target_date = datetime.strptime(date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Format de date invalide. Utilisez YYYY-MM-DD")
            
        # 3. Get Availability Schedule
        if not product.specifications:
            return []
            
        availability = product.specifications.get('availability', [])
        if not availability:
            return []
            
        day_idx = target_date.weekday()
        day_schedule = next((a for a in availability if a.get('day_of_week') == day_idx and a.get('is_available')), None)
        
        if not day_schedule:
            return []
            
        start_str = day_schedule.get('start_time')
        end_str = day_schedule.get('end_time')
        if not start_str or not end_str:
            return []
            
        # 4. Generate All Theoretical Slots
        duration = product.service_duration or 60
        buffer = product.buffer_time_minutes or 0
        
        all_slots = []
        current_time = datetime.strptime(start_str, "%H:%M")
        end_time = datetime.strptime(end_str, "%H:%M")
        
        while current_time + timedelta(minutes=duration) <= end_time:
            all_slots.append(current_time.strftime("%H:%M"))
            current_time += timedelta(minutes=duration + buffer)
            
        # 5. Fetch Existing Bookings
        day_start = datetime.combine(target_date, datetime.min.time())
        day_end = datetime.combine(target_date, datetime.max.time())
        
        from models import OrderItem, Order, OrderStatus
        
        stmt = (
            select(OrderItem)
            .join(Order)
            .where(
                OrderItem.product_id == product_id,
                OrderItem.booking_date >= day_start,
                OrderItem.booking_date <= day_end,
                Order.order_status != OrderStatus.CANCELLED
            )
        )
        result = await db.exec(stmt)
        existing_items = result.all()
        
        # 6. Build response with availability info
        capacity = product.parallel_slots or 1
        slots_response = []
        
        for slot_time in all_slots:
            # Parse this slot's time and create datetime range
            slot_hour, slot_minute = map(int, slot_time.split(':'))
            slot_start = datetime.combine(target_date, datetime.min.time().replace(hour=slot_hour, minute=slot_minute))
            slot_end = slot_start + timedelta(minutes=duration)
            
            # Count overlapping bookings (A overlaps B if: A.start < B.end AND A.end > B.start)
            count = 0
            for item in existing_items:
                # Handle two cases:
                # 1. New bookings with booking_start and booking_end
                # 2. Legacy bookings with only booking_date
                
                if item.booking_start and item.booking_end:
                    # Case 1: Full datetime range - check for temporal overlap
                    if item.booking_start < slot_end and item.booking_end > slot_start:
                        count += 1
                elif item.booking_date:
                    # Case 2: Only booking_date - extract time and compare
                    booking_time = item.booking_date.strftime("%H:%M")
                    if booking_time == slot_time:
                        count += 1
            
            remaining = capacity - count
            
            slots_response.append({
                "time": slot_time,
                "available": remaining > 0,
                "total_capacity": capacity,
                "remaining_capacity": remaining
            })
            
        return slots_response
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(tb)
        raise HTTPException(status_code=500, detail=f"Error getting slots: {str(e)} ;; {tb}")


# ── Signalement produit interdit (Flux 13.6) ──────────────────────────────────

from pydantic import BaseModel as _BaseModel

class ProductReportRequest(_BaseModel):
    reason: str      # prohibited_product | counterfeit | fraud | other
    description: Optional[str] = None


@router.post("/{product_id}/report")
async def report_product(
    product_id: str,
    data: ProductReportRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Signale un produit interdit. Un utilisateur ne peut signaler le même produit qu'une seule fois."""
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Produit introuvable")

    VALID_REASONS = ("prohibited_product", "counterfeit", "fraud", "other")
    if data.reason not in VALID_REASONS:
        raise HTTPException(status_code=400, detail=f"reason doit être l'un de : {', '.join(VALID_REASONS)}")

    # Empêcher les doublons
    existing = await db.exec(
        select(ProductReport)
        .where(ProductReport.product_id == product_id)
        .where(ProductReport.reporter_id == user_id)
        .where(ProductReport.status == "pending")
    )
    if existing.first():
        raise HTTPException(status_code=400, detail="Vous avez déjà signalé ce produit.")

    report = ProductReport(
        product_id=product_id,
        reporter_id=user_id,
        reason=data.reason,
        description=data.description,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return {"reported": True, "report_id": report.id}
