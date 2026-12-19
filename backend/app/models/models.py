"""Relational SQLAlchemy models covering all 15 AgroChain AI domain entities."""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    mobile_number = Column(String(20), nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), default="farmer", nullable=False)  # farmer | admin
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    profile = relationship(
        "FarmerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    farms = relationship("Farm", back_populates="owner", cascade="all, delete-orphan")
    crops = relationship("Crop", back_populates="owner", cascade="all, delete-orphan")
    predictions = relationship("PricePrediction", back_populates="user", cascade="all, delete-orphan")
    quality_assessments = relationship(
        "CropQualityAssessment", back_populates="user", cascade="all, delete-orphan"
    )
    spoilage_assessments = relationship(
        "SpoilageAssessment", back_populates="user", cascade="all, delete-orphan"
    )
    bookings = relationship("TransportBooking", back_populates="user", cascade="all, delete-orphan")
    conversations = relationship(
        "ChatConversation", back_populates="user", cascade="all, delete-orphan"
    )
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    state = Column(String(100), nullable=False, default="West Bengal")
    district = Column(String(100), nullable=False, default="Darjeeling")
    village = Column(String(120), nullable=False, default="")
    preferred_language = Column(String(10), nullable=False, default="en")  # en | hi | bn
    farm_size_acres = Column(Float, nullable=False, default=2.5)
    primary_crops = Column(JSON, nullable=False, default=list)
    latitude = Column(Float, nullable=True, default=26.7271)
    longitude = Column(Float, nullable=True, default=88.3953)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="profile")


class Farm(Base):
    __tablename__ = "farms"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    state = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    village = Column(String(120), nullable=True)
    size_acres = Column(Float, nullable=False, default=1.0)
    soil_type = Column(String(80), nullable=True, default="Loamy")
    irrigation_type = Column(String(80), nullable=True, default="Drip / Rainfed")
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    owner = relationship("User", back_populates="farms")
    crops = relationship("Crop", back_populates="farm", cascade="all, delete-orphan")


class Crop(Base):
    __tablename__ = "crops"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    crop_name = Column(String(80), nullable=False, index=True)
    variety = Column(String(80), nullable=True, default="Local Hybrid")
    category = Column(String(60), nullable=False, default="Vegetables")
    quantity_quintals = Column(Float, nullable=False, default=10.0)
    status = Column(String(40), nullable=False, default="Ready for Harvest")  # Growing | Ready for Harvest | Harvested | In Transit | Sold
    planted_date = Column(Date, nullable=True)
    expected_harvest_date = Column(Date, nullable=True)
    storage_condition = Column(String(80), nullable=True, default="Ambient Shed")
    is_demo = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    owner = relationship("User", back_populates="crops")
    farm = relationship("Farm", back_populates="crops")


