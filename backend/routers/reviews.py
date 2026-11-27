from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, col, func
from typing import List, Optional
from datetime import datetime, timezone
import logging

from database import get_session
from models import Review, Product, Order, OrderItem, User
from auth import get_current_user_id
from pydantic import BaseModel, Field
from sanitize import sanitize_short as _san

router = APIRouter(prefix="/reviews", tags=["reviews"])
logger = logging.getLogger(__name__)

# ==================== SCHEMAS ====================

class ReviewCreate(BaseModel):
    product_id: str
    order_id: str
    rating: int = Field(..., ge=1, le=5, description="Rating from 1 to 5")
    comment: str = Field(..., min_length=2, max_length=1000)

class ReviewResponse(BaseModel):
    id: str
    product_id: str
    order_id: str
    user_id: str
    user_name: Optional[str]
    rating: int
    comment: str
    created_at: datetime

    class Config:
        from_attributes = True


# ==================== ENDPOINTS ====================

@router.post("", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(
    review_data: ReviewCreate,
    session: AsyncSession = Depends(get_session),
    user_id: str = Depends(get_current_user_id)
):
    """
    Create a new review for a product.
    Only customers who have purchased the product can leave a review.
    """
    # 0. Get User
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # 1. Verify that the order exists
    order = await session.get(Order, review_data.order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # 2. Verify order ownership
    if order.customer_id != user_id:
        raise HTTPException(status_code=403, detail="You can only review items from your own orders")
    
    # 3. Verify product is in order
    stmt = select(OrderItem).where(
        OrderItem.order_id == review_data.order_id,
        OrderItem.product_id == review_data.product_id
    )
    result = await session.exec(stmt)
    order_item = result.first()
    
    if not order_item:
        raise HTTPException(status_code=404, detail="Product not found in this order")
        
    # 4. Check if already reviewed
    stmt = select(Review).where(
        Review.order_id == review_data.order_id,
        Review.product_id == review_data.product_id,
        Review.user_id == user_id
    )
    result = await session.exec(stmt)
    existing = result.first()
    
    if existing:
        raise HTTPException(status_code=400, detail="You already reviewed this product for this order")

    # 5. Create Review
    new_review = Review(
        product_id=review_data.product_id,
        order_id=review_data.order_id,
        user_id=user_id,
        user_name=f"{user.first_name} {user.last_name}",
        rating=review_data.rating,
        comment=_san(review_data.comment, "comment"),
        created_at=datetime.now(timezone.utc)
    )
    
    session.add(new_review)
    await session.commit()
    await session.refresh(new_review)
    
    return new_review

@router.get("/product/{product_id}", response_model=List[ReviewResponse])
async def get_product_reviews(
    product_id: str,
    session: AsyncSession = Depends(get_session)
):
    """Get all reviews for a specific product"""
    stmt = select(Review).where(Review.product_id == product_id).order_by(Review.created_at.desc())
    result = await session.exec(stmt)
    return result.all()

@router.get("/product/{product_id}/stats")
async def get_product_review_stats(
    product_id: str,
    session: AsyncSession = Depends(get_session)
):
    """Get review statistics for a product"""
    stmt = select(Review).where(Review.product_id == product_id)
    result = await session.exec(stmt)
    reviews = result.all()
    
    total = len(reviews)
    if total == 0:
        return {
            "total_reviews": 0,
            "average_rating": 0.0,
            "stars_distribution": {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}
        }
        
    avg = sum(r.rating for r in reviews) / total
    
    distribution = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    for r in reviews:
        distribution[r.rating] = distribution.get(r.rating, 0) + 1
            
    return {
        "total_reviews": total,
        "average_rating": round(avg, 1),
        "stars_distribution": distribution
    }
