"""Pydantic v2 schemas for all AgroChain AI API endpoints."""

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ── Auth ──────────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    mobile_number: str = Field(..., min_length=8, max_length=20)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    state: str = Field(..., min_length=2, max_length=100)
    district: str = Field(..., min_length=2, max_length=100)
    village: str = Field(default="", max_length=120)
    preferred_language: str = Field(default="en", pattern="^(en|hi|bn)$")
    farm_size_acres: float = Field(default=2.0, gt=0, le=10000)
    primary_crops: List[str] = Field(default_factory=lambda: ["Tomato"])


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class FarmerProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    state: str
    district: str
    village: str
    preferred_language: str
    farm_size_acres: float
    primary_crops: List[str]
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    updated_at: Optional[datetime] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    mobile_number: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    profile: Optional[FarmerProfileOut] = None


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    mobile_number: Optional[str] = Field(default=None, min_length=8, max_length=20)
    state: Optional[str] = Field(default=None, min_length=2, max_length=100)
    district: Optional[str] = Field(default=None, min_length=2, max_length=100)
    village: Optional[str] = Field(default=None, max_length=120)
    preferred_language: Optional[str] = Field(default=None, pattern="^(en|hi|bn)$")
    farm_size_acres: Optional[float] = Field(default=None, gt=0, le=10000)
    primary_crops: Optional[List[str]] = None
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)


