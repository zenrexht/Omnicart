from pydantic import BaseModel
from typing import List, Optional
from models import Store
import math


class Location(BaseModel):
    """Customer delivery location"""
    latitude: float
    longitude: float
    address: Optional[str] = None


class DeliveryItem(BaseModel):
    """Item in cart for delivery calculation"""
    product_id: str
    quantity: int
    weight_lb: float = 0.5  # Default weight in pounds


class CalculationRequest(BaseModel):
    """Request to calculate delivery fees"""
    store_id: str
    items: List[DeliveryItem]
    location: Location

class MixedDeliveryItem(BaseModel):
    """Item in cart for mixed delivery calculation"""
    product_id: str
    quantity: int
    weight_lb: float = 0.5
    selected_mode: str # e.g. "STORE_DELIVERY", "EXPRESS", "PICKUP"

class MixedCalculationRequest(BaseModel):
    """Request to calculate exact total fee for mixed delivery modes"""
    store_id: str
    items: List[MixedDeliveryItem]
    location: Location


class DeliveryOption(BaseModel):
    id: str
    name: str
    price: float
    type: str
    estimated_days: Optional[int] = None
    estimated_time: Optional[str] = None
    disabled:        Optional[bool] = False  # True = hors zone / non disponible
    details:         Optional[dict] = None

class CalculationResponse(BaseModel):
    """Response with calculated delivery fee"""
    delivery_fee: float
    distance_km: float
    total_weight_lb: float
    is_eligible: bool
    message: Optional[str] = None
    breakdown: List[str] = []
    carrier_fee: Optional[float] = None
    options: List[DeliveryOption] = []


