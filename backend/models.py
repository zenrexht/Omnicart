from __future__ import annotations
from sqlmodel import SQLModel, Field, Relationship, JSON
from sqlalchemy import Column, Text
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import relationship as sa_rel
from typing import Optional, List, Dict
from datetime import datetime, timezone
from enum import Enum
import uuid

# ================= ENUMS =================
class RoleType(str, Enum):
    CLIENT   = "CLIENT"
    SELLER   = "SELLER"
    SUPPLIER = "SUPPLIER"
    ARTISAN  = "ARTISAN"
    DRIVER   = "DRIVER"
    LIVREUR  = "LIVREUR"
    ADMIN    = "ADMIN"

class StoreType(str, Enum):
    SELLER = "SELLER"
    SUPPLIER = "SUPPLIER"
    ARTISAN = "ARTISAN"

class StoreStatus(str, Enum):
    DRAFT = "DRAFT"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    PENDING_KYC = "PENDING_KYC"       # KYC soumis, en attente de vérification
    ACTIVE = "ACTIVE"
    VACATION = "VACATION"   # mis en pause volontairement par le vendeur
    SUSPENDED = "SUSPENDED" # suspendu par l'admin
    CLOSED = "CLOSED"
    REJECTED = "REJECTED"
    REJECTED_KYC = "REJECTED_KYC"     # KYC rejeté, resoumission possible

class ProductType(str, Enum):
    PHYSICAL = "PHYSICAL"
    DIGITAL = "DIGITAL"
    SERVICE = "SERVICE"
    WHOLESALE = "WHOLESALE"

