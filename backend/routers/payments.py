"""
Payment integrations: MonCash (store activation + orders) + USDT crypto via CoinPayments.

MonCash order flow:
  1. POST /api/payments/moncash/order/initiate  { order_id }
     → Creates MonCash payment, returns { payment_url, mc_ref }
  2. User redirected to MonCash portal
  3. MonCash redirects → GET  /api/paiement/callback?transactionId=XXX  (browser redirect)
     MonCash notifies  → POST /api/paiement/alert                        (server-to-server)
  4. Callback/alert detects ORD- prefix → marks order as paid

CoinPayments crypto flow:
  1. POST /api/payments/crypto/initiate  { order_id, network }
     → Creates CoinPayments transaction, returns { checkout_url }
  2. User redirected to CoinPayments checkout
  3. CoinPayments POSTs IPN → POST /api/payments/crypto/ipn
  4. IPN handler verifies HMAC, marks order as paid
"""

import base64
import hashlib
import hmac
import logging
import os
import urllib.parse
import uuid
from datetime import datetime, timezone, timedelta

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from auth import get_current_user_id
from config import settings
from database import get_session
from models import Order, Store, StoreStatus, User, StorePayment, StorePaymentStatus, StorePaymentMethod
from mailing.sender import send_email_background
from mailing.templates import EmailTemplates

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/payments", tags=["payments"])
# Router séparé pour le callback MonCash (URL sans prefix /payments)
callback_router = APIRouter(prefix="/paiement", tags=["paiement-callback"])

FRONTEND_URL = getattr(settings, "frontend_url", "https://omnicarthaiti.com")

ACTIVATION_FEE = 2500.0  # HTG

# ── MonCash credentials ──────────────────────────────────────────────────────

# MONCASH_CLIENT_ID: str = getattr(settings, "moncash_client_id", "")
# MONCASH_SECRET_KEY: str = getattr(settings, "moncash_secret_key", "")
# MONCASH_SANDBOX: bool = str(getattr(settings, "moncash_sandbox", "True")).lower() != "false"

# MONCASH_BASE_URL = (
#     "https://sandbox.moncashbutton.digicelgroup.com"
#     if MONCASH_SANDBOX
#     else "https://moncashbutton.digicelgroup.com"
# )
# MONCASH_REDIRECT_BASE = (
#     "https://sandbox.moncashbutton.digicelgroup.com/Moncash-middleware"
#     if MONCASH_SANDBOX
#     else "https://moncashbutton.digicelgroup.com/Moncash-middleware"
# )

def _moncash_base_url() -> str:
    if settings.moncash_sandbox:
        return "https://sandbox.moncashbutton.digicelgroup.com/Api"
    return "https://moncashbutton.digicelgroup.com/Api"

def _moncash_redirect_base() -> str:
    if settings.moncash_sandbox:
        return "https://sandbox.moncashbutton.digicelgroup.com/Moncash-middleware/Payment/Redirect"
    return "https://moncashbutton.digicelgroup.com/Moncash-middleware/Payment/Redirect"

def _moncash_basic_auth() -> str:
    credentials = f"{settings.moncash_client_id}:{settings.moncash_secret_key}"
    print(credentials)
    return base64.b64encode(credentials.encode()).decode()

async def _get_moncash_token() -> str:
    url = f"{_moncash_base_url()}/oauth/token"
    headers = {
        "Authorization": f"Basic {_moncash_basic_auth()}",
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
    }
    data = {"grant_type": "client_credentials", "scope": "read,write"}
    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, data=data, timeout=15)
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Impossible d'obtenir le token MonCash: {resp.text}")
    return resp.json()["access_token"]


# def _basic_auth_header() -> str:
#     credentials = base64.b64encode(
#         f"{MONCASH_CLIENT_ID}:{MONCASH_SECRET_KEY}".encode()
#     ).decode()
#     return f"Basic {credentials}"