def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate distance between two coordinates using Haversine formula
    Returns distance in kilometers
    """
    # Radius of Earth in kilometers
    R = 6371.0
    
    # Convert to radians
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    # Differences
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    # Haversine formula
    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    c = 2 * math.asin(math.sqrt(a))
    
    distance = R * c
    return distance


def calculate_delivery_fees(
    store: Store,
    cart_items: List[DeliveryItem],
    products_map: dict, # {product_id: Product}
    customer_location: Location
) -> CalculationResponse:
    # Get store coordinates
    has_coords = store.coordinates and 'lat' in store.coordinates and ('lon' in store.coordinates or 'lng' in store.coordinates)
    
    if not cart_items:
        return CalculationResponse(
            delivery_fee=0.0,
            distance_km=0.0,
            total_weight_lb=0.0,
            is_eligible=True,
            message="Aucun article à livrer (Retrait uniquement)",
            options=[DeliveryOption(id="pickup", name="Retrait en boutique", price=0.0, type="PICKUP", estimated_days=0)]
        )

    if not has_coords:
        return CalculationResponse(
            delivery_fee=0.0,
            distance_km=0.0,
            total_weight_lb=0.0,
            is_eligible=False,
            message="Le vendeur n'a pas configuré l'adresse exacte (GPS) de sa boutique."
        )

    # Coordonnées client manquantes ou approximatives (valeur par défaut Port-au-Prince)
    PAP_LAT, PAP_LON = 18.5392, -72.3350
    _lat = customer_location.latitude  or 0
    _lon = customer_location.longitude or 0
    _is_default_coords = (
        not customer_location.latitude or not customer_location.longitude
        or (abs(_lat - PAP_LAT) < 0.001 and abs(_lon - PAP_LON) < 0.001)
    )

    if not customer_location.latitude or not customer_location.longitude:
        return CalculationResponse(
            delivery_fee=0.0,
            distance_km=0.0,
            total_weight_lb=0.0,
            is_eligible=False,
            message="Vos coordonnées de livraison sont manquantes. Ajoutez une adresse précise.",
            is_estimated=True,
        )
    
    store_lat = float(store.coordinates['lat'])
    store_lon = float(store.coordinates.get('lon', store.coordinates.get('lng')))

    # Calculate distance
    distance_km = calculate_distance(
        store_lat, store_lon,
        customer_location.latitude, customer_location.longitude
    )

    # Si les coordonnées client sont approximatives (Port-au-Prince par défaut),
    # utiliser une distance conservatrice pour éviter de montrer faussement GRATUIT
    if _is_default_coords and distance_km < 5.0:
        distance_km = 30.0  # distance conservatrice par défaut
    
    # Get Global Store Parameters
    delivery_criteria = store.delivery_criteria or {}
    max_distance = float(delivery_criteria.get('max_distance_km', 0.0))
    
    # Store Rates
    per_km_fee = float(delivery_criteria.get('price_per_km', 10.0))
    per_lb_fee = float(delivery_criteria.get('price_per_lb', 5.0))
    
    # Zone Radii
    free_delivery_radius = float(delivery_criteria.get('free_delivery_radius', delivery_criteria.get('free_delivery_radius_km', 0.0)))
    marketing_zone_radius = float(delivery_criteria.get('marketing_zone_radius', delivery_criteria.get('marketing_zone_radius_km', 0.0)))
    
    # Global Check — hors zone de livraison
    if max_distance > 0 and distance_km > max_distance:
        # Retourner un tarif indicatif (pas 0!) pour que le frontend affiche
        # "Hors zone" clairement plutôt que "GRATUIT"
        return CalculationResponse(
            delivery_fee=999.0,          # valeur sentinelle → frontend affiche "Hors zone"
            distance_km=distance_km,
            total_weight_lb=0.0,
            is_eligible=False,
            message=f"Livraison non disponible — adresse hors zone ({distance_km:.1f} km, max {max_distance} km). Contactez le vendeur.",
            options=[
                DeliveryOption(
                    id="out_of_range",
                    name="⚠️ Hors zone de livraison",
                    price=999.0,
                    type="UNAVAILABLE",
                    estimated_days=0,
                    disabled=True,
                )
            ]
        )

    total_weight = 0.0
    
    # Calculate Total Weight
    for item in cart_items:
        p = products_map.get(item.product_id)
        if p:
            # Get weight: check delivery_settings['weight'] first, then specs['weight_lb']
            ds = p.delivery_settings or {}
            specs = p.specifications or {}
            # Use 0.5 as default if not found or is 0
            weight_val = ds.get('weight')
            if not weight_val:
                weight_val = specs.get('weight_lb', 0.5)
            
            total_weight += float(weight_val or 0.5) * item.quantity

    # Calculate Subtotal for this store
    subtotal = 0.0
    for item in cart_items:
        p = products_map.get(item.product_id)
        if p:
            subtotal += float(p.price) * item.quantity

    # Check for free delivery threshold
    free_threshold = float(delivery_criteria.get('free_delivery_threshold', 0.0))
    is_free_via_threshold = free_threshold > 0 and subtotal >= free_threshold

    # Determine Delivery Type from first item
    shipping_type = "STORE_STANDARD"
    if cart_items:
        p1 = products_map.get(cart_items[0].product_id)
        if p1 and p1.delivery_settings:
            shipping_type = p1.delivery_settings.get("type", "STORE_STANDARD")

    options = []
    breakdown = []
    
    # 6. Check for Pickup availability
    all_allow_pickup = True
    if not cart_items:
        all_allow_pickup = False
    else:
        for item in cart_items:
            p = products_map.get(item.product_id)
            if not p:
                all_allow_pickup = False
                break
            # Check allowed_delivery_types (JSON list) or delivery_settings (dict)
            can_pickup = False
            if p.allowed_delivery_types and "PICKUP" in p.allowed_delivery_types:
                can_pickup = True
            elif p.delivery_settings:
                # Handle both boolean and string "true"
                allow_val = p.delivery_settings.get("allow_pickup")
                if allow_val is True or str(allow_val).lower() == "true":
                    can_pickup = True
                
            if not can_pickup:
                all_allow_pickup = False
                break

    if all_allow_pickup:
        options.append(DeliveryOption(
            id="pickup",
            name="Retrait en boutique (Pickup)",
            price=0.0,
            type="PICKUP",
            estimated_days=0
        ))

    final_fee = 0.0
    carrier_fee = None
    
    # Logical check for 2. Gratuit Zone Proche
    if shipping_type == "STORE_FREE_ZONE":
        if distance_km <= free_delivery_radius:
            options.append(DeliveryOption(
                id="seller_free",
                name=f"Livraison Gratuite par {store.name}",
                price=0.0,
                type="SELLER",
                estimated_days=1,
                estimated_time=delivery_criteria.get("std_delivery_time", "1 jour")
            ))
            final_fee = 0.0
            breakdown.append(f"Zone Proche: Gratuite ({distance_km:.1f}km <= {free_delivery_radius}km)")
        else:
            # Fallback to STORE_STANDARD
            shipping_type = "STORE_STANDARD"

    # Logical check for 1. Standard Boutique
    if shipping_type == "STORE_STANDARD":
        weight_fee = total_weight * per_lb_fee
        chargeable_distance = max(0, distance_km - free_delivery_radius)
        distance_fee = chargeable_distance * per_km_fee
        
        std_fee = weight_fee + distance_fee
        
        # Get custom standard delivery time or use default
        std_time = delivery_criteria.get("std_delivery_time", "1 à 3 jours")
        
        options.append(DeliveryOption(
            id="seller_std",
            name=f"Livraison Standard par {store.name}",
            price=round(std_fee, 2),
            type="SELLER",
            estimated_days=2,
            estimated_time=std_time
        ))
        
        final_fee = std_fee
        breakdown.append(f"Poids: {weight_fee:.2f} HTG, Distance: {distance_fee:.2f} HTG")

    # Logical check for 4. Transporteur (Offert)
    if shipping_type in ["CARRIER_MARKETING", "moresure_free"]:
        provider_name = "MoreSure" if shipping_type == "moresure_free" else "Transporteur"
        if distance_km <= marketing_zone_radius:
            # Obtenir le vrai tarif Sure More
            sm_rates = calculate_carrier_rates(total_weight, distance_km)
            sm_fee   = sm_rates[0]["price"] if sm_rates else 0.0

            # Contribution boutique (% du tarif Sure More pris en charge par la boutique)
            contribution_pct = float(
                delivery_criteria.get("marketing_zone_contribution_pct",
                delivery_criteria.get("store_contribution_pct", 0))
            )
            contribution_pct = max(0.0, min(100.0, contribution_pct))
            store_covers     = round(sm_fee * contribution_pct / 100, 2)
            client_pays      = round(max(0.0, sm_fee - store_covers), 2)

            options.append(DeliveryOption(
                id=f"{provider_name.lower()}_marketing",
                name=f"{provider_name}"
                     + (f" (offert -{int(contribution_pct)}%)" if contribution_pct > 0 else " (Standard)"),
                price=client_pays,   # ce que le client paie
                type="MORESURE" if provider_name == "MoreSure" else "CARRIER",
                estimated_days=1,
                estimated_time=delivery_criteria.get("std_delivery_time", "1 à 3 jours"),
                details={
                    "carrier_fee":       sm_fee,        # tarif réel Sure More
                    "store_contribution": store_covers,  # part boutique
                    "contribution_pct":  contribution_pct,
                    "carrier_name":      provider_name,
                }
            ))
            final_fee = client_pays
            breakdown.append(
                f"{provider_name}: {sm_fee:.2f} HTG | boutique couvre {contribution_pct:.0f}% "
                f"({store_covers:.2f} HTG) | client paie {client_pays:.2f} HTG"
            )
        else:
            # Hors zone → client paie le plein tarif Sure More
            shipping_type = "moresure_client" if shipping_type == "moresure_free" else "CARRIER_PAID"

    # Logical check for 3. Transporteur (Payant)
    if shipping_type in ["CARRIER_PAID", "moresure_client"]:
        provider_name = "MoreSure" if shipping_type == "moresure_client" else "Transporteur"
        rates = calculate_carrier_rates(total_weight, distance_km)
        
        if rates:
            rates.sort(key=lambda x: x["price"])
            for rate in rates:
                options.append(DeliveryOption(
                    id=f"{provider_name.lower()}_{rate['service_code'].lower()}",
                    name=f"{provider_name} - {rate['service_name']}",
                    price=rate["price"],
                    type="MORESURE" if provider_name == "MoreSure" else "CARRIER",
                    estimated_days=rate["estimated_days"]
                ))
            
            final_fee = rates[0]["price"]
            carrier_fee = final_fee
            breakdown.append(f"{provider_name} Dynamique: {len(rates)} options disponibles")

    # 7. Check for Express Delivery (Store-managed)
    # PREREQUISITE: Standard delivery must be configured (price_per_lb > 0 AND price_per_km defined)
    std_is_configured = (
        float(delivery_criteria.get("price_per_lb", 0)) > 0
        and "price_per_km" in delivery_criteria
    )
    allow_express_flag = delivery_criteria.get("allow_express")
    allow_express = (allow_express_flag is True or str(allow_express_flag).lower() == "true") and std_is_configured

    if allow_express:
        # Extract express settings (mirrors standard)
        e_marketing_zone = float(delivery_criteria.get("express_marketing_zone_radius", 0.0))
        e_per_lb = float(delivery_criteria.get("express_price_per_lb", 75.0))
        e_per_km = float(delivery_criteria.get("express_price_per_km", 0.0))
        e_free_radius = float(delivery_criteria.get("express_free_delivery_radius", 0.0))
        e_free_threshold = float(delivery_criteria.get("express_free_delivery_threshold", 0.0))
        e_max_dist = float(delivery_criteria.get("express_max_distance_km", 0.0))
        
        # Check distance eligibility
        if e_max_dist == 0 or distance_km <= e_max_dist:
            # Express Calculation Logic
            e_is_free = False
            if e_free_threshold > 0 and subtotal >= e_free_threshold:
                e_is_free = True
            elif distance_km <= e_free_radius:
                e_is_free = True
            elif distance_km <= e_marketing_zone:
                e_is_free = True
            
            if e_is_free:
                express_price = 0.0
            else:
                weight_fee = total_weight * e_per_lb
                chargeable_distance = max(0, distance_km - e_free_radius)
                distance_fee = chargeable_distance * e_per_km
                # Note: We use 150 as default base price for express if marketing zone exceeded
                express_price = 150.0 + weight_fee + distance_fee
            
            # Global override also applies
            if is_free_via_threshold:
                express_price = 0.0
                
            # Get custom express delivery time or use default
            exp_time = delivery_criteria.get("express_delivery_time", "1 à 24H")
                
            options.append(DeliveryOption(
                id="express",
                name=f"Livraison Express (24h) - {store.name}",
                price=round(express_price, 2),
                type="EXPRESS",
                estimated_days=1,
                estimated_time=exp_time
            ))
            breakdown.append(f"Express calculé: {express_price:.2f} HTG (Zone Marketing {e_marketing_zone}km)")
    
    # Global Override for Free Delivery Threshold
    if is_free_via_threshold:
        final_fee = 0.0
        # If we have options, set them all to 0 or prioritize a free one
        for opt in options:
            opt.price = 0.0
        breakdown.append(f"Seuil de livraison gratuite atteint (>= {free_threshold} HTG)")
    
    return CalculationResponse(
        delivery_fee=round(final_fee, 2),
        distance_km=round(distance_km, 2),
        total_weight_lb=round(total_weight, 2),
        is_eligible=True,
        message="Calcul terminé",
        breakdown=breakdown,
        carrier_fee=carrier_fee,
        options=options
    )

def calculate_carrier_rates(weight_lb: float, distance_km: float) -> List[dict]:
    """
    Obtient les tarifs Sure More depuis l'API TransporteurPro (endpoint /platform-rate).
    Retombe sur le calcul local si l'API est indisponible.
    """
    import os, httpx

    tp_url   = os.getenv("TRANSPORTEUR_API_URL", "http://localhost:8004")
    admin_key = os.getenv("TRANSPORTEUR_ADMIN_KEY", "")

    rates = []

    try:
        resp = httpx.get(
            f"{tp_url}/api/shipping/platform-rate",
            params={"distance_km": distance_km, "weight_lb": weight_lb, "urgency": "normal"},
            headers={"X-Admin-Key": admin_key},
            timeout=4.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            std_price = data["fee"]
        else:
            raise ValueError(f"HTTP {resp.status_code}")

        # Express : appel séparé
        resp_exp = httpx.get(
            f"{tp_url}/api/shipping/platform-rate",
            params={"distance_km": distance_km, "weight_lb": weight_lb, "urgency": "express"},
            headers={"X-Admin-Key": admin_key},
            timeout=4.0,
        )
        exp_price = resp_exp.json()["fee"] if resp_exp.status_code == 200 else std_price * 1.5

    except Exception:
        # Fallback local si Sure More indisponible
        std_price = 150 + (weight_lb * 25) + (distance_km * 10)
        exp_price = 300 + (weight_lb * 40) + (distance_km * 15)

    rates.append({
        "service_name":  "Sure More Standard",
        "service_code":  "STD",
        "price":         round(std_price, 2),
        "currency":      "HTG",
        "estimated_days": 2,
    })
    rates.append({
        "service_name":  "Sure More Express",
        "service_code":  "EXP",
        "price":         round(exp_price, 2),
        "currency":      "HTG",
        "estimated_days": 1,
    })

    return rates


def calculate_mixed_delivery_fees(
    store: Store,
    cart_items: List[MixedDeliveryItem],
    products_map: dict,
    customer_location: Location
) -> CalculationResponse:
    """
    Calcule le coût total exact d'expédition pour une commande mixte dans une même boutique.
    Règles:
    - Les articles avec PICKUP coûtent 0 en livraison.
    - S'il y a des articles en STANDARD et des articles en EXPRESS, on calcule séparément les frais pour chaque groupe puis on additionne.
    - S'il y a plusieurs articles avec le *même* mode (ex: STANDARD), ils sont groupés (on additionne leurs poids) pour un seul calcul de base + poids.
    """
    has_coords = store.coordinates and 'lat' in store.coordinates and ('lon' in store.coordinates or 'lng' in store.coordinates)
    
    if not cart_items:
        return CalculationResponse(delivery_fee=0.0, distance_km=0.0, total_weight_lb=0.0, is_eligible=True, options=[])

    if not has_coords or not customer_location.latitude or not customer_location.longitude:
         return CalculationResponse(delivery_fee=0.0, distance_km=0.0, total_weight_lb=0.0, is_eligible=False, message="Coordonnées manquantes.")
         
    store_lat = float(store.coordinates['lat'])
    store_lon = float(store.coordinates.get('lon', store.coordinates.get('lng')))
    distance_km = calculate_distance(store_lat, store_lon, customer_location.latitude, customer_location.longitude)
    
    delivery_criteria = store.delivery_criteria or {}
    max_distance = float(delivery_criteria.get('max_distance_km', 0.0))
    if max_distance > 0 and distance_km > max_distance:
        return CalculationResponse(
            delivery_fee=999.0,   # sentinelle → jamais GRATUIT
            distance_km=distance_km, total_weight_lb=0.0, is_eligible=False,
            message=f"Livraison non disponible ({distance_km:.1f} km, max {max_distance} km)",
            options=[DeliveryOption(id="out_of_range", name="⚠️ Hors zone de livraison",
                                    price=999.0, type="UNAVAILABLE", disabled=True)]
        )
         
    # Group items by selected mode
    # For Buymorelast, options are basically "STORE_DELIVERY" (Standard) and "EXPRESS"
    items_by_mode = {}
    total_store_subtotal = 0.0
    overall_weight = 0.0
    
    for item in cart_items:
        mode = item.selected_mode
        if not mode:
            mode = "STORE_DELIVERY" # default
            
        p = products_map.get(item.product_id)
        if not p: continue
        
        ds = p.delivery_settings or {}
        specs = p.specifications or {}
        weight_val = ds.get('weight') or specs.get('weight_lb', 0.5)
        item_weight = float(weight_val or 0.5) * item.quantity
        
        item_price = float(p.discount_price or p.price) * item.quantity
        total_store_subtotal += item_price
        overall_weight += item_weight
        
        if mode not in items_by_mode:
            items_by_mode[mode] = {"weight": 0.0, "subtotal": 0.0, "items": []}
            
        items_by_mode[mode]["weight"] += item_weight
        items_by_mode[mode]["subtotal"] += item_price
        items_by_mode[mode]["items"].append(item)

    # Check for global free delivery
    free_threshold = float(delivery_criteria.get('free_delivery_threshold', 0.0))
    is_free_via_threshold = free_threshold > 0 and total_store_subtotal >= free_threshold
    
    if is_free_via_threshold:
         return CalculationResponse(
             delivery_fee=0.0, distance_km=distance_km, total_weight_lb=overall_weight, 
             is_eligible=True, breakdown=["Seuil de livraison gratuite atteint"]
         )

    total_fee = 0.0
    breakdown = []
    
    # Calculate fee for each group
    for mode, data in items_by_mode.items():
        if mode == "PICKUP":
            continue
            
        group_weight = data["weight"]
        group_subtotal = data["subtotal"]
        
        # 1. Standard
        if mode in ["STORE_DELIVERY", "SELLER"]:
            per_km_fee = float(delivery_criteria.get('price_per_km', 10.0))
            per_lb_fee = float(delivery_criteria.get('price_per_lb', 5.0))
            free_delivery_radius = float(delivery_criteria.get('free_delivery_radius', delivery_criteria.get('free_delivery_radius_km', 0.0)))
            
            if distance_km <= free_delivery_radius:
                fee = 0.0
                breakdown.append("Standard: Zone Proche (Gratuit)")
            else:
                weight_fee = group_weight * per_lb_fee
                chargeable_distance = max(0, distance_km - free_delivery_radius)
                distance_fee = chargeable_distance * per_km_fee
                fee = weight_fee + distance_fee
                breakdown.append(f"Standard: {fee:.2f} HTG")
            total_fee += fee
            
        # 2. Express
        elif mode == "EXPRESS":
            e_marketing_zone = float(delivery_criteria.get("express_marketing_zone_radius", 0.0))
            e_per_lb = float(delivery_criteria.get("express_price_per_lb", 75.0))
            e_per_km = float(delivery_criteria.get("express_price_per_km", 0.0))
            e_free_radius = float(delivery_criteria.get("express_free_delivery_radius", 0.0))
            e_free_threshold = float(delivery_criteria.get("express_free_delivery_threshold", 0.0))
            
            e_is_free = False
            if e_free_threshold > 0 and group_subtotal >= e_free_threshold:
                e_is_free = True
            elif distance_km <= e_free_radius or distance_km <= e_marketing_zone:
                e_is_free = True
                
            if e_is_free:
                fee = 0.0
                breakdown.append("Express: Gratuit (Zone ou Seuil)")
            else:
                weight_fee = group_weight * e_per_lb
                chargeable_distance = max(0, distance_km - e_free_radius)
                distance_fee = chargeable_distance * e_per_km
                fee = 150.0 + weight_fee + distance_fee # Base Express cost
                breakdown.append(f"Express: {fee:.2f} HTG")
            total_fee += fee
            
        # 3. Carrier (Simplified for now - can be expanded if needed)
        elif mode in ["TRANSPORT", "CARRIER"]:
             rates = calculate_carrier_rates(group_weight, distance_km)
             if rates:
                 fee = rates[0]["price"]
                 total_fee += fee
                 breakdown.append(f"Transporteur: {fee:.2f} HTG")

    return CalculationResponse(
        delivery_fee=round(total_fee, 2),
        distance_km=round(distance_km, 2),
        total_weight_lb=round(overall_weight, 2),
        is_eligible=True,
        breakdown=breakdown
    )