class ProductStatus(str, Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    OUT_OF_STOCK = "OUT_OF_STOCK"
    ARCHIVED = "ARCHIVED"

class OrderStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    CONFIRMED = "CONFIRMED"
    PREPARING = "PREPARING"
    READY = "READY"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    REFUNDED = "REFUNDED"
    RETURN_REQUESTED = "RETURN_REQUESTED"
    DISPUTE = "DISPUTE"
    DISPUTE_RESOLVED = "DISPUTE_RESOLVED"
    SCHEDULED = "SCHEDULED"
    IN_PROGRESS = "IN_PROGRESS"
    RESCHEDULED = "RESCHEDULED"
    SATISFIED = "SATISFIED"  # Client clicks satisfied, triggers fund release

class WalletTransactionType(str, Enum):
    CREDIT = "CREDIT"
    DEBIT = "DEBIT"

class WalletTransactionReason(str, Enum):
    SALE_RELEASE     = "SALE_RELEASE"       # Fonds vente libérés au vendeur
    DELIVERY_FEE     = "DELIVERY_FEE"       # Frais port libérés au vendeur
    REFUND_CLIENT    = "REFUND_CLIENT"      # Remboursement client
    REFUND_SELLER    = "REFUND_SELLER"      # Débit vendeur lors d'un retour (fonds déjà libérés)
    DISPUTE_HOLD     = "DISPUTE_HOLD"       # Fonds bloqués litige
    DISPUTE_RESOLVED = "DISPUTE_RESOLVED"   # Litige résolu (vendeur ou client)
    PARTIAL_CANCEL   = "PARTIAL_CANCEL"     # Annulation partielle
    COMMISSION       = "COMMISSION"         # Commission plateforme
    WITHDRAWAL       = "WITHDRAWAL"         # Retrait de fonds
    WITHDRAWAL_REVERSAL = "WITHDRAWAL_REVERSAL"  # Remboursement retrait rejeté

class DeliveryStatus(str, Enum):
    PENDING             = "PENDING"
    PREPARING           = "PREPARING"            # Vendeur a préparé — en attente du livreur Sure More
    SCHEDULED           = "SCHEDULED"            # Service : créneau confirmé
    IN_PROGRESS         = "IN_PROGRESS"          # Service : en cours de réalisation
    SHIPPED             = "SHIPPED"              # En transit (livreur en route / vendeur expédié)
    DELIVERED           = "DELIVERED"            # Livré au client
    DELIVERY_CONFIRMED  = "DELIVERY_CONFIRMED"   # Client a confirmé réception (alias de COMPLETED)
    COMPLETED           = "COMPLETED"            # Fonds libérés — statut terminal
    CANCELLED           = "CANCELLED"            # Annulé
    REFUNDED            = "REFUNDED"             # Remboursé — statut terminal


# ── Machine d'état livraison ──────────────────────────────────────────────────
# Transitions autorisées : clé = statut actuel, valeur = ensemble des statuts suivants valides.
# Toute autre transition est rejetée (impossible de revenir en arrière ou de sauter une étape).
DELIVERY_TRANSITIONS: dict[str, set[str]] = {
    "PENDING":            {"PREPARING", "SHIPPED", "SCHEDULED", "CANCELLED"},
    "PREPARING":          {"SHIPPED", "CANCELLED"},
    "SCHEDULED":          {"IN_PROGRESS", "CANCELLED"},
    "IN_PROGRESS":        {"DELIVERED", "CANCELLED"},
    "SHIPPED":            {"DELIVERED"},
    "DELIVERED":          {"COMPLETED", "DELIVERY_CONFIRMED", "REFUNDED"},
    "DELIVERY_CONFIRMED": {"COMPLETED", "REFUNDED"},
    "COMPLETED":          {"REFUNDED"},
    "CANCELLED":          {"REFUNDED"},
    "REFUNDED":           set(),   # terminal — aucune transition possible
}


def can_transition(current: str, target: str) -> bool:
    """Retourne True si la transition current → target est autorisée."""
    c = str(current).split(".")[-1].upper()
    t = str(target).split(".")[-1].upper()
    return t in DELIVERY_TRANSITIONS.get(c, set())

class DeliveryMode(str, Enum):
    STORE_DELIVERY = "STORE_DELIVERY"  # Livraison assurée par la boutique
    TRANSPORT = "TRANSPORT"            # Transporteur externe (MoreSure, coursier)
    PICKUP = "PICKUP"                  # Retrait en boutique par l'acheteur
    EXPRESS = "EXPRESS"               # Livraison express 24h par la boutique

class PaymentMethodType(str, Enum):
    MONCASH = "moncash"
    UNICARTE = "unicarte"
    COINGATE = "coingate"
    WALLET = "wallet"
    CASH_ON_DELIVERY = "cash_on_delivery"

class TransactionStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"
    CANCELLED = "cancelled"


# ================= HELPERS =================
def utc_now():
    return datetime.now(timezone.utc)

def generate_uuid():
    return str(uuid.uuid4())

# ================= MODELS =================
# User is defined below after Store and Order to ensure correct forward reference resolution.


class Category(SQLModel, table=True):
    __tablename__ = "categories"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    name: str
    slug: str = Field(index=True, unique=True, max_length=255)  # max_length required for MySQL indexes
    parent_id: Optional[str] = Field(default=None, foreign_key="categories.id")
    description: Optional[str] = None
    image_url: Optional[str] = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=utc_now)
    
    # Relationships
    products: List[Product] = Relationship(sa_relationship=sa_rel("Product", back_populates="category", uselist=True))


class StoreCategory(str, Enum):
    PRODUCT = "PRODUCT"
    SERVICE = "SERVICE"
    HYBRID = "HYBRID"

class Store(SQLModel, table=True):
    __tablename__ = "stores"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    owner_id: str = Field(foreign_key="users.id")
    store_type: StoreType
    store_category: StoreCategory = Field(default=StoreCategory.PRODUCT)  # New field
    name: str
    slug: str = Field(index=True, unique=True, max_length=255)  # max_length required for MySQL indexes
    description: Optional[str] = Field(default=None, sa_type=Text)
    logo_url: Optional[str] = None
    banner_url: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    country_code: Optional[str] = None
    zip_code: Optional[str] = None
    address_details: Optional[str] = None
    phone: Optional[str] = None
    is_verified: bool = False
    is_omnicart_visited: bool = False    # Badge 1 : visite physique par l'équipe OmniCart
    has_legal_docs: bool = False         # Badge 2 : documents légaux vérifiés
    legal_docs_url: Optional[str] = None
    status: StoreStatus = Field(default=StoreStatus.DRAFT)
    is_paid: bool = False
    subscription_active: bool = False
    subscription_end_date: Optional[datetime] = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    # JSON Fields
    coordinates: Optional[dict] = Field(default=None, sa_type=JSON)
    social_links: Optional[dict] = Field(default=None, sa_type=JSON)
    settings: Optional[dict] = Field(default=None, sa_type=JSON)
    stats: dict = Field(default={"rating": 0, "total_sales": 0, "total_reviews": 0}, sa_type=JSON)
    delivery_criteria: Optional[dict] = Field(default=None, sa_type=JSON)
    service_config: Optional[dict] = Field(default=None, sa_type=JSON)  # New field for service schedules/zones
    proposed_categories: List[str] = Field(default=[], sa_type=JSON)
    approval_data: Optional[dict] = Field(default=None, sa_type=JSON)
    rejection_reason: Optional[str] = None

    # Relationships
    owner: User = Relationship(sa_relationship=sa_rel("User", back_populates="stores", uselist=False))
    products: List[Product] = Relationship(sa_relationship=sa_rel("Product", back_populates="store", uselist=True))