# async def _get_access_token() -> str:
#     """Fetch a short-lived OAuth2 token from MonCash."""
#     async with httpx.AsyncClient(timeout=15) as client:
#         resp = await client.post(
#             f"{_moncash_base_url()}/v1/oauth/token",
#             headers={
#                 "Authorization": _moncash_basic_auth(),
#                 "Accept": "application/json",
#                 "Content-Type": "application/x-www-form-urlencoded",
#             },
#             data={"grant_type": "client_credentials", "scope": "read,write"},
#         )
#     # try:
#     if resp.status_code != 200:
#         print(resp)
#         logger.error(f"MonCash token error {resp.status_code}: {resp.text}")
#         raise HTTPException(502, "Impossible de contacter MonCash. Réessayez plus tard.")
#     return resp.json()["access_token"]


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/moncash/initiate/{store_id}")
async def moncash_initiate(
    store_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """
    Create a MonCash payment for store activation.
    Returns {payment_url, order_id} so the frontend can redirect the user.
    """
    store = await db.get(Store, store_id)
    if not store:
        raise HTTPException(404, "Boutique introuvable")
    if store.owner_id != user_id:
        raise HTTPException(403, "Accès non autorisé")
    if store.is_paid and store.status != StoreStatus.REJECTED:
        raise HTTPException(400, "Boutique déjà payée")

    order_id = f"STORE-{store_id[:8]}-{uuid.uuid4().hex[:8]}".upper()

    token = await _get_moncash_token()

    alert_url = getattr(settings, "moncash_alert_url", None)
    payload: dict = {"amount": ACTIVATION_FEE, "orderId": order_id}
    if alert_url:
        payload["notifUrl"] = alert_url

    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            f"{_moncash_base_url()}/v1/CreatePayment",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            json=payload,
        )

    if resp.status_code not in (200, 201, 202):
        logger.error(f"MonCash CreatePayment error {resp.status_code}: {resp.text}")
        raise HTTPException(502, "Erreur lors de la création du paiement MonCash.")

    data = resp.json()
    payment_token = data.get("payment_token", {}).get("token")
    
    if not payment_token:
        logger.error(f"MonCash no token in response: {data}")
        raise HTTPException(502, "Réponse MonCash invalide.")

    payment_url = f"{_moncash_redirect_base()}?token={payment_token}"
    logger.info(f"MonCash payment URL: {payment_url}")

    # Enregistrer la tentative de paiement en base
    store_payment = StorePayment(
        store_id=store_id,
        user_id=user_id,
        amount=ACTIVATION_FEE,
        currency="HTG",
        method=StorePaymentMethod.MONCASH,
        order_id=order_id,
        status=StorePaymentStatus.PENDING,
        provider_response=data,
    )
    db.add(store_payment)
    await db.commit()

    return {
        "payment_url": payment_url,
        "order_id": order_id,
        "amount": ACTIVATION_FEE,
    }


