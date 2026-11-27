from __future__ import annotations
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional, List, Any, Dict
from datetime import datetime
from enum import Enum

# Enums for validation
class RoleTypeEnum(str, Enum):
    CLIENT = "CLIENT"
    SELLER = "SELLER"
    SUPPLIER = "SUPPLIER"
    ARTISAN = "ARTISAN"
    DRIVER = "DRIVER"
    ADMIN = "ADMIN"

class StoreTypeEnum(str, Enum):
    SELLER = "SELLER"
    SUPPLIER = "SUPPLIER"
    ARTISAN = "ARTISAN"

class StoreCategoryEnum(str, Enum):
    PRODUCT = "PRODUCT"
    SERVICE = "SERVICE"
    HYBRID = "HYBRID"

class StoreStatusEnum(str, Enum):
    DRAFT = "DRAFT"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    CLOSED = "CLOSED"

class ProductTypeEnum(str, Enum):
    PHYSICAL = "PHYSICAL"
    DIGITAL = "DIGITAL"
    SERVICE = "SERVICE"
    WHOLESALE = "WHOLESALE"

class ProductStatusEnum(str, Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    OUT_OF_STOCK = "OUT_OF_STOCK"
    ARCHIVED = "ARCHIVED"

class OrderStatusEnum(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    PROCESSING = "PROCESSING"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
    REFUNDED = "REFUNDED"

# ── Auth – Vérification email & reset mot de passe ──────────────────────────

class SendVerificationEmailRequest(BaseModel):
    email: EmailStr

class VerifyEmailRequest(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    new_password: str = Field(min_length=6)

# ── Auth Schemas ──────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    phone: Optional[str] = None
    referral_code: Optional[str] = None
    cgu_version: str = "1.0"
    marketing_opt_in: bool = False

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserResponse"

class TokenData(BaseModel):
    user_id: str
    email: str

# Slot Availability Schema
class SlotAvailability(BaseModel):
    time: str
    available: bool
    total_capacity: int
    remaining_capacity: int

# User Schemas
class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    saved_addresses: Optional[List[dict]] = None
    default_address_id: Optional[int] = None

class RoleActivation(BaseModel):
    role_type: str

class UserRoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    role_type: str
    status: str
    activated_at: Optional[datetime] = None

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    email: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    wallet_balance: float = 0.0
    referral_code: Optional[str] = None
    verification_tier: Optional[str] = None
    is_active: bool = True
    is_email_verified: bool = False
    roles: Optional[List[Dict[str, Any]]] = None
    saved_addresses: Optional[List[Dict[str, Any]]] = None
    default_address_id: Optional[int] = None
    created_at: Optional[datetime] = None

# Category Schemas
class CategoryCreate(BaseModel):
    name: str
    slug: str
    parent_id: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    is_active: Optional[bool] = None

class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    name: str
    slug: str
    parent_id: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    is_active: bool = True
    created_at: Optional[datetime] = None

# Store Schemas
class StoreCreate(BaseModel):
    name: str
    slug: Optional[str] = None
    store_type: str
    store_category: str
    description: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    country_code: Optional[str] = None
    zip_code: Optional[str] = None
    address_details: Optional[str] = None
    phone: Optional[str] = None
    logo_url: Optional[str] = None
    banner_url: Optional[str] = None
    business_hours: Optional[Dict[str, Any]] = None
    service_config: Optional[Dict[str, Any]] = None
    coordinates: Optional[Dict[str, Any]] = None
    social_links: Optional[Dict[str, Any]] = None
    legal_docs_url: Optional[str] = None
    proposed_categories: Optional[List[str]] = None

class StoreUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    country_code: Optional[str] = None
    zip_code: Optional[str] = None
    address_details: Optional[str] = None
    phone: Optional[str] = None
    logo_url: Optional[str] = None
    banner_url: Optional[str] = None
    business_hours: Optional[Dict[str, Any]] = None
    service_config: Optional[Dict[str, Any]] = None
    delivery_criteria: Optional[Dict[str, Any]] = None
    social_links: Optional[Dict[str, Any]] = None
    legal_docs_url: Optional[str] = None
    coordinates: Optional[Dict[str, Any]] = None

class StoreStatusUpdate(BaseModel):
    status: str
    rejection_reason: Optional[str] = None


class StoreResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    owner_id: str
    name: str
    slug: str
    store_type: str
    store_category: str
    status: str
    description: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    country_code: Optional[str] = None
    zip_code: Optional[str] = None
    address_details: Optional[str] = None
    phone: Optional[str] = None
    logo_url: Optional[str] = None
    banner_url: Optional[str] = None
    business_hours: Optional[Dict[str, Any]] = None
    service_config: Optional[Dict[str, Any]] = None
    delivery_criteria: Optional[Dict[str, Any]] = None
    coordinates: Optional[Dict[str, Any]] = None
    social_links: Optional[Dict[str, Any]] = None
    legal_docs_url: Optional[str] = None
    is_verified: bool = False
    is_omnicart_visited: bool = False
    has_legal_docs: bool = False
    created_at: Optional[datetime] = None
    is_paid: bool = False
    status: Optional[str] = None

# Product Schemas
class ServiceAvailabilityCreate(BaseModel):
    product_id: Optional[str] = None
    day_of_week: int
    start_time: str
    end_time: str
    is_available: bool = True

class ProductCreate(BaseModel):
    title: str
    slug: Optional[str] = None
    store_id: Optional[str] = None
    category_id: Optional[str] = None
    product_type: ProductTypeEnum
    description: Optional[str] = None
    price: float
    wholesale_price: Optional[float] = None
    discount_price: Optional[float] = None
    cost_price: Optional[float] = None
    tax_rate: Optional[float] = 0.0
    min_wholesale_quantity: Optional[int] = None
    stock_quantity: int = 0
    images: Optional[List[str]] = None
    specifications: Optional[Dict[str, Any]] = None
    delivery_settings: Optional[Dict[str, Any]] = None
    allowed_delivery_types: Optional[List[str]] = None
    has_variants: bool = False
    is_returnable: bool = True
    variants: Optional[List[Dict[str, Any]]] = None
    # Service fields
    service_details: Optional[Dict[str, Any]] = None # Added to capture frontend object
    service_duration: Optional[int] = None
    service_location_type: Optional[str] = None
    service_area_radius: Optional[float] = None
    price_per_km: Optional[float] = None
    free_zone_radius: Optional[float] = None
    buffer_time_minutes: Optional[int] = None
    parallel_slots: Optional[int] = 1
    is_hourly: bool = False
    
    # Dropshipping / Resell fields
    is_resell: bool = False
    original_product_id: Optional[str] = None
    supplier_store_id: Optional[str] = None
    return_policy_days: int = 0
    condition: str = "NEW"

class ProductUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    wholesale_price: Optional[float] = None
    discount_price: Optional[float] = None
    cost_price: Optional[float] = None
    tax_rate: Optional[float] = None
    min_wholesale_quantity: Optional[int] = None   # ← was missing, added
    stock_quantity: Optional[int] = None
    status: Optional[ProductStatusEnum] = None
    images: Optional[List[str]] = None
    specifications: Optional[Dict[str, Any]] = None
    delivery_settings: Optional[Dict[str, Any]] = None
    allowed_delivery_types: Optional[List[str]] = None
    service_duration: Optional[int] = None
    service_location_type: Optional[str] = None
    parallel_slots: Optional[int] = None
    is_hourly: Optional[bool] = None
    
    # Variant & Extra Fields
    has_variants: Optional[bool] = None
    variants: Optional[List[Dict[str, Any]]] = None
    is_returnable: Optional[bool] = None
    is_resell: Optional[bool] = None
    original_product_id: Optional[str] = None
    return_policy_days: Optional[int] = None
    condition: Optional[str] = None
    is_featured: Optional[bool] = None

class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    store_id: str
    category_id: Optional[str] = None
    product_type: str
    title: str
    slug: str
    description: Optional[str] = None
    price: float
    wholesale_price: Optional[float] = None
    discount_price: Optional[float] = None
    cost_price: Optional[float] = None
    tax_rate: Optional[float] = 0.0
    min_wholesale_quantity: Optional[int] = None
    stock_quantity: int = 0
    status: str
    is_featured: bool = False
    is_resell: bool = False
    original_product_id: Optional[str] = None
    supplier_store_id: Optional[str] = None
    return_policy_days: Optional[int] = None
    condition: Optional[str] = None
    images: Optional[List[str]] = None
    specifications: Optional[Dict[str, Any]] = None
    delivery_settings: Optional[Dict[str, Any]] = None
    allowed_delivery_types: Optional[List[str]] = None
    has_variants: bool = False
    is_returnable: bool = True
    variants: Optional[List[Dict[str, Any]]] = None
    service_duration: Optional[int] = None
    service_location_type: Optional[str] = None
    service_area_radius: Optional[float] = None
    price_per_km: Optional[float] = None
    free_zone_radius: Optional[float] = None
    buffer_time_minutes: Optional[int] = None
    parallel_slots: Optional[int] = 1
    is_hourly: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    store: Optional[StoreResponse] = None
    
    # Review stats
    average_rating: float = 0.0
    total_reviews: int = 0
    
    # Dynamic Pricing (Calculated at runtime)
    estimated_shipping_cost: Optional[float] = None
    effective_price: Optional[float] = None  # price + shipping
    shipping_type: Optional[str] = None      # STORE_STANDARD, CARRIER_PAID, CARRIER_MARKETING

# Order Schemas
class OrderItemCreate(BaseModel):
    product_id: str
    quantity: int = 1
    # Mode de livraison choisi par l'acheteur pour CE produit
    delivery_mode: Optional[str] = None  # STORE_DELIVERY | TRANSPORT | PICKUP
    # Service booking fields
    booking_date: Optional[datetime] = None
    booking_start: Optional[datetime] = None
    booking_end: Optional[datetime] = None
    service_location: Optional[str] = None
    service_location_address: Optional[str] = None
    travel_fee: Optional[float] = 0.0

class OrderCreate(BaseModel):
    items: List[OrderItemCreate]
    payment_method: Optional[str] = "cash"
    notes: Optional[str] = None
    shipping_address: Optional[Dict[str, Any]] = None
    billing_address: Optional[Dict[str, Any]] = None
    shipping_info: Optional[Dict[str, Any]] = None

class OrderStatusUpdate(BaseModel):
    status: OrderStatusEnum

# CRITICAL: Added OrderItemResponse and OrderResponse schemas with booking fields
class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    product_id: str
    store_id: str
    store_name: Optional[str] = None
    quantity: int
    unit_price: float
    tax_amount: float = 0.0
    item_type: Optional[str] = None
    product_title: Optional[str] = None
    product_image: Optional[str] = None
    
    # Mode de livraison et statut INDEPENDANTS par item
    delivery_mode: Optional[str] = None   # STORE_DELIVERY | TRANSPORT | PICKUP
    delivery_status: Optional[str] = "PENDING"
    tracking_number: Optional[str] = None
    
    # Return Management
    return_code: Optional[str] = None
    return_status: Optional[str] = None
    return_initiated_at: Optional[datetime] = None

    # CRITICAL: Service booking fields
    booking_date: Optional[datetime] = None
    booking_start: Optional[datetime] = None
    booking_end: Optional[datetime] = None
    service_location_address: Optional[str] = None

    product: Optional[ProductResponse] = None



class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    order_number: str
    customer_id: str
    order_status: str
    total_amount: float
    initial_total_amount: Optional[float] = None
    tax_amount: Optional[float] = 0.0
    travel_fee: Optional[float] = 0
    payment_method: Optional[str] = None
    payment_status: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    status_history: Optional[List[Dict[str, Any]]] = []
    shipping_address: Optional[Dict[str, Any]] = None
    shipping_info:    Optional[Dict[str, Any]] = None

    items: List[OrderItemResponse] = []

class DisputeCreate(BaseModel):
    reason: str
    description: str
    evidence_images: List[str] = []

class DisputeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    order_id: str
    status: str
    reason: str
    description: str
    evidence_images: List[str] = []
    created_at: datetime
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None

# Review Schemas
class ReviewCreate(BaseModel):
    product_id: str
    order_id: str
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None

class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    user_id: str
    product_id: str
    order_id: str
    rating: int
    comment: Optional[str] = None
    created_at: Optional[datetime] = None

# Notification Schemas
class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    user_id: str
    notification_type: str
    title: str
    message: Optional[str] = None
    is_read: bool = False
    created_at: Optional[datetime] = None

# Dashboard Stats
class DashboardStats(BaseModel):
    total_orders: int = 0
    total_revenue: float = 0.0
    pending_orders: int = 0
    total_products: int = 0
    total_commissions: float = 0.0
    wallet_balance: float = 0.0
    total_spent: float = 0.0

class DashboardStatsDetailed(BaseModel):
    total_orders: int = 0
    gross_sales: float = 0.0 
    net_sales: float = 0.0   
    refunds: float = 0.0     
    discounts_total: float = 0.0
    gross_margin: float = 0.0    
    
    pending_orders: int = 0
    total_products: int = 0
    wallet_balance: float = 0.0

# Cart Schemas
class CartItemCreate(BaseModel):
    product_id: str
    quantity: int = 1
    variants: Optional[Dict[str, Any]] = None
    booking_date: Optional[str] = None

class CartItemUpdate(BaseModel):
    quantity: int

class CartItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    product_id: str
    quantity: int
    variants: Optional[Dict[str, Any]] = None
    booking_date: Optional[str] = None
    product: Optional[ProductResponse] = None

class CartResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    user_id: str
    items: List[CartItemResponse] = []
    updated_at: Optional[datetime] = None