class Product(SQLModel, table=True):
    __tablename__ = "products"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    store_id: str = Field(foreign_key="stores.id")
    category_id: Optional[str] = Field(default=None, foreign_key="categories.id")
    product_type: ProductType = Field(default=ProductType.PHYSICAL)
    title: str
    slug: str = Field(index=True, unique=True, max_length=255)  # max_length required for MySQL indexes
    description: Optional[str] = Field(default=None, sa_column=Column(LONGTEXT, nullable=True))
    price: float
    wholesale_price: Optional[float] = None
    discount_price: Optional[float] = None
    cost_price: Optional[float] = None
    tax_rate: float = Field(default=0.0)
    min_wholesale_quantity: int = Field(default=0)
    stock_quantity: int = 0
    status: ProductStatus = Field(default=ProductStatus.DRAFT)
    is_featured: bool = False
    is_resell: bool = False
    allow_resale: bool = False          # Fournisseur autorise la revente sans achat préalable
    original_product_id: Optional[str] = None
    supplier_store_id: Optional[str] = None
    return_policy_days: int = 0
    condition: str = Field(default="NEW") # NEW, USED
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    # Service Specific
    service_duration: Optional[int] = None
    service_location_type: Optional[str] = None
    service_area_radius: Optional[float] = None
    price_per_km: float = 0.0  # Travel fee per km
    free_zone_radius: float = 0.0  # Free travel zone radius
    buffer_time_minutes: int = 0  # Time between slots
    parallel_slots: int = 1       # Simultaneous bookings allowed
    is_hourly: bool = Field(default=False)       # New: Price is per hour, range selection enabled

    # JSON Fields
    images: List[str] = Field(default=[], sa_type=JSON)
    specifications: Optional[dict] = Field(default=None, sa_type=JSON)
    delivery_settings: Optional[dict] = Field(default=None, sa_type=JSON)
    allowed_delivery_types: List[str] = Field(default=[], sa_type=JSON) # New: ["type1", "type4"]
    
    # Variants (stored as JSON for MVP simplicity, or separate table)
    has_variants: bool = False
    is_returnable: bool = True # New: False for Type 4
    variants: List[dict] = Field(default=[], sa_type=JSON)

    # Relationships
    store: Store = Relationship(sa_relationship=sa_rel("Store", back_populates="products", uselist=False))
    category: Optional[Category] = Relationship(sa_relationship=sa_rel("Category", back_populates="products", uselist=False))
    order_items: List[OrderItem] = Relationship(sa_relationship=sa_rel("OrderItem", back_populates="product", uselist=True))
    reviews: List[Review] = Relationship(sa_relationship=sa_rel("Review", back_populates="product", uselist=True))


