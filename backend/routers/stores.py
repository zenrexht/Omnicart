from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, col
from sqlalchemy.orm import selectinload
from typing import List, Optional

from database import get_session
from models import Store, User, RoleType, StoreStatus, StoreType, StoreCategory, Product, ProductStatus, ProductType, Order, OrderItem, ShopSubscription
from schemas import StoreCreate, StoreUpdate, StoreResponse, DashboardStatsDetailed, ProductCreate, ProductResponse, StoreStatusUpdate
from auth import get_current_user_id
from mailing.sender import send_email_background
from mailing.templates import EmailTemplates
import re
import uuid
import traceback
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/stores", tags=["stores"])

def create_slug(text: str) -> str:
    slug = text.lower().strip()
    slug = re.sub(r'[àáâãäå]', 'a', slug)
    slug = re.sub(r'[èéêë]', 'e', slug)
    slug = re.sub(r'[ìíîï]', 'i', slug)
    slug = re.sub(r'[òóôõö]', 'o', slug)
    slug = re.sub(r'[ùúûü]', 'u', slug)
    slug = re.sub(r'[ç]', 'c', slug)
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    slug = re.sub(r'[\s_-]+', '-', slug)
    slug = slug.strip('-')
    return slug

@router.post("")
async def create_store(
    data: StoreCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    try:
        user = await db.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
            
        # Validation logic & Role assignment
        store_role_map = {
            StoreType.SELLER: RoleType.SELLER,
            StoreType.SUPPLIER: RoleType.SUPPLIER,
            StoreType.ARTISAN: RoleType.ARTISAN
        }
        
        # Convert schema string to Model Enum
        try:
            st_enum = StoreType(data.store_type)
            sc_enum = StoreCategory(data.store_category)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Invalid type/category: {e}")

        required_role = store_role_map.get(st_enum)
        
        # Check if role exists in list of dicts
        current_roles = [r["role_type"] for r in user.roles] if user.roles else []
        if required_role and required_role not in current_roles:
             new_role = {"role_type": required_role, "status": "active"}
             # Re-assign list to trigger change detection if simple append fails
             if user.roles is None: user.roles = []
             user.roles = list(user.roles) + [new_role]
             db.add(user) 

        # Slug generation
        base_slug = create_slug(data.name)
        slug = base_slug
        counter = 1
        while True:
            statement = select(Store).where(Store.slug == slug)
            existing = (await db.exec(statement)).first()
            if not existing:
                break
            slug = f"{base_slug}-{counter}"
            counter += 1
            
        store = Store(
            owner_id=user_id,
            store_type=st_enum,
            store_category=sc_enum,
            name=data.name,
            slug=slug,
            description=data.description,
            logo_url=data.logo_url,
            banner_url=data.banner_url,
            status=StoreStatus.PENDING_APPROVAL,
            address=data.address,
            city=data.city,
            region=data.region,
            country_code=data.country_code,
            zip_code=data.zip_code,
            address_details=data.address_details,
            phone=data.phone,
            # Pydantic models to dict if not None - FIXED: They are already dicts in Schema
            social_links=data.social_links, 
            coordinates=data.coordinates,
            legal_docs_url=data.legal_docs_url,
            proposed_categories=data.proposed_categories,
            is_paid=False,
            service_config=data.service_config
        )
        
        db.add(store)
        await db.commit()
        await db.refresh(store)
        return store

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating store: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

@router.get("/my-stores", response_model=List[StoreResponse])
async def get_my_stores(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Retrieve all stores owned by the current user"""
    try:
        statement = select(Store).where(Store.owner_id == user_id)
        result = await db.exec(statement)
        return result.all()
    except Exception as e:
        logger.error(f"Error fetching my stores: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/check-slug")
async def check_slug_availability(
    slug: str,
    db: AsyncSession = Depends(get_session)
):
    """Check if a slug is available"""
    try:
        statement = select(Store).where(Store.slug == slug)
        result = await db.exec(statement)
        existing = result.first()
        return {"available": existing is None}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{store_id}/stats", response_model=DashboardStatsDetailed)
async def get_store_stats(
    store_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Get detailed stats for a store dashboard"""
    try:
        store = await db.get(Store, store_id)
        if not store:
            # Try by slug if ID not found? No, stats usually uses ID.
            # But let's support slug just in case
            statement = select(Store).where(Store.slug == store_id)
            result = await db.exec(statement)
            store = result.first()
            
        if not store:
            raise HTTPException(status_code=404, detail="Store not found")
            
        # Verify ownership
        if store.owner_id != user_id:
             # Check if admin
            user = await db.get(User, user_id)
            is_admin = False
            if user and user.roles:
                for r in user.roles:
                    if r.get("role_type") == RoleType.ADMIN:
                        is_admin = True
                        break
            if not is_admin:
                raise HTTPException(status_code=403, detail="Not authorized")

        # Mock stats for now or calculate from Orders if Order model linked?
        # The schema expects detailed stats.
        # Let's perform some basic aggregation if Order model allows, else return defaults.
        
        # Count products
        statement_products = select(Product).where(Product.store_id == store.id)
        products = (await db.exec(statement_products)).all()
        total_products = len(products)
        
        # Count orders (if Order model has store_id or via items)
        # Order model usually linked to User (buyer). Items linked to Product -> Store.
        # Let's check OrderItem tables?
        # For now, return basic structure to satisfy frontend.
        
        
        # Map to DashboardStatsDetailed
        # store.stats is a JSON field, might have different keys or be empty
        stats_json = store.stats or {}
        
        return {
            "total_orders": stats_json.get("total_orders", 0),
            "pending_orders": stats_json.get("pending_orders", 0),
            "total_products": total_products,
            "wallet_balance": stats_json.get("wallet_balance", 0.0),
            
            "gross_sales": stats_json.get("total_sales", 0.0), # Map total_sales to gross_sales
            "discounts_total": stats_json.get("discounts", 0.0),
        }
    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{store_id}/pay")
async def pay_store_activation(
    store_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Simulate store activation payment"""
    try:
        store = await db.get(Store, store_id)
        if not store:
            raise HTTPException(status_code=404, detail="Store not found")
        
        if store.owner_id != user_id:
             raise HTTPException(status_code=403, detail="Not authorized")

        if store.is_paid and store.status != StoreStatus.REJECTED:
             return {"message": "Store already paid", "status": store.status}

        # Simulate Mock Payment Logic
        store.is_paid = True
        
        # If explicitly rejected, we might reset to pending? 
        # For now, let's say if DRAFT or REJECTED -> PENDING
        if store.status in [StoreStatus.DRAFT, StoreStatus.REJECTED]:
             store.status = StoreStatus.PENDING_APPROVAL
        
        db.add(store)
        await db.commit()
        await db.refresh(store)
        
        return {"message": "Payment successful", "status": store.status, "is_paid": True}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Payment Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{store_id}/products", response_model=ProductResponse)
async def create_store_product(
    store_id: str,
    data: ProductCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Create a product or service for a store"""
    try:
        store = await db.get(Store, store_id)
        if not store:
            raise HTTPException(status_code=404, detail="Store not found")
            
        if store.owner_id != user_id:
             # Check admin
            user = await db.get(User, user_id)
            is_admin = False
            if user and user.roles:
                for r in user.roles:
                    if r.get("role_type") == RoleType.ADMIN:
                        is_admin = True
                        break
            if not is_admin:
                raise HTTPException(status_code=403, detail="Not authorized")

        # Handle slug
        if not data.slug:
            base_slug = create_slug(data.title)
            slug = base_slug
            counter = 1
            while True:
                statement = select(Product).where(Product.slug == slug)
                existing = (await db.exec(statement)).first()
                if not existing:
                    break
                slug = f"{base_slug}-{counter}"
                counter += 1
            data.slug = slug
        else:
            # Check unique slug provided
            statement = select(Product).where(Product.slug == data.slug)
            existing = (await db.exec(statement)).first()
            if existing:
                raise HTTPException(status_code=400, detail="Slug already exists")

        # Handle service details mapping
        service_duration = data.service_duration
        buffer_time = data.buffer_time_minutes
        price_km = data.price_per_km
        free_radius = data.free_zone_radius
        location_type = data.service_location_type
        
        if data.service_details:
             details = data.service_details
             if not service_duration: service_duration = details.get("duration")
             if not buffer_time: buffer_time = details.get("buffer")
             if not price_km: price_km = details.get("price_per_km")
             if not free_radius: free_radius = details.get("free_zone_radius")
             
             # Map home_service boolean
             if "home_service" in details:
                 if details.get("home_service"):
                     location_type = "HOME" 
                 else:
                     location_type = "STORE"

        # Vérification palier d'abonnement AVANT la création (FREE = 1 produit ACTIVE max)
        _subscription_reminder = None
        from sqlalchemy import func as sa_func
        sub_res = await db.exec(
            select(ShopSubscription).where(ShopSubscription.shop_id == store_id)
        )
        sub = sub_res.first()
        if sub and sub.status in ("free", "expired"):
            count_res = await db.exec(
                select(sa_func.count(Product.id))
                .where(Product.store_id == store_id)
                .where(Product.status == ProductStatus.ACTIVE)
            )
            if count_res.one() >= 1:
                _subscription_reminder = "free_tier_exceeded"

        # Vérification KYC avant publication
        _kyc_reminder = None
        if store.status not in (StoreStatus.ACTIVE,):
            _kyc_reminder = "kyc_pending"

        _initial_status = ProductStatus.DRAFT if _subscription_reminder else ProductStatus.ACTIVE

        product = Product(
            store_id=store_id,
            title=data.title,
            slug=data.slug,
            description=data.description,
            price=data.price,
            product_type=data.product_type,
            stock_quantity=data.stock_quantity,
            images=data.images or [],

            # Service fields
            service_duration=service_duration,
            buffer_time_minutes=buffer_time,
            price_per_km=price_km or 0,
            free_zone_radius=free_radius or 0,
            service_location_type=location_type,
            parallel_slots=data.parallel_slots,
            is_hourly=data.is_hourly,

            # Other fields
            category_id=data.category_id,
            status=_initial_status,
            specifications=data.specifications,

            # Variant & Resell fields
            has_variants=data.has_variants,
            variants=data.variants or [],
            is_resell=data.is_resell,
            original_product_id=data.original_product_id,
            supplier_store_id=data.supplier_store_id,
            return_policy_days=data.return_policy_days,
            condition=data.condition,
            allowed_delivery_types=data.allowed_delivery_types or [],
        )

        # Check for duplicate resale
        if data.is_resell and data.original_product_id:
            existing_resell = await db.exec(
                select(Product).where(
                    Product.store_id == store_id,
                    Product.original_product_id == data.original_product_id
                )
            )
            if existing_resell.first():
                 raise HTTPException(status_code=400, detail="Vous revendez déjà ce produit.")
        
        db.add(product)
        await db.commit()
        await db.refresh(product)

        # Construire la réponse avec rappels éventuels
        product.store = store
        resp = ProductResponse.model_validate(product)
        # Attacher les rappels comme métadonnées supplémentaires
        resp_dict = resp.model_dump()
        if _subscription_reminder:
            resp_dict["_reminder"] = "subscription"
            resp_dict["_reminder_message"] = (
                "Produit enregistré en brouillon. Souscrivez un abonnement annuel (5 000 HTG) "
                "pour publier plus d'un produit."
            )
        elif _kyc_reminder:
            resp_dict["_reminder"] = "kyc"
            resp_dict["_reminder_message"] = (
                "Votre boutique n'est pas encore active. Complétez votre vérification d'identité (KYC) "
                "pour publier vos produits."
            )
        return resp_dict

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating product: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{store_id}/services", response_model=List[ProductResponse])
async def get_store_services(
    store_id: str,
    db: AsyncSession = Depends(get_session)
):
    """Get all services for a store"""
    try:
        # Resolve store first (ID or Slug)
        # Note: In Postgres, comparing strict UUID col with random string might fail.
        # But assuming store_id is either Valid UUID or Slug string.
        
        store = None
        # Try ID if it looks like UUID (basic heuristic or try/except)
        # Or just try-catch the query
        try:
            statement_store = select(Store).where(Store.id == store_id)
            result = await db.exec(statement_store)
            store = result.first()
        except:
            pass # might be invalid UUID syntax for DB, proceed to slug

        if not store:
            statement_slug = select(Store).where(Store.slug == store_id)
            result = await db.exec(statement_slug)
            store = result.first()
            
        if not store:
            raise HTTPException(status_code=404, detail="Store not found")

        # Fetch products of type SERVICE
        statement = select(Product).where(
            Product.store_id == store.id,
            Product.product_type == ProductType.SERVICE
        )
        result = await db.exec(statement)
        products = result.all()
        
        # Manually attach store to prevent lazy load during serialization
        for p in products:
            p.store = store
            
        return products
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching store services: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{store_id}/appointments")
async def get_store_appointments(
    store_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Get appointments for a store (Artisan)"""
    try:
         # Resolve store
        store = None
        try:
            statement_store = select(Store).where(Store.id == store_id)
            result = await db.exec(statement_store)
            store = result.first()
        except:
            pass 
        
        if not store:
            statement_slug = select(Store).where(Store.slug == store_id)
            result = await db.exec(statement_slug)
            store = result.first()
            
        if not store:
            raise HTTPException(status_code=404, detail="Store not found")
            
        # Verify ownership
        if store.owner_id != user_id:
            # Check admin
            user = await db.get(User, user_id)
            is_admin = False
            if user and user.roles:
                for r in user.roles:
                    if r.get("role_type") == RoleType.ADMIN:
                        is_admin = True
                        break
            if not is_admin:
                raise HTTPException(status_code=403, detail="Not authorized")

        # Join OrderItem -> Order -> User (Customer) -> Product
        # Filter by store_id and ProductType.SERVICE
        statement = (
            select(
                OrderItem,
                Order,
                User,
                Product
            )
            .join(Order, OrderItem.order_id == Order.id)
            .join(User, Order.customer_id == User.id)
            .join(Product, OrderItem.product_id == Product.id)
            .where(OrderItem.store_id == store.id)
            .where(Product.product_type == ProductType.SERVICE)
            .order_by(OrderItem.booking_start.desc())
        )
        
        results = await db.exec(statement)
        appointments = []
        
        for item, order, customer, product in results.all():
            appointments.append({
                "id": item.id,
                "itemId": item.id,
                "orderNumber": order.order_number,
                "status": item.delivery_status, # Use item status for service progress
                "serviceName": product.title,
                "serviceImage": product.images[0] if product.images else None,
                "booking_date": item.booking_date,
                "booking_start": item.booking_start,
                "booking_end": item.booking_end,
                "service_location": item.service_location_address or "En boutique",
                "price": item.unit_price,
                "travel_fee": order.travel_fee, # This might be per order, not per item. Approximate.
                "payment_method": order.payment_method,
                "payment_status": order.payment_status,
                "customer": {
                    "first_name": customer.first_name,
                    "last_name": customer.last_name,
                    "email": customer.email,
                    "phone": customer.phone,
                    "avatar_url": customer.avatar_url
                }
            })
            
        return appointments

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching appointments: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("", response_model=List[StoreResponse])
async def get_stores(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_session)
):
    """Retrieve a list of all stores"""
    try:
        statement = select(Store).offset(skip).limit(limit)
        result = await db.exec(statement)
        return result.all()
    except Exception as e:
        logger.error(f"Error fetching stores: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.patch("/{store_id}", response_model=StoreResponse)
async def update_store(
    store_id: str,
    data: StoreUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Update store details"""
    try:
        store = await db.get(Store, store_id)
        if not store:
            raise HTTPException(status_code=404, detail="Store not found")
        
        if store.owner_id != user_id:
             # Check if admin
            user = await db.get(User, user_id)
            is_admin = False
            if user and user.roles:
                for r in user.roles:
                    if r.get("role_type") == RoleType.ADMIN:
                        is_admin = True
                        break
            if not is_admin:
                raise HTTPException(status_code=403, detail="Not authorized")

        if data.name and data.name != store.name:
             # Update slug if name changes
             store.slug = create_slug(data.name)

        store_data = data.model_dump(exclude_unset=True) if hasattr(data, "model_dump") else data.dict(exclude_unset=True)
        print("======== RECEIVED UPDATE DATA ========")
        print(store_data)
        print("======================================")
        
        from sqlalchemy.orm.attributes import flag_modified
        
        for key, value in store_data.items():
            setattr(store, key, value)
            if isinstance(value, (dict, list)):
                flag_modified(store, key)
            
        db.add(store)
        await db.commit()
        await db.refresh(store)
        return store
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating store: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{store_id}")
async def delete_store(
    store_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Delete a store"""
    try:
        store = await db.get(Store, store_id)
        if not store:
            raise HTTPException(status_code=404, detail="Store not found")
            
        if store.owner_id != user_id:
             raise HTTPException(status_code=403, detail="Not authorized")

        await db.delete(store)
        await db.commit()
        return {"message": "Store deleted"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting store: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{slug_or_id}", response_model=StoreResponse)
async def get_store_by_slug_or_id(
    slug_or_id: str,
    db: AsyncSession = Depends(get_session)
):
    """Retrieve a specific store by its slug or ID"""
    try:
        # Try finding by ID first if it looks like a valid UUID?
        # Or just try both in one query? 
        # Simpler: Try by Slug first (standard), if not found, try by ID.
        # Actually, UUIDs are distinctive.
        
        # Strategy: Search by slug first (fast index). If not found, check if it matches ID format or just search by ID.
        # Let's try OR condition if possible, or two queries. 
        # Two queries is safer to avoid DB errors if slug column is strict string and ID is UUID type (though in SQLite/SQLModel usually both are strings).
        
        # 1. Search by Slug
        statement = select(Store).where(Store.slug == slug_or_id)
        result = await db.exec(statement)
        store = result.first()
        
        # 2. If not found, search by ID
        if not store:
            statement_id = select(Store).where(Store.id == slug_or_id)
            result_id = await db.exec(statement_id)
            store = result_id.first()

        if not store:
            raise HTTPException(status_code=404, detail="Store not found")
        return store
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching store: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.patch("/{store_id}/status", response_model=StoreResponse)
async def update_store_status(
    store_id: str,
    data: StoreStatusUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Update store status (Admin only)"""
    try:
        store = await db.get(Store, store_id)
        if not store:
            raise HTTPException(status_code=404, detail="Store not found")
            
        # Check if admin
        user = await db.get(User, user_id)
        is_admin = False
        if user and user.roles:
            for r in user.roles:
                if r.get("role_type", "").lower() == "admin":
                    is_admin = True
                    break

        if not is_admin:
            raise HTTPException(status_code=403, detail="Not authorized")

        new_status = StoreStatus(data.status)

        # Handle Rejection & Refund Logic
        if new_status == StoreStatus.REJECTED:
             if data.rejection_reason:
                 store.rejection_reason = data.rejection_reason

             if store.is_paid:
                 # Refund the activation fee to owner's wallet
                 refund_amount = 2500.0
                 owner = await db.get(User, store.owner_id)
                 if owner:
                     owner.wallet_balance += refund_amount
                     db.add(owner)

                 # Reset paid status so they must pay again for re-review
                 store.is_paid = False

        store.status = new_status
        db.add(store)
        await db.commit()
        await db.refresh(store)

        # Send suspension email to store owner
        if new_status == StoreStatus.SUSPENDED:
            owner = await db.get(User, store.owner_id)
            if owner and owner.email:
                html = EmailTemplates.get_store_suspended(
                    owner_name=f"{owner.first_name} {owner.last_name}".strip() or owner.email,
                    store_name=store.name,
                    reason=data.rejection_reason or "Violation des conditions d'utilisation."
                )
                send_email_background(owner.email, f"Votre boutique « {store.name} » a été suspendue", html)

        return store
    except HTTPException:
        raise
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid status")
    except Exception as e:
        logger.error(f"Error updating store status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{store_id}/vacation", response_model=StoreResponse)
async def toggle_vacation_mode(
    store_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """Permet au vendeur d'activer/désactiver le mode vacances (ACTIVE ↔ VACATION).
    Un store SUSPENDU par l'admin ne peut pas être réactivé ici."""
    store = await db.get(Store, store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Boutique introuvable")
    if store.owner_id != user_id:
        raise HTTPException(status_code=403, detail="Non autorisé")

    if store.status == StoreStatus.SUSPENDED:
        raise HTTPException(
            status_code=403,
            detail="Votre boutique a été suspendue par l'administration. Contactez le support."
        )
    if store.status not in (StoreStatus.ACTIVE, StoreStatus.VACATION):
        raise HTTPException(
            status_code=400,
            detail="Le mode vacances n'est disponible que pour les boutiques actives."
        )

    store.status = StoreStatus.VACATION if store.status == StoreStatus.ACTIVE else StoreStatus.ACTIVE
    db.add(store)
    await db.commit()
    await db.refresh(store)
    return store


@router.post("/{store_id}/republish/{product_id}", response_model=ProductResponse)
async def republish_product(
    store_id: str,
    product_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """
    Republish (Dropship) a product from a Supplier to your own Store.
    """
    try:
        # 1. Target Store (Your store)
        store = await db.get(Store, store_id)
        if not store:
            raise HTTPException(status_code=404, detail="Store not found")
        
        if store.owner_id != user_id:
             # Basic Admin check omitted for brevity, stick to owner
             raise HTTPException(status_code=403, detail="Not authorized")

        # 2. Original Product
        original = await db.get(Product, product_id)
        if not original:
            raise HTTPException(status_code=404, detail="Product not found")

        # 3. Check Eligibility (Must be a Supplier Store product?)
        # For now, simplistic check: if it has wholesale_price, it's resalable
        # or check original.store.store_type == SUPPLIER
        
        if not original.product_type == ProductType.WHOLESALE and not original.wholesale_price:
             # Allow if Store Type is SUPPLIER specifically
             original_store = await db.get(Store, original.store_id)
             if not original_store or original_store.store_type != StoreType.SUPPLIER:
                 # Just warn or pass? "Dropshipping" usually implies supplier agreement.
                 # Let's allow it for now if logic in ProductPage allows button to show.
                 pass

        # 4. Check if already republished
        stmt = select(Product).where(
            Product.store_id == store.id,
            Product.original_product_id == original.id
        )
        existing = await db.exec(stmt)
        if existing.first():
            raise HTTPException(status_code=400, detail="Product already in your store")

        # 5. Create Clone
        # Slug gen
        base_slug = create_slug(original.title)
        slug = f"{base_slug}-{store.name.lower().replace(' ', '-')}" # unique per store? No, global unique.
        slug = re.sub(r'[^a-z0-9-]', '', slug)
        
        # Ensure unique slug
        counter = 1
        final_slug = slug
        while True:
            try:
                s = select(Product).where(Product.slug == final_slug)
                if not (await db.exec(s)).first():
                    break
            except:
                pass # Slug verify fail safe
            final_slug = f"{slug}-{counter}"
            counter += 1

        new_product = Product(
            store_id=store.id,
            title=original.title,
            slug=final_slug,
            description=original.description,
            price=original.price, # Default to MSRP
            cost_price=original.wholesale_price or original.price, # IMPORTANT for margin
            product_type=original.product_type,
            images=original.images,
            is_resell=True,
            original_product_id=original.id,
            supplier_store_id=original.store_id,
            status=ProductStatus.ACTIVE,
            category_id=original.category_id,
            specifications=original.specifications,
            delivery_settings=original.delivery_settings,
            stock_quantity=original.stock_quantity # Virtual stock sync
        )
        
        db.add(new_product)
        await db.commit()
        await db.refresh(new_product)
        new_product.store = store
        return new_product

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error republishing: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