# ── Farms & Crops ─────────────────────────────────────────────
class FarmCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    state: str = Field(..., min_length=2, max_length=100)
    district: str = Field(..., min_length=2, max_length=100)
    village: Optional[str] = Field(default="", max_length=120)
    size_acres: float = Field(..., gt=0, le=10000)
    soil_type: Optional[str] = Field(default="Loamy", max_length=80)
    irrigation_type: Optional[str] = Field(default="Drip / Rainfed", max_length=80)
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class FarmOut(FarmCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class CropCreate(BaseModel):
    farm_id: Optional[int] = None
    crop_name: str = Field(..., min_length=2, max_length=80)
    variety: Optional[str] = Field(default="Local Hybrid", max_length=80)
    category: str = Field(default="Vegetables", max_length=60)
    quantity_quintals: float = Field(..., gt=0, le=100000)
    status: str = Field(default="Growing", max_length=40)
    planted_date: Optional[date] = None
    expected_harvest_date: Optional[date] = None
    storage_condition: Optional[str] = Field(default="Ambient Shed", max_length=80)


class CropUpdate(BaseModel):
    quantity_quintals: Optional[float] = Field(default=None, gt=0, le=100000)
    status: Optional[str] = Field(default=None, max_length=40)
    storage_condition: Optional[str] = Field(default=None, max_length=80)
    expected_harvest_date: Optional[date] = None


class CropOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    farm_id: Optional[int] = None
    crop_name: str
    variety: Optional[str] = None
    category: str
    quantity_quintals: float
    status: str
    planted_date: Optional[date] = None
    expected_harvest_date: Optional[date] = None
    storage_condition: Optional[str] = None
    is_demo: bool
    created_at: datetime


# ── Markets ───────────────────────────────────────────────────
class MarketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    state: str
    district: str
    latitude: float
    longitude: float
    market_type: str
    is_enam_integrated: bool
    data_source: str


class MarketPriceOut(BaseModel):
    id: int
    market_id: int
    market_name: str
    state: str
    district: str
    crop_name: str
    category: str
    variety: Optional[str] = None
    price_date: date
    min_price: float
    max_price: float
    modal_price: float
    arrival_tonnes: float
    unit: str
    data_source: str
    source_name: str
    fetched_at: datetime
    distance_km: Optional[float] = None


# ── Predictions ───────────────────────────────────────────────
class PricePredictionRequest(BaseModel):
    crop_name: str = Field(..., min_length=2, max_length=80)
    market_id: Optional[int] = None
    market_name: Optional[str] = None
    horizon_days: int = Field(default=14, ge=3, le=60)


class PricePredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    crop_name: str
    market_id: Optional[int] = None
    market_name: str
    horizon_days: int
    current_modal_price: float
    predicted_modal_price: float
    predicted_low: float
    predicted_high: float
    trend_direction: str
    confidence_level: str
    model_used: str
    metrics_json: Dict[str, Any]
    forecast_points: List[Dict[str, Any]]
    data_source: str
    created_at: datetime


# ── Crop Quality ──────────────────────────────────────────────
class CropQualityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    crop_name: str
    image_filename: str
    original_filename: str
    quality_grade: str
    confidence_score: float
    observations: List[str]
    next_steps: List[str]
    metrics_json: Dict[str, Any]
    model_mode: str
    disclaimer: str
    created_at: datetime
    image_url: Optional[str] = None


# ── Spoilage ──────────────────────────────────────────────────
class SpoilageAssessRequest(BaseModel):
    crop_name: str = Field(..., min_length=2, max_length=80)
    harvest_date: date
    storage_temp_c: float = Field(..., ge=-5, le=55)
    storage_humidity_pct: float = Field(..., ge=5, le=100)
    storage_condition: str = Field(default="Ambient Shed", max_length=80)
    transport_hours: float = Field(default=4.0, ge=0, le=120)
    crop_condition: str = Field(default="Good", max_length=60)


class SpoilageAssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    crop_name: str
    harvest_date: date
    storage_temp_c: float
    storage_humidity_pct: float
    storage_condition: str
    transport_hours: float
    crop_condition: str
    risk_score: float
    risk_category: str
    contributing_factors: List[Dict[str, Any]]
    storage_recommendations: List[str]
    transport_recommendations: List[str]
    estimated_safe_window_days: Optional[float] = None
    methodology: str
    created_at: datetime


# ── Logistics ─────────────────────────────────────────────────
class TransportProviderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    contact_phone: str
    base_state: str
    base_district: str
    fleet_size: int
    has_cold_chain: bool
    rating: float
    is_demo: bool


class TransportListingCreate(BaseModel):
    provider_id: Optional[int] = None
    vehicle_type: str = Field(..., min_length=2, max_length=80)
    vehicle_number: str = Field(..., min_length=4, max_length=40)
    origin_location: str = Field(..., min_length=2, max_length=150)
    origin_lat: float = Field(..., ge=-90, le=90)
    origin_lng: float = Field(..., ge=-180, le=180)
    destination_market: str = Field(..., min_length=2, max_length=150)
    destination_lat: float = Field(..., ge=-90, le=90)
    destination_lng: float = Field(..., ge=-180, le=180)
    capacity_quintals: float = Field(..., gt=0, le=500)
    available_capacity_quintals: Optional[float] = Field(default=None, gt=0, le=500)
    rate_per_km_inr: float = Field(..., gt=0, le=500)
    base_charge_inr: float = Field(default=350.0, ge=0, le=50000)
    is_refrigerated: bool = False
    available_date: date


class TransportListingOut(BaseModel):
    id: int
    provider_id: int
    provider_name: str
    provider_phone: str
    provider_rating: float
    vehicle_type: str
    vehicle_number: str
    origin_location: str
    origin_lat: float
    origin_lng: float
    destination_market: str
    destination_lat: float
    destination_lng: float
    capacity_quintals: float
    available_capacity_quintals: float
    rate_per_km_inr: float
    base_charge_inr: float
    is_refrigerated: bool
    available_date: date
    status: str
    is_demo: bool
    estimated_distance_km: Optional[float] = None
    estimated_cost_inr: Optional[float] = None
    match_score: Optional[float] = None


class TransportBookingCreate(BaseModel):
    listing_id: int
    crop_name: str = Field(..., min_length=2, max_length=80)
    quantity_quintals: float = Field(..., gt=0, le=500)
    pickup_location: str = Field(..., min_length=2, max_length=200)
    delivery_destination: str = Field(..., min_length=2, max_length=200)
    pickup_date: date
    notes: Optional[str] = Field(default=None, max_length=500)


class TransportBookingStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(Requested|Confirmed|In Transit|Delivered|Cancelled)$")


class TransportBookingOut(BaseModel):
    id: int
    listing_id: int
    provider_name: str
    vehicle_type: str
    vehicle_number: str
    crop_name: str
    quantity_quintals: float
    pickup_location: str
    delivery_destination: str
    pickup_date: date
    estimated_distance_km: float
    estimated_cost_inr: float
    status: str
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


# ── AI Assistant ──────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    language: str = Field(default="en", pattern="^(en|hi|bn)$")
    conversation_id: Optional[int] = None
    selected_crop: Optional[str] = None


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    conversation_id: int
    role: str
    content: str
    language: str
    source_mode: str
    created_at: datetime


class ChatResponse(BaseModel):
    conversation_id: int
    user_message: ChatMessageOut
    assistant_message: ChatMessageOut
    source_mode: str
    context_used: Dict[str, Any]


# ── Notifications ─────────────────────────────────────────────
class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    message: str
    category: str
    severity: str
    is_read: bool
    is_demo: bool
    created_at: datetime


# ── Farm-to-Market Decision Engine ────────────────────────────
class DecisionEngineRequest(BaseModel):
    crop_name: str = Field(..., min_length=2, max_length=80)
    quantity_quintals: float = Field(default=15.0, gt=0, le=5000)
    storage_temp_c: Optional[float] = Field(default=26.0, ge=-5, le=55)
    storage_humidity_pct: Optional[float] = Field(default=70.0, ge=5, le=100)
    crop_condition: Optional[str] = Field(default="Good")
    harvest_date: Optional[date] = None
    horizon_days: int = Field(default=7, ge=3, le=30)

    @field_validator("crop_name")
    @classmethod
    def strip_crop(cls, v: str) -> str:
        return v.strip()