class Order(SQLModel, table=True):
    __tablename__ = "orders"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    order_number: str = Field(index=True, unique=True)
    customer_id: str = Field(foreign_key="users.id")
    order_status: OrderStatus = Field(default=OrderStatus.PENDING)
    total_amount: float
    initial_total_amount: float = 0.0
    tax_amount: float = Field(default=0.0)
    travel_fee: float = 0.0
    payment_method: Optional[str] = None
    payment_status: str = "pending"
    tracking_code: Optional[str] = None
    notes: Optional[str] = None
    is_customized: bool = False
    split_payment: bool = False
    driver_requested: bool = False
    driver_assigned_id: Optional[str] = None
    funds_released: bool = False
    tacit_validation_at: Optional[datetime] = None  # 24h window for service auto-validation
    satisfied_at: Optional[datetime] = None          # Date when buyer clicked "Satisfied"
    # Séquestre (Flux D)
    escrow_status: str = Field(default="held", max_length=20)
    # held → released | held → disputed → released | refunded
    escrow_release_at: Optional[datetime] = None    # J+7 après paiement confirmé
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    # JSON Fields
    shipping_address: Optional[dict] = Field(default=None, sa_type=JSON)
    billing_address: Optional[dict] = Field(default=None, sa_type=JSON)
    shipping_info: Optional[dict] = Field(default=None, sa_type=JSON)
    payment_splits: Optional[Dict] = Field(default=None, sa_type=JSON)
    status_history: List[Dict] = Field(default=[], sa_type=JSON)
    # The following two fields were already present in the original code,
    # but the instruction snippet included them again with a slight change
    # to `funds_released` default and `tacit_validation_at` comment.
    # I'm keeping the original definitions as they were already correct
    # and the instruction was to "add tacit_validation_at field" which was already there.
    # funds_released: bool = Field(default=False) # This was already defined above
    # tacit_validation_at: Optional[datetime] = None # Date when funds are auto-released if no dispute # This was already defined above
    
    # Relationships
    customer: User = Relationship(sa_relationship=sa_rel("User", back_populates="orders", uselist=False))
    items: List[OrderItem] = Relationship(sa_relationship=sa_rel("OrderItem", back_populates="order", uselist=True))


    # User défini précédemment en haut du fichier


class OrderItem(SQLModel, table=True):
    __tablename__ = "order_items"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    order_id: str = Field(foreign_key="orders.id")
    product_id: str = Field(foreign_key="products.id")
    store_id: str
    quantity: int
    unit_price: float
    tax_amount: float = Field(default=0.0)
    item_type: str = "direct"
    delivery_status: DeliveryStatus = Field(default=DeliveryStatus.PENDING)
    delivery_mode: Optional[str] = Field(default=None)  # STORE_DELIVERY | TRANSPORT | PICKUP
    product_title: str
    product_image: Optional[str] = None
    booking_date: Optional[datetime] = None
    
    # Resell / Dropshipping Fields
    supplier_store_id: Optional[str] = None
    fulfilled_by: str = Field(default="SELLER")  # SELLER or SUPPLIER
    
    # New: Precise booking slots
    booking_start: Optional[datetime] = None 
    booking_end: Optional[datetime] = None
    service_location_address: Optional[str] = None # If service at home
    
    # Return Management
    return_code: Optional[str] = Field(default=None, index=True) # e.g. RET-1234-ABCD
    return_status: Optional[str] = Field(default=None) # INITIATED, ACCEPTED, PARTIAL_OFFER, DISPUTED, COMPLETED
    return_initiated_at: Optional[datetime] = None
    
    # JSON Fields
    delivery_tracking_steps: List[dict] = Field(default=[], sa_type=JSON)

    # Relationships
    order: Order = Relationship(sa_relationship=sa_rel("Order", back_populates="items", uselist=False))
    product: Optional[Product] = Relationship(sa_relationship=sa_rel("Product", back_populates="order_items", uselist=False))

    tracking_number: Optional[str] = None
    shipping_fee_released: bool = False  # True once delivery fee is credited to seller
    cancelled_at: Optional[datetime] = None  # For partial cancellation tracking
    cancel_reason: Optional[str] = None

class User(SQLModel, table=True):
    __tablename__ = "users"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    email: str = Field(index=True, unique=True, max_length=320)  # max_length=320 per RFC 5321, required for MySQL indexes
    password_hash: str
    first_name: str
    last_name: str
    phone: Optional[str] = Field(default=None, index=True)
    avatar_url: Optional[str] = None
    wallet_balance: float = 0.0
    referrer_id: Optional[str] = None
    referral_code: Optional[str] = Field(default=None, index=True)
    verification_tier: str = "basic"
    is_active: bool = True
    is_email_verified: bool = False
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    default_address_id: Optional[int] = None
    
    # Consentement légal (CGU + Politique de confidentialité)
    cgu_version: Optional[str] = None
    cgu_accepted_at: Optional[datetime] = None
    marketing_opt_in: bool = False
    marketing_opt_in_at: Optional[datetime] = None

    # JSON Fields
    roles: List[dict] = Field(default=[], sa_type=JSON)
    saved_addresses: List[dict] = Field(default=[], sa_type=JSON)

    # Relationships - Using sa_rel for Python 3.14 compatibility
    stores: List[Store] = Relationship(sa_relationship=sa_rel("Store", back_populates="owner", uselist=True))
    orders: List[Order] = Relationship(sa_relationship=sa_rel("Order", back_populates="customer", uselist=True))


