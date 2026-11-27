"""
Router pour l'application TransporteurPro.
- Inscription / connexion livreur  → /api/transporteurs/auth/*
- Profil livreur                   → /api/transporteurs/me
- Admin : liste & activation       → /api/admin/livreurs/*
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from auth import get_password_hash, verify_password, create_access_token, get_current_user_id
from database import get_session
from models import User, RoleType
from routers.admin import verify_admin
from schemas import Token, UserResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/transporteurs", tags=["transporteurs"])


# ── Schémas ──────────────────────────────────────────────────────────────────

class LivreurRegister(BaseModel):
    email:         EmailStr
    password:      str = Field(min_length=6)
    first_name:    str = Field(min_length=1, max_length=100)
    last_name:     str = Field(min_length=1, max_length=100)
    phone:         Optional[str] = None
    company_name:  Optional[str] = None
    coverage_zone: Optional[str] = None


class LivreurLogin(BaseModel):
    email:    EmailStr
    password: str


# ── Auth Livreur ──────────────────────────────────────────────────────────────

@router.post("/auth/register", response_model=Token)
async def register_livreur(data: LivreurRegister, db: AsyncSession = Depends(get_session)):
    """Inscription d'un nouveau livreur — statut 'pending' jusqu'à validation admin."""
    existing = (await db.exec(select(User).where(User.email == data.email.lower()))).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email déjà utilisé")

    new_user = User(
        email=data.email.lower(),
        password_hash=get_password_hash(data.password),
        first_name=data.first_name,
        last_name=data.last_name,
        phone=data.phone,
        is_email_verified=False,
        # Rôle LIVREUR avec status PENDING — l'admin devra l'activer
        roles=[{
            "role_type": RoleType.LIVREUR,
            "status":    "pending",
            "company_name":  data.company_name  or "",
            "coverage_zone": data.coverage_zone or "",
        }],
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    access_token = create_access_token(data={"sub": new_user.id, "email": new_user.email})
    logger.info(f"Nouveau livreur inscrit (pending) : {new_user.email}")
    return {"access_token": access_token, "token_type": "bearer", "user": new_user}


@router.post("/auth/login", response_model=Token)
async def login_livreur(data: LivreurLogin, db: AsyncSession = Depends(get_session)):
    """Connexion livreur — refusée si le compte est encore en attente."""
    user = (await db.exec(select(User).where(User.email == data.email.lower()))).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email ou mot de passe incorrect")

    # Vérifier le rôle LIVREUR et son statut
    livreur_role = next(
        (r for r in (user.roles or []) if r.get("role_type", "").upper() == "LIVREUR"),
        None,
    )
    if not livreur_role:
        raise HTTPException(status_code=403, detail="Ce compte n'est pas un compte livreur")
    if livreur_role.get("status") == "pending":
        raise HTTPException(
            status_code=403,
            detail="Votre compte est en attente de validation par l'administration."
        )
    if livreur_role.get("status") == "suspended":
        raise HTTPException(status_code=403, detail="Votre compte livreur a été suspendu.")

    access_token = create_access_token(data={"sub": user.id, "email": user.email})
    return {"access_token": access_token, "token_type": "bearer", "user": user}


@router.get("/me", response_model=UserResponse)
async def get_me(user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_session)):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    return user


# ── Admin : gestion des livreurs ─────────────────────────────────────────────

@router.get("/admin/livreurs")
async def list_livreurs(
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin),
):
    """Liste tous les utilisateurs ayant le rôle LIVREUR."""
    result = await db.exec(select(User))
    all_users = result.all()
    livreurs = [
        u for u in all_users
        if any(r.get("role_type", "").upper() == "LIVREUR" for r in (u.roles or []))
    ]
    return [_livreur_summary(u) for u in livreurs]


@router.post("/admin/livreurs/{user_id}/activate")
async def activate_livreur(
    user_id: str,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin),
):
    """Active un livreur en passant son statut de 'pending' → 'active'."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")

    roles = list(user.roles or [])
    updated = False
    for r in roles:
        if r.get("role_type", "").upper() == "LIVREUR":
            r["status"] = "active"
            updated = True
    if not updated:
        raise HTTPException(status_code=400, detail="Cet utilisateur n'est pas un livreur")

    user.roles = roles
    user.is_active = True
    db.add(user)
    await db.commit()
    logger.info(f"Livreur {user.email} activé par admin {admin.email}")
    return {"success": True, "message": f"Livreur {user.first_name} {user.last_name} activé"}


@router.post("/admin/livreurs/{user_id}/suspend")
async def suspend_livreur(
    user_id: str,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin),
):
    """Suspend un livreur actif."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")

    roles = list(user.roles or [])
    for r in roles:
        if r.get("role_type", "").upper() == "LIVREUR":
            r["status"] = "suspended"

    user.roles = roles
    db.add(user)
    await db.commit()
    return {"success": True, "message": f"Livreur {user.first_name} {user.last_name} suspendu"}


@router.delete("/admin/livreurs/{user_id}")
async def reject_livreur(
    user_id: str,
    db: AsyncSession = Depends(get_session),
    admin=Depends(verify_admin),
):
    """Rejette / supprime un livreur en attente."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    await db.delete(user)
    await db.commit()
    return {"success": True}


# ── Helper ────────────────────────────────────────────────────────────────────

def _livreur_summary(u: User) -> dict:
    role = next(
        (r for r in (u.roles or []) if r.get("role_type", "").upper() == "LIVREUR"),
        {}
    )
    return {
        "id":            u.id,
        "first_name":    u.first_name,
        "last_name":     u.last_name,
        "email":         u.email,
        "phone":         u.phone,
        "company_name":  role.get("company_name", ""),
        "coverage_zone": role.get("coverage_zone", ""),
        "status":        role.get("status", "pending"),
        "is_active":     u.is_active,
        "created_at":    u.created_at.isoformat() if u.created_at else None,
    }