@router.get("/moncash/verify")
async def moncash_verify(
    order_id: str = Query(...),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """
    Called by the frontend after MonCash redirects back.
    Verifies the payment with MonCash API and activates the store.
    """
    # Derive store_id from order_id (format: STORE-<8chars>-<8hex>)
    parts = order_id.split("-")
    if len(parts) < 2:
        raise HTTPException(400, "order_id invalide")
    store_id_prefix = parts[1].lower()

    # Find store by prefix match
    from sqlmodel import select
    result = await db.exec(
        select(Store).where(Store.owner_id == user_id)
    )
    store = next(
        (s for s in result.all() if s.id.replace("-", "")[:8].lower() == store_id_prefix),
        None,
    )
    if not store:
        raise HTTPException(404, "Boutique introuvable pour cet order_id")

    if store.is_paid and store.status != StoreStatus.REJECTED:
        return {"status": "already_paid", "store_status": store.status}

    # Verify with MonCash
    token = await _get_moncash_token()
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            f"{_moncash_base_url()}/v1/RetrieveOrderPayment",
            params={"orderId": order_id},
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
            },
        )

    if resp.status_code != 200:
        logger.error(f"MonCash RetrieveOrderPayment error {resp.status_code}: {resp.text}")
        raise HTTPException(402, "Paiement non trouvé ou non complété.")

    data = resp.json()
    payment = data.get("payment", {})
    paid_amount = float(payment.get("cost", 0))
    message = data.get("message", "").lower()

    if "successfully" not in message and paid_amount < ACTIVATION_FEE:
        raise HTTPException(402, "Paiement insuffisant ou non confirmé.")

    # Activate store
    store.is_paid = True
    if store.status in [StoreStatus.DRAFT, StoreStatus.REJECTED]:
        store.status = StoreStatus.PENDING_APPROVAL
    db.add(store)
    await db.commit()
    await db.refresh(store)

    logger.info(f"Store {store.id} activated via MonCash order {order_id}")
    return {
        "status": "success",
        "store_id": store.id,
        "store_status": store.status,
        "message": "Paiement confirmé. Votre boutique est en attente de validation.",
    }


# ── MonCash — Paiement d'une commande ────────────────────────────────────────

class OrderPaymentRequest(BaseModel):
    order_id: str
    source: str | None = None  # "mobile" → deep-link return after payment

@router.post("/moncash/order/initiate")
async def moncash_order_initiate(
    body: OrderPaymentRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """
    Crée un paiement MonCash pour une commande existante.
    Retourne {payment_url, mc_ref} pour rediriger l'utilisateur.
    """
    order = await db.get(Order, body.order_id)
    if not order:
        raise HTTPException(404, "Commande introuvable")
    if order.customer_id != user_id:
        raise HTTPException(403, "Accès non autorisé")
    if order.payment_status == "paid":
        raise HTTPException(400, "Commande déjà payée")

    mc_ref = f"ORD-{uuid.uuid4().hex[:12]}".upper()

    # Stocker la référence MonCash dans shipping_info pour la retrouver au callback
    shipping_info = dict(order.shipping_info or {})
    shipping_info["mc_ref"] = mc_ref
    order.shipping_info = shipping_info
    order.payment_method = "moncash"
    order.payment_status = "awaiting_payment"
    db.add(order)
    await db.commit()

    token = await _get_moncash_token()

    backend_url = getattr(settings, "base_url", None) or str(request.base_url).rstrip("/")
    alert_url = getattr(settings, "moncash_alert_url", None) or f"{backend_url}/api/paiement/alert"

    create_payload: dict = {
        "amount":    round(order.total_amount, 2),
        "orderId":   mc_ref,
        "notifUrl":  alert_url,
    }
    if body.source == "mobile":
        create_payload["returnUrl"] = f"{backend_url}/api/paiement/callback?source=mobile"

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{_moncash_base_url()}/v1/CreatePayment",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
                json=create_payload,
            )
    except httpx.TimeoutException:
        logger.error(f"MonCash CreatePayment timeout for order {body.order_id}")
        raise HTTPException(504, "MonCash ne répond pas. Réessayez dans quelques secondes.")

    if resp.status_code not in (200, 201, 202):
        logger.error(f"MonCash order CreatePayment error {resp.status_code}: {resp.text}")
        raise HTTPException(502, "Erreur lors de la création du paiement MonCash.")

    data = resp.json()
    payment_token = data.get("payment_token", {}).get("token")
    if not payment_token:
        raise HTTPException(502, "Réponse MonCash invalide.")

    payment_url = f"{_moncash_redirect_base()}?token={payment_token}"
    logger.info(f"MonCash order payment URL for order {body.order_id}: {payment_url}")
    return {"payment_url": payment_url, "mc_ref": mc_ref, "amount": order.total_amount}


# ── CoinPayments USDT ────────────────────────────────────────────────────────

