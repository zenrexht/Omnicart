from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from database import get_session
from models import User, RoleType, VerificationCode, utc_now
from schemas import (
    UserRegister, UserLogin, Token, UserResponse,
    SendVerificationEmailRequest, VerifyEmailRequest,
    ForgotPasswordRequest, ResetPasswordRequest,
)
from auth import get_password_hash, verify_password, create_access_token, get_current_user_id
from email_service import (
    generate_6digit_code,
    send_verification_email,
    send_password_reset_email,
)

import logging

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)

CODE_TTL_MINUTES = 15


# ── Helpers ──────────────────────────────────────────────────────────────────

async def _invalidate_old_codes(db: AsyncSession, email: str, purpose: str) -> None:
    """Marque comme utilisés tous les codes non-expirés existants pour cet email/purpose."""
    result = await db.exec(
        select(VerificationCode).where(
            VerificationCode.email == email,
            VerificationCode.purpose == purpose,
            VerificationCode.used == False,
        )
    )
    for old in result.all():
        old.used = True
        db.add(old)
    await db.commit()


async def _create_code(db: AsyncSession, email: str, purpose: str) -> str:
    await _invalidate_old_codes(db, email, purpose)
    code = generate_6digit_code()
    vc = VerificationCode(
        email=email,
        code=code,
        purpose=purpose,
        expires_at=utc_now() + timedelta(minutes=CODE_TTL_MINUTES),
    )
    db.add(vc)
    await db.commit()
    return code


async def _consume_code(db: AsyncSession, email: str, code: str, purpose: str) -> bool:
    """Vérifie et consomme un code. Retourne True si valide."""
    now = utc_now()
    result = await db.exec(
        select(VerificationCode).where(
            VerificationCode.email == email,
            VerificationCode.code == code,
            VerificationCode.purpose == purpose,
            VerificationCode.used == False,
            VerificationCode.expires_at > now,
        )
    )
    vc = result.first()
    if not vc:
        return False
    vc.used = True
    db.add(vc)
    await db.commit()
    return True


# ── Endpoints existants ───────────────────────────────────────────────────────

@router.post("/register", response_model=Token)
@limiter.limit("5/minute")
async def register(request: Request, data: UserRegister, db: AsyncSession = Depends(get_session)):
    statement = select(User).where(User.email == data.email.lower())
    result = await db.exec(statement)
    if result.first():
        raise HTTPException(status_code=400, detail="Email déjà utilisé")

    now = utc_now()
    new_user = User(
        email=data.email.lower(),
        password_hash=get_password_hash(data.password),
        first_name=data.first_name,
        last_name=data.last_name,
        phone=data.phone,
        referral_code=data.referral_code,
        is_email_verified=False,
        roles=[{"role_type": RoleType.CLIENT, "status": "active"}],
        cgu_version=data.cgu_version,
        cgu_accepted_at=now,
        marketing_opt_in=data.marketing_opt_in,
        marketing_opt_in_at=now if data.marketing_opt_in else None,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    # Envoyer le code de vérification email (sans bloquer la réponse)
    try:
        code = await _create_code(db, new_user.email, "EMAIL_VERIFICATION")
        await send_verification_email(new_user.email, new_user.first_name, code)
    except Exception as exc:
        logger.error(f"Envoi email vérification échoué : {exc}")

    access_token = create_access_token(data={"sub": new_user.id, "email": new_user.email})
    return {"access_token": access_token, "token_type": "bearer", "user": new_user}


@router.post("/login", response_model=Token)
@limiter.limit("10/minute")
async def login(request: Request, data: UserLogin, db: AsyncSession = Depends(get_session)):
    statement = select(User).where(User.email == data.email.lower())
    result = await db.exec(statement)
    user = result.first()

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": user.id, "email": user.email})
    return {"access_token": access_token, "token_type": "bearer", "user": user}


@router.get("/me", response_model=UserResponse)
async def get_current_user(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
    return user


# ── Vérification email ────────────────────────────────────────────────────────

@router.post("/send-verification-email")
@limiter.limit("3/minute")
async def send_verification_email_endpoint(
    request: Request,
    data: SendVerificationEmailRequest,
    db: AsyncSession = Depends(get_session),
):
    """Renvoie un code de vérification email (utile si l'utilisateur n'a pas reçu le premier)."""
    result = await db.exec(select(User).where(User.email == data.email.lower()))
    user = result.first()
    if not user:
        # Réponse générique pour éviter l'énumération
        return {"message": "Si cet email existe, un code a été envoyé."}
    if user.is_email_verified:
        raise HTTPException(status_code=400, detail="Email déjà vérifié")

    code = await _create_code(db, user.email, "EMAIL_VERIFICATION")
    try:
        await send_verification_email(user.email, user.first_name, code)
    except Exception as exc:
        logger.error(f"Envoi email échoué pour {user.email} : {exc} — code={code}")
        raise HTTPException(status_code=503, detail="Impossible d'envoyer l'email. Réessayez dans quelques minutes.")
    return {"message": "Code envoyé. Vérifiez votre boîte mail."}


@router.post("/verify-email")
async def verify_email(
    data: VerifyEmailRequest,
    db: AsyncSession = Depends(get_session),
):
    """Vérifie le code à 6 chiffres reçu par email."""
    result = await db.exec(select(User).where(User.email == data.email.lower()))
    user = result.first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
    if user.is_email_verified:
        return {"message": "Email déjà vérifié"}

    valid = await _consume_code(db, data.email.lower(), data.code, "EMAIL_VERIFICATION")
    if not valid:
        raise HTTPException(status_code=400, detail="Code invalide ou expiré")

    user.is_email_verified = True
    db.add(user)
    await db.commit()
    await db.refresh(user)

    access_token = create_access_token(data={"sub": user.id, "email": user.email})
    return {
        "message": "Email vérifié avec succès",
        "access_token": access_token,
        "token_type": "bearer",
        "user": user,
    }


# ── Réinitialisation mot de passe ─────────────────────────────────────────────

@router.post("/forgot-password")
@limiter.limit("3/minute")
async def forgot_password(
    request: Request,
    data: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_session),
):
    """Envoie un code de réinitialisation par email."""
    result = await db.exec(select(User).where(User.email == data.email.lower()))
    user = result.first()
    if not user:
        return {"message": "Si cet email existe, un code a été envoyé."}

    code = await _create_code(db, user.email, "PASSWORD_RESET")
    await send_password_reset_email(user.email, user.first_name, code)
    return {"message": "Code envoyé. Vérifiez votre boîte mail."}


@router.post("/reset-password")
@limiter.limit("5/minute")
async def reset_password(
    request: Request,
    data: ResetPasswordRequest,
    db: AsyncSession = Depends(get_session),
):
    """Réinitialise le mot de passe après vérification du code."""
    result = await db.exec(select(User).where(User.email == data.email.lower()))
    user = result.first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")

    valid = await _consume_code(db, data.email.lower(), data.code, "PASSWORD_RESET")
    if not valid:
        raise HTTPException(status_code=400, detail="Code invalide ou expiré")

    user.password_hash = get_password_hash(data.new_password)
    db.add(user)
    await db.commit()
    return {"message": "Mot de passe réinitialisé avec succès"}
