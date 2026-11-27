
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, col, or_, and_
from sqlalchemy.orm import selectinload
from typing import List, Optional

from database import get_session
from models import Product, ProductType, ProductStatus, Store, StoreType, StoreStatus
from schemas import ProductResponse
from auth import get_current_user_id

router = APIRouter(prefix="/supplier", tags=["supplier"])

@router.get("/products", response_model=List[ProductResponse])
async def get_supplier_catalog(
    category_id: Optional[str] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_session)
):
    """
    Get catalog of products available for dropshipping (Wholesale).
    """
    try:
        # Query for Active Wholesale Products from Supplier Stores
        # We enforce ProductType.WHOLESALE. 
        # Optionally we could also enforce StoreType.SUPPLIER, but usually wholesale implies supplier.
        
        # Query for Active Wholesale Products OR Physical Products from Supplier Stores
        query = select(Product).join(Store).options(selectinload(Product.store)).where(
            Product.status == ProductStatus.ACTIVE,
            Store.status == StoreStatus.ACTIVE,
            or_(
                Product.product_type == ProductType.WHOLESALE,
                and_(Product.product_type == ProductType.PHYSICAL, Store.store_type == StoreType.SUPPLIER)
            )
        )

        if category_id:
            query = query.where(Product.category_id == category_id)
        
        if search:
            query = query.where(col(Product.title).ilike(f"%{search}%"))
            
        # Order by newest
        query = query.order_by(Product.created_at.desc())

        query = query.offset(skip).limit(limit)
        
        result = await db.exec(query)
        products = result.all()
        
        return products
    except Exception as e:
        print(f"Error fetching supplier catalog: {e}")
        raise HTTPException(status_code=500, detail=str(e))