_CP_API_URL = "https://www.coinpayments.net/api.php"
_CP_PUBLIC  = os.getenv("COINPAYMENTS_PUBLIC_KEY",  "").strip()
_CP_PRIVATE = os.getenv("COINPAYMENTS_PRIVATE_KEY", "").strip()
_CP_IPN_SECRET = os.getenv("COINPAYMENTS_IPN_SECRET", "").strip()
_USDT_HTG_RATE = float(os.getenv("USDT_HTG_RATE", "155"))   # 1 USDT = X HTG

# Mapping réseau frontend → code CoinPayments
_NETWORK_TO_CP = {
    "TRC20": "USDT.TRC20",
    "BEP20": "USDT.BEP20",
}


def _cp_sign(params: dict) -> str:
    """Signe les paramètres avec HMAC-SHA512 et la clé privée CoinPayments."""
    encoded = urllib.parse.urlencode(params)
    return hmac.new(
        _CP_PRIVATE.encode("utf-8"),
        encoded.encode("utf-8"),
        hashlib.sha512,
    ).hexdigest()


async def _cp_call(params: dict) -> dict:
    """Appelle l'API CoinPayments et retourne le champ 'result'."""
    params["version"] = 1
    params["key"]     = _CP_PUBLIC
    params["format"]  = "json"
    encoded = urllib.parse.urlencode(params)
    sig = _cp_sign(params)
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            _CP_API_URL,
            content=encoded,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "HMAC": sig,
            },
        )
    data = resp.json()
    if data.get("error") != "ok":
        raise HTTPException(502, f"CoinPayments: {data.get('error', 'erreur inconnue')}")
    return data.get("result", {})


@router.get("/crypto/info")
async def get_crypto_info():
    """Indique si le paiement crypto CoinPayments est disponible + taux HTG/USDT."""
    return {
        "available":         bool(_CP_PUBLIC and _CP_PRIVATE),
        "rate_htg_per_usdt": _USDT_HTG_RATE,
    }


class CryptoInitiateRequest(BaseModel):
    order_id: str
    network:  str   # "TRC20" | "BEP20"


@router.post("/crypto/initiate")
async def crypto_initiate(
    body: CryptoInitiateRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_session),
):
    """
    Crée une transaction CoinPayments pour le paiement USDT.
    Retourne { checkout_url } vers lequel rediriger le client.
    """
    if not _CP_PUBLIC or not _CP_PRIVATE:
        raise HTTPException(503, "Paiement crypto non configuré")

    order = await db.get(Order, body.order_id)
    if not order or order.customer_id != user_id:
        raise HTTPException(404, "Commande introuvable")
    if order.payment_status == "paid":
        raise HTTPException(400, "Commande déjà payée")

    network = body.network.upper()
    cp_currency = _NETWORK_TO_CP.get(network, "USDT.TRC20")
    amount_usdt  = round(order.total_amount / _USDT_HTG_RATE, 6)

    # URL de retour IPN (public backend)
    backend_url = (
        getattr(settings, "base_url", None)
        or str(request.base_url).rstrip("/")
    )
    ipn_url = f"{backend_url}/api/payments/crypto/ipn"

    user = await db.get(User, user_id)
    buyer_email = user.email if user else "client@omnicart.ht"

    result = await _cp_call({
        "cmd":          "create_transaction",
        "amount":       amount_usdt,
        "currency1":    cp_currency,
        "currency2":    cp_currency,
        "buyer_email":  buyer_email,
        "item_name":    f"Commande #{order.order_number}",
        "custom":       order.id,
        "ipn_url":      ipn_url,
        "success_url":  f"{FRONTEND_URL}/commandes?paid=1&order={order.order_number}",
        "cancel_url":   f"{FRONTEND_URL}/commandes",
    })

    txn_id = result.get("txn_id", "")
    checkout_url = (
        result.get("checkout_url")
        or f"https://www.coinpayments.net/index.php?cmd=checkout&id={txn_id}&key={_CP_PUBLIC}"
    )

    # Sauvegarder l'ID de transaction CoinPayments
    shipping_info = dict(order.shipping_info or {})
    shipping_info["cp_txn_id"]  = txn_id
    shipping_info["cp_network"] = network
    order.shipping_info   = shipping_info
    order.payment_method  = f"crypto_{network.lower()}"
    order.payment_status  = "awaiting_payment"
    db.add(order)
    await db.commit()

    logger.info(f"CoinPayments tx created: order={body.order_id} txn={txn_id} net={network}")
    return {"checkout_url": checkout_url, "txn_id": txn_id, "amount_usdt": amount_usdt}