# ── KYC ──────────────────────────────────────────────────────────────────────

class KycSubmission(SQLModel, table=True):
    """Soumission KYC d'un futur vendeur. Vérification manuelle par l'équipe OmniCart."""
    __tablename__ = "kyc_submissions"

    id: str = Field(default_factory=generate_uuid, primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    id_document_url: str                        # pièce d'identité recto/verso
    selfie_url: str                             # selfie caméra
    proof_of_address_url: str                   # justificatif d'adresse
    status: str = Field(default="pending", max_length=20)
    # pending | verified | rejected
    rejection_reason: Optional[str] = Field(default=None, max_length=50)
    # illegible_document | expired_document | selfie_mismatch |
    # invalid_document_type | illegible_address_proof | inconsistent_information | other
    rejection_note: Optional[str] = None       # texte libre si rejection_reason = other
    reviewed_by: Optional[str] = None          # moderator user_id
    reviewed_at: Optional[datetime] = None
    submitted_at: datetime = Field(default_factory=utc_now)


# ── Contrat Vendeur ───────────────────────────────────────────────────────────

class VendorContractSignature(SQLModel, table=True):
    """Signature numérique du Contrat Vendeur/Artisan OmniCart."""
    __tablename__ = "vendor_contract_signatures"

    id: str = Field(default_factory=generate_uuid, primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    contract_version: str = Field(default="1.0", max_length=20)
    commission_annex_version: str = Field(default="1.0", max_length=20)
    fee_annex_version: str = Field(default="1.0", max_length=20)
    full_name_signature: str                   # nom complet saisi par le vendeur
    ip_address: Optional[str] = Field(default=None, max_length=45)
    signed_at: datetime = Field(default_factory=utc_now)


# ── Abonnement Boutique ───────────────────────────────────────────────────────

class ShopSubscription(SQLModel, table=True):
    """Frais d'abonnement annuel par boutique (cf. Annexe Frais Boutique)."""
    __tablename__ = "shop_subscriptions"

    id: str = Field(default_factory=generate_uuid, primary_key=True)
    shop_id: str = Field(foreign_key="stores.id", index=True, unique=True)
    status: str = Field(default="free", max_length=20)
    # free | active | grace_period | expired
    amount_paid: float = 0.0
    annex_version: str = Field(default="1.0", max_length=20)
    started_at: Optional[datetime] = None
    renews_at: Optional[datetime] = None        # date anniversaire
    grace_period_ends_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class ProductReport(SQLModel, table=True):
    """Signalement d'un produit interdit par un utilisateur (Flux 13.6)."""
    __tablename__ = "product_reports"

    id: str = Field(default_factory=generate_uuid, primary_key=True)
    product_id: str = Field(foreign_key="products.id", index=True)
    reporter_id: str = Field(foreign_key="users.id", index=True)
    reason: str = Field(max_length=100)           # prohibited_product | counterfeit | fraud | other
    description: Optional[str] = None
    status: str = Field(default="pending", max_length=20)  # pending | reviewed | removed | dismissed
    reviewed_by: Optional[str] = None             # moderator user_id
    reviewed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=utc_now)


class ResaleListing(SQLModel, table=True):
    """
    Lien Fournisseur ↔ Vendeur Revendeur (Flux C).
    resale_price doit respecter le prix plancher = wholesale_price / 0.95.
    """
    __tablename__ = "resale_listings"

    id: str = Field(default_factory=generate_uuid, primary_key=True)
    reseller_shop_id: str = Field(foreign_key="stores.id", index=True)
    supplier_product_id: str = Field(foreign_key="products.id", index=True)
    resale_price: float                 # Prix fixé librement par le Revendeur (≥ plancher)
    status: str = Field(default="active", max_length=20)  # active | paused | cancelled
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class DeliveryPayable(SQLModel, table=True):
    """
    Montant de frais de livraison dû à une entité tiers (Sure More).
    Créé quand order.status → COMPLETED et delivery via TRANSPORT.
    Cycle: PENDING → INVOICE_REQUESTED → PROCESSING → PAID
    """
    __tablename__ = "delivery_payables"

    id:           str           = Field(default_factory=generate_uuid, primary_key=True)
    order_id:     str           = Field(foreign_key="orders.id", index=True)
    order_number: Optional[str] = None
    store_id:     Optional[str] = None                     # boutique concernée
    mission_id:   Optional[str] = Field(default=None, max_length=100)  # ID mission TransporteurPro
    delivery_type: str          = Field(default="sure_more", max_length=20)  # "seller" | "sure_more"
    amount:       float                                    # frais de livraison (HTG)
    currency:     str           = Field(default="HTG", max_length=10)
    status:       str           = Field(default="PENDING", max_length=30)
    # PENDING → INVOICE_REQUESTED → PROCESSING → PAID
    invoice_note:           Optional[str]      = None
    invoice_requested_at:   Optional[datetime] = None     # quand Sure More soumet
    processing_started_at:  Optional[datetime] = None     # quand admin démarre le paiement
    paid_at:                Optional[datetime] = None     # quand payment confirmé
    paid_by:                Optional[str]      = None     # admin user_id
    payment_reference:      Optional[str]      = None     # N° transaction MonCash/banque
    created_at: datetime = Field(default_factory=utc_now)


# Simple models (notifications, reviews)
class Dispute(SQLModel, table=True):
    __tablename__ = "disputes"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    order_id: str = Field(foreign_key="orders.id", index=True)
    user_id: str = Field(foreign_key="users.id")
    store_id: str = Field(foreign_key="stores.id")
    
    # Status: OPEN → SELLER_RESPONDED → INVESTIGATION → RESOLVED | REJECTED
    status: str = "OPEN"
    reason: str
    description: str = ""
    
    # Buyer evidence (submitted at creation + optionally added later)
    evidence_images: List[str] = Field(default=[], sa_type=JSON)
    item_id: Optional[str] = Field(default=None, foreign_key="order_items.id")
    return_evidence: List[str] = Field(default=[], sa_type=JSON)

    # Seller response (new fields)
    seller_response: Optional[str] = None        # Text response from seller
    seller_evidence_images: List[str] = Field(default=[], sa_type=JSON)  # Seller's proof
    seller_responded_at: Optional[datetime] = None

    # Admin verdict (extended fields)
    admin_verdict: Optional[str] = None  # "REFUND_CLIENT" | "RELEASE_SELLER" | "PARTIAL"
    partial_amount_buyer: Optional[float] = None   # Amount refunded to buyer if PARTIAL
    partial_amount_seller: Optional[float] = None  # Amount released to seller if PARTIAL
    return_fee_borne_by: Optional[str] = None      # "SELLER" | "PLATFORM" | "CLIENT"
    
    # Deadline pour la réponse vendeur (auto-escalade si dépassée)
    seller_deadline: Optional[datetime] = None

    created_at: datetime = Field(default_factory=utc_now)
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None  # Visible to BOTH buyer and seller after resolution
    
    # Relationships
    order: Order = Relationship(sa_relationship=sa_rel("Order", uselist=False))
    user: User = Relationship(sa_relationship=sa_rel("User", uselist=False))
    store: Store = Relationship(sa_relationship=sa_rel("Store", uselist=False))



class Notification(SQLModel, table=True):
    __tablename__ = "notifications"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    user_id: str = Field(index=True)
    notification_type: str
    title: str
    message: Optional[str] = None
    is_read: bool = False
    created_at: datetime = Field(default_factory=utc_now)

class Review(SQLModel, table=True):
    __tablename__ = "reviews"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    product_id: str = Field(foreign_key="products.id", index=True)
    order_id: str
    user_id: str
    rating: int
    comment: str
    user_name: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now)
    
    # Relationships
    product: Optional[Product] = Relationship(sa_relationship=sa_rel("Product", back_populates="reviews", uselist=False))

