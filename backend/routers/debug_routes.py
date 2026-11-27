"""Debug routes for troubleshooting authentication issues"""
from fastapi import APIRouter, Depends
from sqlmodel.ext.asyncio.session import AsyncSession

from database import get_session
from models import User
from auth import get_current_user_id

router = APIRouter(prefix="/debug", tags=["debug"])

@router.get("/whoami")
async def whoami(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session)
):
    """Debug endpoint to check current authentication status"""
    user = await db.get(User, user_id)
    
    if not user:
        return {
            "authenticated": False,
            "user_id": user_id,
            "error": "User not found in database"
        }
    
    # Check admin status
    is_admin = False
    if user.roles:
        for r in user.roles:
            if r.get("role_type") == "admin":
                is_admin = True
                break
    
    return {
        "authenticated": True,
        "user_id": user.id,
        "email": user.email,
        "name": f"{user.first_name} {user.last_name}",
        "roles": user.roles,
        "is_admin": is_admin,
        "is_active": user.is_active
    }