class Market(Base):
    __tablename__ = "markets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False, index=True)
    state = Column(String(100), nullable=False, index=True)
    district = Column(String(100), nullable=False, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    market_type = Column(String(50), nullable=False, default="APMC Mandi")
    is_enam_integrated = Column(Boolean, default=True, nullable=False)
    data_source = Column(String(30), nullable=False, default="DEMO DATA")
    created_at = Column(DateTime, default=utcnow, nullable=False)

    prices = relationship("MarketPrice", back_populates="market", cascade="all, delete-orphan")


class MarketPrice(Base):
    __tablename__ = "market_prices"
    __table_args__ = (
        Index("ix_market_prices_crop_date", "crop_name", "price_date"),
        Index("ix_market_prices_market_crop_date", "market_id", "crop_name", "price_date"),
    )

    id = Column(Integer, primary_key=True, index=True)
    market_id = Column(Integer, ForeignKey("markets.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_name = Column(String(80), nullable=False, index=True)
    category = Column(String(60), nullable=False, default="Vegetables")
    variety = Column(String(80), nullable=True, default="FAQ")
    price_date = Column(Date, nullable=False, index=True)
    min_price = Column(Float, nullable=False)  # INR per quintal
    max_price = Column(Float, nullable=False)
    modal_price = Column(Float, nullable=False)
    arrival_tonnes = Column(Float, nullable=False, default=0.0)
    unit = Column(String(30), nullable=False, default="INR/quintal")
    data_source = Column(String(30), nullable=False, default="DEMO DATA")  # LIVE DATA | CACHED DATA | DEMO DATA
    source_name = Column(String(100), nullable=False, default="AgroChain Demo Dataset")
    fetched_at = Column(DateTime, default=utcnow, nullable=False)

    market = relationship("Market", back_populates="prices")


class PricePrediction(Base):
    __tablename__ = "price_predictions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_name = Column(String(80), nullable=False, index=True)
    market_id = Column(Integer, ForeignKey("markets.id", ondelete="SET NULL"), nullable=True)
    market_name = Column(String(150), nullable=False)
    horizon_days = Column(Integer, nullable=False, default=14)
    current_modal_price = Column(Float, nullable=False)
    predicted_modal_price = Column(Float, nullable=False)
    predicted_low = Column(Float, nullable=False)
    predicted_high = Column(Float, nullable=False)
    trend_direction = Column(String(20), nullable=False)  # Upward | Downward | Stable
    confidence_level = Column(String(30), nullable=False)  # Moderate | Limited | Low
    model_used = Column(String(80), nullable=False)
    metrics_json = Column(JSON, nullable=False, default=dict)
    forecast_points = Column(JSON, nullable=False, default=list)
    data_source = Column(String(30), nullable=False, default="DEMO DATA")
    created_at = Column(DateTime, default=utcnow, nullable=False)

    user = relationship("User", back_populates="predictions")


class CropQualityAssessment(Base):
    __tablename__ = "crop_quality_assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_name = Column(String(80), nullable=False, index=True)
    image_filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    quality_grade = Column(String(50), nullable=False)
    confidence_score = Column(Float, nullable=False)
    observations = Column(JSON, nullable=False, default=list)
    next_steps = Column(JSON, nullable=False, default=list)
    metrics_json = Column(JSON, nullable=False, default=dict)
    model_mode = Column(String(80), nullable=False)
    disclaimer = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    user = relationship("User", back_populates="quality_assessments")


class SpoilageAssessment(Base):
    __tablename__ = "spoilage_assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_name = Column(String(80), nullable=False, index=True)
    harvest_date = Column(Date, nullable=False)
    storage_temp_c = Column(Float, nullable=False)
    storage_humidity_pct = Column(Float, nullable=False)
    storage_condition = Column(String(80), nullable=False)
    transport_hours = Column(Float, nullable=False)
    crop_condition = Column(String(60), nullable=False)
    risk_score = Column(Float, nullable=False)  # 0 to 100
    risk_category = Column(String(20), nullable=False)  # Low | Moderate | High
    contributing_factors = Column(JSON, nullable=False, default=list)
    storage_recommendations = Column(JSON, nullable=False, default=list)
    transport_recommendations = Column(JSON, nullable=False, default=list)
    estimated_safe_window_days = Column(Float, nullable=True)
    methodology = Column(String(100), nullable=False, default="Explainable Crop-Physiology Baseline Model")
    created_at = Column(DateTime, default=utcnow, nullable=False)

    user = relationship("User", back_populates="spoilage_assessments")


class TransportProvider(Base):
    __tablename__ = "transport_providers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    contact_phone = Column(String(30), nullable=False)
    base_state = Column(String(100), nullable=False)
    base_district = Column(String(100), nullable=False)
    fleet_size = Column(Integer, nullable=False, default=4)
    has_cold_chain = Column(Boolean, default=False, nullable=False)
    rating = Column(Float, nullable=False, default=4.3)
    is_demo = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    listings = relationship("TransportListing", back_populates="provider", cascade="all, delete-orphan")


class TransportListing(Base):
    __tablename__ = "transport_listings"

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(Integer, ForeignKey("transport_providers.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    vehicle_type = Column(String(80), nullable=False)  # Mini Truck | Refrigerated Van | Pickup Utility | Heavy Lorry
    vehicle_number = Column(String(40), nullable=False)
    origin_location = Column(String(150), nullable=False)
    origin_lat = Column(Float, nullable=False)
    origin_lng = Column(Float, nullable=False)
    destination_market = Column(String(150), nullable=False)
    destination_lat = Column(Float, nullable=False)
    destination_lng = Column(Float, nullable=False)
    capacity_quintals = Column(Float, nullable=False)
    available_capacity_quintals = Column(Float, nullable=False)
    rate_per_km_inr = Column(Float, nullable=False)
    base_charge_inr = Column(Float, nullable=False, default=350.0)
    is_refrigerated = Column(Boolean, default=False, nullable=False)
    available_date = Column(Date, nullable=False)
    status = Column(String(30), nullable=False, default="Available")  # Available | Booked | Completed
    is_demo = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    provider = relationship("TransportProvider", back_populates="listings")
    bookings = relationship("TransportBooking", back_populates="listing", cascade="all, delete-orphan")


class TransportBooking(Base):
    __tablename__ = "transport_bookings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    listing_id = Column(Integer, ForeignKey("transport_listings.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_name = Column(String(80), nullable=False)
    quantity_quintals = Column(Float, nullable=False)
    pickup_location = Column(String(200), nullable=False)
    delivery_destination = Column(String(200), nullable=False)
    pickup_date = Column(Date, nullable=False)
    estimated_distance_km = Column(Float, nullable=False)
    estimated_cost_inr = Column(Float, nullable=False)
    status = Column(String(30), nullable=False, default="Requested")  # Requested | Confirmed | In Transit | Delivered | Cancelled
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="bookings")
    listing = relationship("TransportListing", back_populates="bookings")


class ChatConversation(Base):
    __tablename__ = "chat_conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False, default="New Advisory Chat")
    language = Column(String(10), nullable=False, default="en")
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="conversations")
    messages = relationship(
        "ChatMessage",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at",
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("chat_conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    language = Column(String(10), nullable=False, default="en")
    source_mode = Column(String(40), nullable=False, default="DEMO FALLBACK")  # GEMINI LIVE | FAQ FALLBACK
    context_snapshot = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    conversation = relationship("ChatConversation", back_populates="messages")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(180), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(40), nullable=False, default="system")  # market | prediction | spoilage | logistics | system
    severity = Column(String(20), nullable=False, default="info")  # info | success | warning | critical
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    is_demo = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")
