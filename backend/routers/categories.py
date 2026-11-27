from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from typing import List, Optional

from database import get_session
from models import Category, User
from schemas import CategoryCreate, CategoryResponse
from auth import get_current_user_id
import re

router = APIRouter(prefix="/categories", tags=["categories"])


async def _require_admin(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
) -> User:
    user = await db.get(User, user_id)
    if not user or "admin" not in (user.roles or []):
        raise HTTPException(status_code=403, detail="Acces admin requis")
    return user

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

@router.get("", response_model=List[CategoryResponse])
async def get_categories(db: AsyncSession = Depends(get_session)):
    statement = select(Category).where(Category.is_active == True)
    result = await db.exec(statement)
    categories = result.all()
    return categories

@router.post("", response_model=CategoryResponse)
async def create_category(
    data: CategoryCreate,
    db: AsyncSession = Depends(get_session),
    _admin: User = Depends(_require_admin),
):
    
    slug = create_slug(data.name)
    
    # Check if exists
    statement = select(Category).where(Category.slug == slug)
    result = await db.exec(statement)
    if result.first():
        # simple dedup logic for MVP
        slug = f"{slug}-1" 

    category = Category(
        name=data.name,
        slug=slug,
        description=data.description,
        parent_id=data.parent_id,
        image_url=data.image_url
    )
    
    db.add(category)
    await db.commit()
    await db.refresh(category)
    return category