class Message(SQLModel, table=True):
    __tablename__ = "messages"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    sender_id: str
    recipient_id: str
    related_entity_id: Optional[str] = None
    content: str
    is_read: bool = False
    created_at: datetime = Field(default_factory=utc_now)

class Commission(SQLModel, table=True):
    __tablename__ = "commissions"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    user_id: str = Field(index=True)
    source_user_id: str
    order_id: str
    amount: float
    rate: float
    level: int
    commission_type: str
    created_at: datetime = Field(default_factory=utc_now)

class ServiceAvailability(SQLModel, table=True):
    __tablename__ = "service_availability"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    product_id: str = Field(index=True)
    store_id: str
    day_of_week: int
    start_time: str
    end_time: str
    is_available: bool = True


# ================= VERIFICATION CODES =================

class VerificationCode(SQLModel, table=True):
    """Codes 6 chiffres pour vérification email et reset mot de passe."""
    __tablename__ = "verification_codes"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    email: str = Field(index=True, max_length=320)
    code: str = Field(max_length=6)
    purpose: str  # "EMAIL_VERIFICATION" | "PASSWORD_RESET"
    expires_at: datetime
    used: bool = False
    created_at: datetime = Field(default_factory=utc_now)


# ================= WALLET & MONITORING MODELS =================

