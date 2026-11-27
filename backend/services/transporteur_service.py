"""
Passerelle vers le service TransporteurPro (port 8004).
Le backend principal appelle ce service pour créer/activer des missions de livraison.
"""
import os
import logging
from typing import Optional

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

TRANSPORTEUR_URL   = os.getenv("TRANSPORTEUR_API_URL", "http://localhost:8004")
TRANSPORTEUR_KEY   = os.getenv("TRANSPORTEUR_ADMIN_KEY", "admin-secret-change-me")

_ADMIN_HEADERS = {"X-Admin-Key": TRANSPORTEUR_KEY}


async def create_shipping_mission(
    *,
    order_ref:       str,
    store_name:      Optional[str],
    sender_name:     str,
    sender_phone:    Optional[str] = None,
    from_address:    str,
    from_lat:        Optional[float] = None,
    from_lng:        Optional[float] = None,
    recipient_name:  str,
    recipient_phone: Optional[str] = None,
    to_address:      str,
    to_lat:          Optional[float] = None,
    to_lng:          Optional[float] = None,
    distance_km:     Optional[float] = None,
    fee:             float = 0.0,
    urgency:         str = "normal",
    notes:           Optional[str] = None,
    product_info:    Optional[dict] = None,
    total_weight_lb: Optional[float] = None,
    mission_type:    Optional[str]   = None,  # "delivery" | "return"
    initial_status:  Optional[str]   = None,  # "ready" | "available"
) -> Optional[dict]:
    """
    Crée une mission sur TransporteurPro (statut initial : waiting).
    Retourne le dict mission ou None si le service est indisponible.
    """
    payload = {
        "order_ref":    order_ref,
        "store_name":   store_name,
        "from_name":    sender_name,
        "from_address": from_address,
        "to_name":      recipient_name,
        "to_address":   to_address,
        "fee":          fee,
        "urgency":      urgency,
    }
    if from_lat is not None:     payload["from_lat"]       = from_lat
    if from_lng is not None:     payload["from_lng"]       = from_lng
    if to_lat is not None:       payload["to_lat"]         = to_lat
    if to_lng is not None:       payload["to_lng"]         = to_lng
    if distance_km is not None:  payload["distance_km"]    = distance_km
    if notes:                    payload["notes"]          = notes
    if product_info:                    payload["product_info"]    = product_info
    if total_weight_lb is not None:     payload["total_weight_lb"] = total_weight_lb
    if mission_type:                    payload["mission_type"]    = mission_type
    if initial_status:                  payload["initial_status"]  = initial_status

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                f"{TRANSPORTEUR_URL}/api/missions/internal/create",
                json=payload,
                headers=_ADMIN_HEADERS,
            )
            resp.raise_for_status()
            data = resp.json()
            logger.info(f"Mission transporteur créée : {data.get('id')} pour commande {order_ref}")
            return data
    except httpx.HTTPStatusError as e:
        logger.error(f"Transporteur API HTTP {e.response.status_code}: {e.response.text}")
    except httpx.RequestError as e:
        logger.error(f"Transporteur API inaccessible : {e}")
    return None


async def make_mission_available(mission_id: str) -> Optional[dict]:
    """
    Passe une mission au statut available (visible par les livreurs mobiles).
    Retourne le dict mission mis à jour ou None si échec.
    """
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                f"{TRANSPORTEUR_URL}/api/missions/internal/{mission_id}/make-available",
                headers=_ADMIN_HEADERS,
            )
            resp.raise_for_status()
            data = resp.json()
            logger.info(f"Mission {mission_id} mise AVAILABLE")
            return data
    except httpx.HTTPStatusError as e:
        logger.error(f"Transporteur make-available HTTP {e.response.status_code}: {e.response.text}")
    except httpx.RequestError as e:
        logger.error(f"Transporteur API inaccessible pour make-available : {e}")
    return None


async def cancel_mission(mission_id: str) -> bool:
    """Annule une mission TransporteurPro depuis le backend principal (X-Admin-Key).
    Non-bloquant : retourne False si le service est indisponible.
    """
    if not mission_id:
        return False
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                f"{TRANSPORTEUR_URL}/api/missions/internal/{mission_id}/cancel",
                headers=_ADMIN_HEADERS,
            )
            if resp.status_code in (200, 404):
                logger.info(f"Mission {mission_id} annulée via TransporteurPro")
                return True
            resp.raise_for_status()
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        logger.warning(f"Impossible d'annuler la mission {mission_id}: {e}")
    return False


async def get_mission_status(mission_id: str) -> Optional[dict]:
    """Récupère le statut actuel d'une mission via l'endpoint interne (X-Admin-Key)."""
    if not mission_id:
        return None
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                f"{TRANSPORTEUR_URL}/api/missions/internal/{mission_id}",
                headers=_ADMIN_HEADERS,
            )
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            return resp.json()
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        logger.warning(f"Impossible de récupérer le statut mission {mission_id}: {e}")
    return None
