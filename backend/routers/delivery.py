import math
import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select, col

from database import get_session
from models import Store, Product
from delivery_logic import (
    CalculationRequest, CalculationResponse, calculate_delivery_fees,
    MixedCalculationRequest, calculate_mixed_delivery_fees,
)

router = APIRouter(prefix="/delivery", tags=["delivery"])


@router.post("/calculate", response_model=CalculationResponse)
async def calculate_fee(
    request: CalculationRequest,
    session: Session = Depends(get_session)
):
    """
    Calculate delivery fee for a specific store and cart items.
    Handling: STORE_STANDARD, STORE_FREE_ZONE, CARRIER_PAID, CARRIER_MARKETING
    """
    # 1. Fetch Store
    store = await session.get(Store, request.store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
        
    # 2. Fetch Products
    product_ids = [item.product_id for item in request.items]
    statement = select(Product).where(col(Product.id).in_(product_ids))
    products = (await session.exec(statement)).all()
    products_map = {p.id: p for p in products}

    # 3. Calculate Aggregates
    total_weight = 0.0
    for item in request.items:
        p = products_map.get(item.product_id)
        if p and p.delivery_settings:
             w = float(p.delivery_settings.get("weight", 0.0))
             total_weight += w * item.quantity

    # 4. Calculate Distance is handled inside delivery_logic.py
    
    # 5. Calculate
    try:
        result = calculate_delivery_fees(store, request.items, products_map, request.location)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Calculation error: {str(e)}")


@router.post("/calculate-mixed", response_model=CalculationResponse)
async def calculate_mixed_fee(
    request: MixedCalculationRequest,
    session: Session = Depends(get_session)
):
    """
    Calculate mixed delivery fee for a specific store and cart items 
    based on individual delivery mode selections.
    """
    # 1. Fetch Store
    store = await session.get(Store, request.store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
        
    # 2. Fetch Products
    product_ids = [item.product_id for item in request.items]
    statement = select(Product).where(col(Product.id).in_(product_ids))
    products = (await session.exec(statement)).all()
    products_map = {p.id: p for p in products}
    
    # 3. Calculate Mix Fees
    try:
        result = calculate_mixed_delivery_fees(store, request.items, products_map, request.location)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Mixed calculation error: {str(e)}")


# ── Transporteur quote proxy ──────────────────────────────────────────────────

class TransportQuoteRequest(BaseModel):
    store_id:  str
    latitude:  float
    longitude: float
    urgency:   str   = "normal"   # "normal" | "express"
    items:     Optional[list] = None  # liste d'items avec weight_lb pour calcul du poids


@router.post("/calculate-transport")
async def calculate_transport_fee(
    req: TransportQuoteRequest,
    session: Session = Depends(get_session),
):
    """
    Calcule le prix de livraison via TransporteurPro.
    Mesure la distance store → client, puis appelle /api/shipping/quote.
    """
    import httpx

    store = await session.get(Store, req.store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")

    # Distance brute Haversine store → client (même calcul que delivery_logic.py)
    distance_km: Optional[float] = None      # distance brute pour contrôle de zone
    distance_km_road: Optional[float] = None # distance × 1.3 pour la tarification
    if store.coordinates:
        s_lat = store.coordinates.get("lat", 0)
        s_lng = store.coordinates.get("lon") or store.coordinates.get("lng", 0)
        if s_lat and s_lng:
            R = 6371
            phi1, phi2 = math.radians(s_lat), math.radians(req.latitude)
            a = (math.sin((req.latitude - s_lat) * math.pi / 360) ** 2
                 + math.cos(phi1) * math.cos(phi2)
                 * math.sin((req.longitude - s_lng) * math.pi / 360) ** 2)
            distance_km      = round(2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)
            distance_km_road = round(distance_km * 1.3, 1)

    TRANSPORTEUR_URL   = os.getenv("TRANSPORTEUR_API_URL",   "http://localhost:8004")
    TRANSPORTEUR_ADMIN = os.getenv("TRANSPORTEUR_ADMIN_KEY", "")
    TRANSPORTEUR_NAME  = os.getenv("TRANSPORTEUR_NAME", "Sure More")

    # Vérifier max_distance_km du store sur la distance BRUTE (cohérent avec Standard)
    max_store_dist = float((store.delivery_criteria or {}).get("max_distance_km", 0))
    if max_store_dist > 0 and (distance_km or 0) > max_store_dist:
        return {
            "fee":          999.0,
            "distance_km":  distance_km or 0,
            "urgency":      req.urgency,
            "out_of_range": True,
            "available":    False,
            "carrier_name": TRANSPORTEUR_NAME,
            "currency":     "HTG",
            "message":      f"Hors zone — {distance_km:.1f} km dépasse la limite de {max_store_dist:.0f} km",
        }

    # Calcul poids total des items
    total_weight_lb = sum(
        float(getattr(item, 'weight_lb', 0) or 0) for item in (req.items or [])
    ) or 0.5  # défaut 0.5 lb si non renseigné

    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            # Appel à l'endpoint tarifaire PLATEFORME (taux uniformes, pas par livreur)
            resp = await client.get(
                f"{TRANSPORTEUR_URL}/api/shipping/platform-rate",
                params={
                    "distance_km": distance_km_road or 0,  # tarif sur distance routière
                    "weight_lb":   total_weight_lb,
                    "urgency":     req.urgency,
                },
                headers={"X-Admin-Key": TRANSPORTEUR_ADMIN},
            )
            resp.raise_for_status()
            data = resp.json()

            # Vérifier max_distance_km du transporteur (si configuré via env)
            out_of_range = False
            max_tp_dist  = float(os.getenv("TRANSPORTEUR_MAX_DISTANCE_KM", "0"))
            if max_tp_dist > 0 and (distance_km or 0) > max_tp_dist:
                out_of_range = True

            return {
                "fee":           data["fee"],
                "base":          data.get("base", 0),
                "distance_km":   distance_km or data.get("distance_km", 0),
                "urgency":       data.get("urgency", req.urgency),
                "delivery_time": "1 à 2 jours" if req.urgency == "express" else "2 à 4 jours",
                "out_of_range":  out_of_range,
                "currency":      data.get("currency", "HTG"),
                "available":     True,
                "carrier_name":  TRANSPORTEUR_NAME,
                "allow_express": True,
            }
    except Exception:
        # Fallback : tarifs locaux si Sure More inaccessible
        base    = 200.0
        per_km  = 50.0
        per_lb  = 25.0
        min_fee = 300.0
        fee = base + per_km * (distance_km_road or 0) + per_lb * total_weight_lb
        if req.urgency == "express":
            fee *= 1.5
        fee = max(fee, min_fee)
        return {
            "fee":           round(fee, 2),
            "base":          base,
            "distance_km":   distance_km or 0,
            "urgency":       req.urgency,
            "delivery_time": "1 à 2 jours" if req.urgency == "express" else "2 à 4 jours",
            "out_of_range":  False,
            "currency":      "HTG",
            "available":     True,
            "carrier_name":  TRANSPORTEUR_NAME,
            "allow_express": True,
        }