class WalletTransaction(SQLModel, table=True):
    """Immutable ledger for all wallet movements (escrow, releases, refunds)."""
    __tablename__ = "wallet_transactions"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)  # Recipient/debited user
    order_id: Optional[str] = Field(default=None, foreign_key="orders.id", index=True)
    order_item_id: Optional[str] = Field(default=None)
    store_id: Optional[str] = Field(default=None, index=True)

    transaction_type: WalletTransactionType          # CREDIT | DEBIT
    reason: WalletTransactionReason                  # SALE_RELEASE | DELIVERY_FEE | REFUND_CLIENT ...
    amount: float
    balance_before: float = 0.0
    balance_after: float = 0.0
    note: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now)
    created_by: Optional[str] = None  # user_id of admin if manually triggered


class StoreAlert(SQLModel, table=True):
    """Tracks delivery SLA violations for admin monitoring."""
    __tablename__ = "store_alerts"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    store_id: str = Field(foreign_key="stores.id", index=True)
    order_id: Optional[str] = Field(default=None, foreign_key="orders.id")
    order_item_id: Optional[str] = Field(default=None)

    alert_type: str  # LATE_SHIPPING | LATE_DELIVERY | LATE_CONFIRMATION
    description: Optional[str] = None
    triggered_at: datetime = Field(default_factory=utc_now)
    resolved_at: Optional[datetime] = None
    is_resolved: bool = False
    resolved_by: Optional[str] = None  # admin user_id

    # Alert severity
    severity: str = "MEDIUM"  # LOW | MEDIUM | HIGH


# ================= PAYMENT MODELS =================