@router.post("/crypto/ipn")
async def crypto_ipn(
    request: Request,
    db: AsyncSession = Depends(get_session),
):
    """
    Webhook IPN CoinPayments — appelé automatiquement à chaque changement de statut.
    Vérifie la signature HMAC et marque la commande comme payée.
    """
    raw_body = await request.body()
    hmac_header = request.headers.get("HMAC", "")

    # Vérification HMAC (seulement si IPN secret configuré)
    if _CP_IPN_SECRET:
        expected = hmac.new(
            _CP_IPN_SECRET.encode("utf-8"),
            raw_body,
            hashlib.sha512,
        ).hexdigest()
        if not hmac.compare_digest(expected, hmac_header):
            logger.warning("CoinPayments IPN: signature HMAC invalide")
            raise HTTPException(400, "Invalid IPN signature")

    params = dict(urllib.parse.parse_qsl(raw_body.decode("utf-8")))
    status   = int(params.get("status", -1))
    order_id = params.get("custom", "").strip()
    txn_id   = params.get("txn_id", "")

    logger.info(f"CoinPayments IPN: order={order_id} txn={txn_id} status={status}")

    # status >= 100 = confirmé ; status == 2 = en file (accepter aussi)
    if status < 100 and status != 2:
        return {"ok": True}  # en attente, ignorer

    if not order_id:
        return {"ok": True}

    order = await db.get(Order, order_id)
    if not order or order.payment_status == "paid":
        return {"ok": True}

    from models import OrderStatus as _OS
    _now = datetime.now(timezone.utc)
    order.payment_status = "paid"
    order.payment_method = f"crypto_{params.get('currency2', 'usdt').replace('.', '_').lower()}"
    if order.order_status == _OS.PENDING:
        order.order_status = _OS.CONFIRMED
    order.escrow_status = "held"
    order.escrow_release_at = _now + timedelta(days=7)
    history = list(order.status_history or [])
    history.append({
        "status":    "confirmed",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "note":      f"Paiement crypto confirmé via CoinPayments (txn={txn_id})",
    })
    order.status_history = history
    db.add(order)
    await db.commit()
    logger.info(f"Order {order.id} marked paid via CoinPayments txn={txn_id}")
    return {"ok": True}


# ── Alert MonCash — notification serveur-à-serveur ───────────────────────────

