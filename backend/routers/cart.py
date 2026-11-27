from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from sqlalchemy.orm import selectinload
from typing import List

from database import get_session
from models import Cart, CartItem, Product, ProductStatus
from schemas import CartResponse, CartItemCreate, CartItemUpdate
from auth import get_current_user_id

router = APIRouter(
    prefix="/cart",
    tags=["cart"],
    responses={404: {"description": "Not found"}},
)

async def get_or_create_cart(user_id: str, db: AsyncSession) -> Cart:
    # Try to find existing cart
    result = await db.exec(
        select(Cart)
        .options(selectinload(Cart.items).selectinload(CartItem.product).selectinload(Product.store))
        .where(Cart.user_id == user_id)
    )
    cart = result.first()
    
    if not cart:
        # Create new cart
        cart = Cart(user_id=user_id)
        db.add(cart)
        await db.commit()
        
        # Re-fetch with relationships loaded
        result = await db.exec(
            select(Cart)
            .options(selectinload(Cart.items).selectinload(CartItem.product).selectinload(Product.store))
            .where(Cart.id == cart.id)
        )
        cart = result.first()
        
    return cart

@router.get("", response_model=CartResponse)
async def get_cart(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    cart = await get_or_create_cart(user_id, db)
    return cart

@router.post("/items", response_model=CartResponse)
async def add_item_to_cart(
    item_data: CartItemCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    cart = await get_or_create_cart(user_id, db)
    
    # Check if product exists and load store relation
    stmt = select(Product).options(selectinload(Product.store)).where(Product.id == item_data.product_id)
    result = await db.exec(stmt)
    product = result.first()
    
    if not product or product.status != ProductStatus.ACTIVE:
        raise HTTPException(status_code=404, detail="Produit non trouvé ou indisponible")
        
    # Check if item already exists in cart (same product + variants)
    # We need to compare dictionaries for variants
    existing_item = None
    if cart.items:
        for item in cart.items:
            if item.product_id == item_data.product_id:
                # Flexible variant comparison (None vs empty dict, etc)
                v1 = item.variants or {}
                v2 = item_data.variants or {}
                
                # Use string comparison for JSON/Dicts to be consistent or deep compare
                if v1 == v2:
                    # Also check booking date if present
                    if item.booking_date == item_data.booking_date:
                        existing_item = item
                        break
    
    # Calculate final quantity to check MOQ
    final_quantity = item_data.quantity
    if existing_item:
        final_quantity += existing_item.quantity
        
    is_supplier = product.store and product.store.store_type and product.store.store_type.value.upper() == 'SUPPLIER'
    moq = 1 if (product.is_resell or not is_supplier) else (product.min_wholesale_quantity or 1)
    if final_quantity < moq:
        raise HTTPException(status_code=400, detail=f"La quantité minimale requise pour ce produit est de {moq} unités.")

    if final_quantity > product.stock_quantity:
        if existing_item and existing_item.quantity > 0:
            raise HTTPException(status_code=400, detail=f"Vous avez déjà {existing_item.quantity} unité(s) dans votre panier. Le total demandé ({final_quantity}) dépasse le stock disponible ({product.stock_quantity}).")
        else:
            raise HTTPException(status_code=400, detail=f"La quantité demandée ({final_quantity}) dépasse le stock disponible ({product.stock_quantity}).")

    if existing_item:
        existing_item.quantity = final_quantity
        db.add(existing_item)
    else:
        new_item = CartItem(
            cart_id=cart.id,
            product_id=item_data.product_id,
            quantity=final_quantity,
            variants=item_data.variants,
            booking_date=item_data.booking_date
        )
        db.add(new_item)
        
    await db.commit()
    await db.refresh(cart)
    
    # Re-fetch to ensure relationships are loaded for response
    return await get_or_create_cart(user_id, db)

@router.put("/items/{item_id}", response_model=CartResponse)
async def update_cart_item(
    item_id: str,
    update_data: CartItemUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    cart = await get_or_create_cart(user_id, db)
    
    # Find item
    item = await db.get(CartItem, item_id)
    if not item or item.cart_id != cart.id:
        raise HTTPException(status_code=404, detail="Article non trouvé dans le panier")
        
    stmt = select(Product).options(selectinload(Product.store)).where(Product.id == item.product_id)
    result = await db.exec(stmt)
    product = result.first()
    
    if not product:
        raise HTTPException(status_code=404, detail="Produit non trouvé")
        
    if update_data.quantity <= 0:
        await db.delete(item)
    else:
        is_supplier = product.store and product.store.store_type and product.store.store_type.value.upper() == 'SUPPLIER'
        moq = 1 if (product.is_resell or not is_supplier) else (product.min_wholesale_quantity or 1)
        if update_data.quantity < moq:
            raise HTTPException(status_code=400, detail=f"La quantité minimale requise pour ce produit est de {moq} unités.")
            
        if update_data.quantity > product.stock_quantity:
            raise HTTPException(status_code=400, detail=f"La quantité demandée ({update_data.quantity}) dépasse le stock disponible ({product.stock_quantity}).")
            
        item.quantity = update_data.quantity
        db.add(item)
        
    await db.commit()
    return await get_or_create_cart(user_id, db)

@router.delete("/items/{item_id}", response_model=CartResponse)
async def remove_cart_item(
    item_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    cart = await get_or_create_cart(user_id, db)
    
    item = await db.get(CartItem, item_id)
    if item and item.cart_id == cart.id:
        await db.delete(item)
        await db.commit()
        
    return await get_or_create_cart(user_id, db)

@router.delete("", response_model=CartResponse)
async def clear_cart(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    cart = await get_or_create_cart(user_id, db)
    
    # Delete all items
    if cart.items:
        for item in cart.items:
            await db.delete(item)
        
    await db.commit()
    await db.refresh(cart)
    return cart