class Transaction(SQLModel, table=True):
    """Model for payment transactions"""
    __tablename__ = "transactions"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    order_id: str = Field(foreign_key="orders.id", index=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    
    # Payment details
    amount: float
    currency: str = "HTG"
    payment_method: PaymentMethodType
    status: TransactionStatus = Field(default=TransactionStatus.PENDING)
    
    # Provider details
    provider_transaction_id: Optional[str] = Field(default=None, index=True)
    provider_response: Optional[dict] = Field(default=None, sa_type=JSON)
    
    # Additional info
    description: Optional[str] = None
    meta_data: Optional[dict] = Field(default=None, sa_type=JSON)
    
    # Error handling
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    
    # Timestamps
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    completed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None


class PaymentMethod(SQLModel, table=True):
    """Model for saved payment methods"""
    __tablename__ = "payment_methods"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    
    # Method details
    method_type: PaymentMethodType
    is_default: bool = False
    is_active: bool = True
    
    # Encrypted/tokenized data (never store raw card numbers!)
    token: Optional[str] = None  # Payment provider token
    last_four: Optional[str] = None  # Last 4 digits for display
    
    # MonCash specific
    moncash_phone: Optional[str] = None
    
    # Card specific (Unicarte)
    card_brand: Optional[str] = None  # visa, mastercard, etc.
    card_exp_month: Optional[int] = None
    card_exp_year: Optional[int] = None
    
    # Crypto specific (CoinGate)
    crypto_currency: Optional[str] = None  # BTC, ETH, USDT, etc.
    
    # Metadata
    meta_data: Optional[dict] = Field(default=None, sa_type=JSON)
    
    # Timestamps
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    last_used_at: Optional[datetime] = None


class StorePaymentStatus(str, Enum):
    PENDING   = "PENDING"    # paiement initié, pas encore confirmé
    SUCCESS   = "SUCCESS"    # confirmé par callback
    FAILED    = "FAILED"     # échec ou montant insuffisant
    REFUNDED  = "REFUNDED"   # remboursé manuellement par admin


class StorePaymentMethod(str, Enum):
    MONCASH   = "MONCASH"
    NATCASH   = "NATCASH"
    WALLET    = "WALLET"     # crédit interne
    CASH      = "CASH"       # paiement en espèces (admin)
    OTHER     = "OTHER"


class StorePayment(SQLModel, table=True):
    """Enregistre chaque tentative de paiement d'activation d'une boutique."""
    __tablename__ = "store_payments"

    id: str = Field(default_factory=generate_uuid, primary_key=True)

    # Relations
    store_id: str = Field(foreign_key="stores.id", index=True)
    user_id:  str = Field(foreign_key="users.id",  index=True)

    # Montant
    amount:   float
    currency: str = "HTG"

    # Méthode
    method: StorePaymentMethod = StorePaymentMethod.MONCASH

    # Identifiants fournisseur
    order_id:       Optional[str] = Field(default=None, index=True)   # notre référence (STORE-XXXX-YYYY)
    transaction_id: Optional[str] = Field(default=None, index=True)   # ID retourné par MonCash / autre

    # Numéro de téléphone utilisé (MonCash / NatCash)
    phone_number: Optional[str] = None

    # Statut
    status: StorePaymentStatus = Field(default=StorePaymentStatus.PENDING)

    # Réponse brute du fournisseur (JSON)
    provider_response: Optional[dict] = Field(default=None, sa_type=JSON)

    # Notes (admin, raison de refus, etc.)
    notes: Optional[str] = None

    # Horodatage
    created_at:   datetime = Field(default_factory=utc_now)
    confirmed_at: Optional[datetime] = None


# ================= CART MODELS =================

class Cart(SQLModel, table=True):
    __tablename__ = "carts"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    user_id: str = Field(foreign_key="users.id", unique=True, index=True)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    # Relationships
    user: User = Relationship(sa_relationship=sa_rel("User", uselist=False))
    items: List[CartItem] = Relationship(sa_relationship=sa_rel("CartItem", back_populates="cart", cascade="all, delete-orphan", uselist=True))

class CartItem(SQLModel, table=True):
    __tablename__ = "cart_items"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    cart_id: str = Field(foreign_key="carts.id", index=True)
    product_id: str = Field(foreign_key="products.id")
    quantity: int = 1
    variant_id: Optional[str] = None
    
    # JSON Fields for variants/options
    variants: Optional[dict] = Field(default=None, sa_type=JSON) 
    booking_date: Optional[str] = None # ISO string for simplicity in SQL

    created_at: datetime = Field(default_factory=utc_now)

    # Relationships
    cart: Cart = Relationship(sa_relationship=sa_rel("Cart", back_populates="items", uselist=False))
    product: Product = Relationship(sa_relationship=sa_rel("Product", uselist=False))

class Withdrawal(SQLModel, table=True):
    __tablename__ = "withdrawals"
    id: str = Field(default_factory=generate_uuid, primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    amount: float
    method: str  # MONCASH, BANK, etc.
    details: dict = Field(default={}, sa_type=JSON)
    status: str = Field(default="PENDING")  # PENDING, COMPLETED, REJECTED
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    # Relationships
    user: User = Relationship(sa_relationship=sa_rel("User", uselist=False))

# --- Python 3.14 + SQLModel Relations Bugfix ---
# SQLModel fails to correctly parse List[...] for deferred classes under Python 3.14 annotations,
# generating uselist=False which breaks relationship collections.
# Re-assigning a pure SQLAlchemy Relationship forces CollectionAttributeImpl configuration.
Category.products = sa_rel("Product", back_populates="category", cascade="all, delete-orphan", uselist=True)
Store.products = sa_rel("Product", back_populates="store", cascade="all, delete-orphan", uselist=True)
Product.order_items = sa_rel("OrderItem", back_populates="product", cascade="all, delete-orphan", uselist=True)
Product.reviews = sa_rel("Review", back_populates="product", cascade="all, delete-orphan", uselist=True)
Order.items = sa_rel("OrderItem", back_populates="order", cascade="all, delete-orphan", uselist=True)
User.stores = sa_rel("Store", back_populates="owner", cascade="all, delete-orphan", uselist=True)
User.orders = sa_rel("Order", back_populates="customer", cascade="all, delete-orphan", uselist=True)
Cart.items = sa_rel("CartItem", back_populates="cart", cascade="all, delete-orphan", uselist=True)