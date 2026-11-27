from fastapi import APIRouter, Depends, HTTPException
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from typing import List

from database import get_session
from models import User, RoleType
from schemas import UserUpdate, RoleActivation, UserResponse
from auth import get_current_user_id

router = APIRouter(prefix="/users", tags=["users"])

@router.put("/profile", response_model=UserResponse)
async def update_profile(
    data: UserUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
    
    user_data = data.model_dump(exclude_unset=True)
    from sqlalchemy.orm.attributes import flag_modified
    
    for key, value in user_data.items():
        setattr(user, key, value)
        if key in ["saved_addresses", "roles"]:
            flag_modified(user, key)
            
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user

@router.post("/roles", response_model=UserResponse)
async def activate_role(
    data: RoleActivation,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
    
    # Check if role already exists
    current_roles = [r["role_type"] for r in user.roles]
    if data.role_type in current_roles:
        return user # Already has role
        
    # Add new role
    new_role = {"role_type": data.role_type, "status": "active", "activated_at": str(user.updated_at)} # Timestamp placeholder
    
    # Append to JSON list (re-assign to trigger SQLModel tracking if needed, 
    # though Mutable list might work, safer to re-assign)
    user.roles = list(user.roles) + [new_role]
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user