@callback_router.post("/alert")
async def moncash_alert(
    request: Request,
    db: AsyncSession = Depends(get_session),
):
    """
    MonCash POSTs ici (notifUrl) après chaque changement de statut de paiement.
    Traitement serveur-à-serveur : pas de redirection, retourne JSON.
    Payload MonCash : { transactionId, orderId, cost, message, payer }
    """
    try:
        body = await request.json()
    except Exception:
        raw = await request.body()
        body = dict(urllib.parse.parse_qsl(raw.decode("utf-8")))

    transaction_id = body.get("transactionId") or body.get("transaction_id", "")
    mc_ref         = body.get("orderId") or body.get("order_id", "")
    paid_amount    = float(body.get("cost", 0))
    message        = str(body.get("message", "")).lower()

    logger.info(f"[MonCash Alert] transactionId={transaction_id} orderId={mc_ref} cost={paid_amount} message={message}")

    if not transaction_id or not mc_ref:
        logger.warning("[MonCash Alert] Payload incomplet — ignoré")
        return {"ok": True}

    is_success = "successfully" in message or paid_amount > 0

    # ── Commande (préfixe ORD-) ───────────────────────────────────────────────
    if mc_ref.upper().startswith("ORD-"):
        stmt = select(Order)
        res  = await db.exec(stmt)
        order = next(
            (o for o in res.all()
             if (o.shipping_info or {}).get("mc_ref", "").upper() == mc_ref.upper()),
            None,
        )
        if not order:
            logger.warning(f"[MonCash Alert] Commande non trouvée pour mc_ref={mc_ref}")
            return {"ok": True}

        if order.payment_status == "paid":
            return {"ok": True}

        if not is_success or paid_amount < order.total_amount * 0.99:
            logger.warning(f"[MonCash Alert] Paiement insuffisant/échoué: {paid_amount} HTG pour commande {order.id}")
            return {"ok": True}

        from models import OrderStatus as _OS
        _now = datetime.now(timezone.utc)
        order.payment_status = "paid"
        order.payment_method = "moncash"
        if order.order_status == _OS.PENDING:
            order.order_status = _OS.CONFIRMED
        order.escrow_status = "held"
        order.escrow_release_at = _now + timedelta(days=7)
        history = list(order.status_history or [])
        history.append({
            "status":    "confirmed",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "note":      f"Paiement MonCash confirmé via alert (tx={transaction_id})",
        })
        order.status_history = history
        db.add(order)
        await db.commit()
        logger.info(f"[MonCash Alert] Commande {order.id} marquée payée (tx={transaction_id})")
        return {"ok": True}

    # ── Boutique (préfixe STORE-) ─────────────────────────────────────────────
    parts = mc_ref.upper().split("-")
    if len(parts) < 2:
        return {"ok": True}

    store_id_prefix = parts[1].lower()
    result = await db.exec(select(Store))
    store = next(
        (s for s in result.all() if s.id.replace("-", "")[:8].lower() == store_id_prefix),
        None,
    )
    if not store:
        logger.warning(f"[MonCash Alert] Boutique non trouvée pour mc_ref={mc_ref}")
        return {"ok": True}

    if store.is_paid and store.status != StoreStatus.REJECTED:
        return {"ok": True}

    if not is_success or paid_amount < ACTIVATION_FEE:
        logger.warning(f"[MonCash Alert] Paiement boutique insuffisant: {paid_amount}")
        return {"ok": True}

    from datetime import timezone as _tz
    pay_result = await db.exec(
        select(StorePayment).where(
            StorePayment.store_id == store.id,
            StorePayment.order_id == mc_ref,
        )
    )
    sp = pay_result.first()
    if sp:
        sp.status         = StorePaymentStatus.SUCCESS
        sp.transaction_id = transaction_id
        sp.amount         = paid_amount or sp.amount
        sp.provider_response = body
        sp.confirmed_at   = datetime.now(tz=_tz.utc)
        db.add(sp)
    else:
        db.add(StorePayment(
            store_id=store.id, user_id=store.owner_id,
            amount=paid_amount or ACTIVATION_FEE, currency="HTG",
            method=StorePaymentMethod.MONCASH, order_id=mc_ref,
            transaction_id=transaction_id, status=StorePaymentStatus.SUCCESS,
            provider_response=body, confirmed_at=datetime.now(tz=_tz.utc),
        ))

    store.is_paid = True
    if store.status in [StoreStatus.DRAFT, StoreStatus.REJECTED]:
        store.status = StoreStatus.PENDING_APPROVAL
    db.add(store)
    await db.commit()
    logger.info(f"[MonCash Alert] Boutique {store.id} activée (tx={transaction_id})")
    return {"ok": True}


# ── Callback MonCash (redirect navigateur) ────────────────────────────────────

@callback_router.get("/callback")
async def moncash_callback(
    transactionId: str = Query(None),
    source: str = Query(None),
    db: AsyncSession = Depends(get_session),
):
    """
    MonCash redirige ici après le paiement avec ?transactionId=XXX.
    On vérifie le paiement, on active le store, puis on redirige vers le frontend
    (ou deep-link vers l'app mobile quand source=mobile).
    """
    is_mobile = source == "mobile"

    def _redirect_success(order_id: str = "", order_number: str = "") -> RedirectResponse:
        if is_mobile:
            return RedirectResponse(f"omnicart://orders/{order_id}" if order_id else "omnicart://orders")
        suffix = f"&order={order_number}" if order_number else ""
        return RedirectResponse(f"{FRONTEND_URL}/commandes?paid=1{suffix}")

    def _redirect_error(reason: str) -> RedirectResponse:
        if is_mobile:
            return RedirectResponse("omnicart://orders")
        return RedirectResponse(f"{FRONTEND_URL}/paiement/erreur?reason={reason}")

    if not transactionId:
        return _redirect_error("missing_transaction")

    try:
        token = await _get_moncash_token()

        # Récupérer les détails de la transaction
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{_moncash_base_url()}/v1/RetrieveTransactionPayment",
                json={"transactionId": transactionId},
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
            )

        if resp.status_code != 200:
            logger.error(f"MonCash RetrieveTransaction error {resp.status_code}: {resp.text}")
            return _redirect_error("transaction_not_found")

        data = resp.json()
        logger.info(f"MonCash transaction data: {data}")

        payment = data.get("payment", {})
        mc_ref = payment.get("reference", "") or payment.get("orderId", "")
        paid_amount = float(payment.get("cost", 0))
        message = data.get("message", "").lower()

        if not mc_ref:
            logger.error(f"MonCash: no orderId in transaction response: {data}")
            return _redirect_error("no_order_reference")

        # ── Commande e-commerce (préfixe ORD-) ───────────────────────────────
        if mc_ref.upper().startswith("ORD-"):
            stmt = select(Order)
            res  = await db.exec(stmt)
            order = next(
                (o for o in res.all()
                 if (o.shipping_info or {}).get("mc_ref", "").upper() == mc_ref.upper()),
                None,
            )
            if not order:
                logger.error(f"MonCash order callback: order not found for mc_ref={mc_ref}")
                return _redirect_error("order_not_found")

            if order.payment_status == "paid":
                return _redirect_success(order_id=order.id, order_number=order.order_number)

            if "successfully" not in message and paid_amount < order.total_amount * 0.99:
                return _redirect_error("insufficient_amount")

            from models import OrderStatus as _OS
            _now = datetime.now(timezone.utc)
            order.payment_status = "paid"
            order.payment_method  = "moncash"
            if order.order_status == _OS.PENDING:
                order.order_status = _OS.CONFIRMED
            order.escrow_status = "held"
            order.escrow_release_at = _now + timedelta(days=7)
            history = list(order.status_history or [])
            history.append({
                "status": "confirmed", "timestamp": datetime.now(timezone.utc).isoformat(),
                "note": f"Paiement MonCash confirmé (tx={transactionId})",
            })
            order.status_history = history
            db.add(order)
            await db.commit()
            logger.info(f"Order {order.id} paid+confirmed via MonCash tx={transactionId}")
            return _redirect_success(order_id=order.id, order_number=order.order_number)

        # ── Boutique (préfixe STORE-) — comportement existant ─────────────────
        parts = mc_ref.upper().split("-")
        order_id = mc_ref  # keep alias for rest of existing code
        if len(parts) < 2:
            return RedirectResponse(f"{FRONTEND_URL}/paiement/erreur?reason=invalid_order_id")

        store_id_prefix = parts[1].lower()

        result = await db.exec(select(Store))
        store = next(
            (s for s in result.all() if s.id.replace("-", "")[:8].lower() == store_id_prefix),
            None,
        )

        if not store:
            logger.error(f"MonCash callback: store not found for order {order_id}")
            return RedirectResponse(f"{FRONTEND_URL}/paiement/erreur?reason=store_not_found")

        if store.is_paid and store.status != StoreStatus.REJECTED:
            return RedirectResponse(f"{FRONTEND_URL}/paiement/succes?store_id={store.id}&already=1")

        # Vérifier montant
        if "successfully" not in message and paid_amount < ACTIVATION_FEE:
            logger.warning(f"MonCash: insufficient payment {paid_amount} for store {store.id}")
            # Marquer le paiement en échec si on a un enregistrement en attente
            pay_result = await db.exec(
                select(StorePayment).where(
                    StorePayment.store_id == store.id,
                    StorePayment.order_id == order_id,
                    StorePayment.status == StorePaymentStatus.PENDING,
                )
            )
            sp = pay_result.first()
            if sp:
                sp.status = StorePaymentStatus.FAILED
                sp.transaction_id = transactionId
                sp.provider_response = data
                sp.notes = f"Montant insuffisant: {paid_amount} HTG"
                db.add(sp)
                await db.commit()
            return RedirectResponse(f"{FRONTEND_URL}/paiement/erreur?reason=insufficient_amount")

        # Mettre à jour l'enregistrement StorePayment → SUCCESS
        from datetime import timezone as _tz
        pay_result = await db.exec(
            select(StorePayment).where(
                StorePayment.store_id == store.id,
                StorePayment.order_id == order_id,
            )
        )
        sp = pay_result.first()
        if sp:
            sp.status = StorePaymentStatus.SUCCESS
            sp.transaction_id = transactionId
            sp.amount = paid_amount or sp.amount
            sp.provider_response = data
            sp.confirmed_at = datetime.now(tz=_tz.utc)
            db.add(sp)
        else:
            # Callback reçu sans initiation enregistrée (fallback)
            db.add(StorePayment(
                store_id=store.id,
                user_id=store.owner_id,
                amount=paid_amount or ACTIVATION_FEE,
                currency="HTG",
                method=StorePaymentMethod.MONCASH,
                order_id=order_id,
                transaction_id=transactionId,
                status=StorePaymentStatus.SUCCESS,
                provider_response=data,
                confirmed_at=datetime.now(tz=_tz.utc),
            ))

        # Activer le store
        store.is_paid = True
        if store.status in [StoreStatus.DRAFT, StoreStatus.REJECTED]:
            store.status = StoreStatus.PENDING_APPROVAL
        db.add(store)
        await db.commit()

        logger.info(f"Store {store.id} activated via MonCash transactionId {transactionId}")

        # Envoyer email de confirmation à l'owner
        try:
            owner = await db.get(User, store.owner_id)
            if owner and owner.email:
                owner_name = f"{owner.first_name} {owner.last_name}".strip() or owner.email
                html = EmailTemplates.get_store_payment_success(
                    owner_name=owner_name,
                    store_name=store.name,
                    amount=int(paid_amount),
                    transaction_id=transactionId,
                    frontend_url=FRONTEND_URL,
                )
                send_email_background(
                    owner.email,
                    f"Paiement confirmé – Boutique « {store.name} »",
                    html,
                )
        except Exception as mail_err:
            logger.warning(f"Could not send activation email: {mail_err}")

        return RedirectResponse(f"{FRONTEND_URL}/paiement/succes?store_id={store.id}")

    except HTTPException:
        return RedirectResponse(f"{FRONTEND_URL}/paiement/erreur?reason=server_error")
    except Exception as e:
        logger.error(f"MonCash callback error: {e}")
        return RedirectResponse(f"{FRONTEND_URL}/paiement/erreur?reason=server_error")
