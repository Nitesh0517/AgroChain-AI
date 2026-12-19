"""Farmer profile, farm plots, crop inventory, and dashboard aggregation router."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    Crop,
    Farm,
    FarmerProfile,
    Notification,
    PricePrediction,
    SpoilageAssessment,
    TransportBooking,
    User,
)
from app.schemas.schemas import (
    CropCreate,
    CropOut,
    CropUpdate,
    FarmCreate,
    FarmOut,
    ProfileUpdateRequest,
    UserOut,
)
from app.services.market_provider import market_provider
from app.services.weather_service import get_weather

router = APIRouter(prefix="/api/farmer", tags=["Farmer & Dashboard"])


@router.get("/profile", response_model=UserOut)
def get_profile(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    if not profile:
        profile = FarmerProfile(user_id=current_user.id)
        db.add(profile)

    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.mobile_number is not None:
        current_user.mobile_number = payload.mobile_number.strip()
    if payload.state is not None:
        profile.state = payload.state.strip()
    if payload.district is not None:
        profile.district = payload.district.strip()
    if payload.village is not None:
        profile.village = payload.village.strip()
    if payload.preferred_language is not None:
        profile.preferred_language = payload.preferred_language
    if payload.farm_size_acres is not None:
        profile.farm_size_acres = payload.farm_size_acres
    if payload.primary_crops is not None:
        profile.primary_crops = payload.primary_crops
    if payload.latitude is not None:
        profile.latitude = payload.latitude
    if payload.longitude is not None:
        profile.longitude = payload.longitude

    db.commit()
    db.refresh(current_user)
    return UserOut.model_validate(current_user)


@router.get("/farms", response_model=list[FarmOut])
def list_farms(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = db.query(Farm).filter(Farm.user_id == current_user.id).order_by(Farm.created_at.desc()).all()
    return [FarmOut.model_validate(r) for r in rows]


@router.post("/farms", response_model=FarmOut, status_code=status.HTTP_201_CREATED)
def create_farm(
    payload: FarmCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    farm = Farm(user_id=current_user.id, **payload.model_dump())
    db.add(farm)
    db.commit()
    db.refresh(farm)
    return FarmOut.model_validate(farm)


@router.get("/crops", response_model=list[CropOut])
def list_crops(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = db.query(Crop).filter(Crop.user_id == current_user.id).order_by(Crop.created_at.desc()).all()
    return [CropOut.model_validate(r) for r in rows]


@router.post("/crops", response_model=CropOut, status_code=status.HTTP_201_CREATED)
def create_crop(
    payload: CropCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.farm_id:
        farm = db.query(Farm).filter(Farm.id == payload.farm_id, Farm.user_id == current_user.id).first()
        if not farm:
            raise HTTPException(status_code=404, detail="Selected farm plot not found.")
    crop = Crop(user_id=current_user.id, is_demo=False, **payload.model_dump())
    db.add(crop)
    db.commit()
    db.refresh(crop)
    return CropOut.model_validate(crop)


@router.patch("/crops/{crop_id}", response_model=CropOut)
def update_crop(
    crop_id: int,
    payload: CropUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    crop = db.query(Crop).filter(Crop.id == crop_id, Crop.user_id == current_user.id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop record not found.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(crop, field, val)
    db.commit()
    db.refresh(crop)
    return CropOut.model_validate(crop)


@router.delete("/crops/{crop_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_crop(
    crop_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    crop = db.query(Crop).filter(Crop.id == crop_id, Crop.user_id == current_user.id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop record not found.")
    db.delete(crop)
    db.commit()


@router.get("/dashboard")
def get_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    crops = db.query(Crop).filter(Crop.user_id == current_user.id).all()
    farms = db.query(Farm).filter(Farm.user_id == current_user.id).all()

    lat = profile.latitude if profile and profile.latitude is not None else 26.7271
    lng = profile.longitude if profile and profile.longitude is not None else 88.3953
    loc_label = f"{profile.district}, {profile.state}" if profile else "Siliguri, West Bengal"

    weather = get_weather(lat=lat, lon=lng, location_label=loc_label)

    focus_crop = crops[0].crop_name if crops else (profile.primary_crops[0] if profile and profile.primary_crops else "Tomato")
    prices_bundle = market_provider.get_latest_prices(
        db=db, crop_name=focus_crop, user_lat=lat, user_lng=lng, try_live=False
    )
    opportunities = sorted(prices_bundle["records"], key=lambda r: r["modal_price"], reverse=True)[:5]

    spoilage_alerts = (
        db.query(SpoilageAssessment)
        .filter(SpoilageAssessment.user_id == current_user.id)
        .order_by(SpoilageAssessment.created_at.desc())
        .limit(4)
        .all()
    )
    recent_predictions = (
        db.query(PricePrediction)
        .filter(PricePrediction.user_id == current_user.id)
        .order_by(PricePrediction.created_at.desc())
        .limit(3)
        .all()
    )
    bookings = (
        db.query(TransportBooking)
        .filter(TransportBooking.user_id == current_user.id)
        .order_by(TransportBooking.created_at.desc())
        .limit(4)
        .all()
    )
    unread_notifications = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read == False)
        .count()
    )

    total_qty = round(sum(c.quantity_quintals for c in crops), 1)
    best_price = opportunities[0]["modal_price"] if opportunities else 0
    avg_price = (
        round(sum(r["modal_price"] for r in opportunities) / len(opportunities), 0)
        if opportunities
        else 0
    )

    recommendations = []
    if len(opportunities) >= 2:
        top, low = opportunities[0], opportunities[-1]
        spread = top["modal_price"] - low["modal_price"]
        if spread > 120:
            recommendations.append({
                "title": f"Price Spread Detected for {focus_crop}",
                "detail": f"{top['market_name']} shows ₹{top['modal_price']:.0f}/qtl vs ₹{low['modal_price']:.0f}/qtl at {low['market_name']} ({prices_bundle['data_source']}). Compare freight cost before selecting.",
                "type": "market",
            })
    if spoilage_alerts and spoilage_alerts[0].risk_category in ("Moderate", "High"):
        sa = spoilage_alerts[0]
        recommendations.append({
            "title": f"{sa.risk_category} Spoilage Risk on {sa.crop_name}",
            "detail": f"Latest check scored {sa.risk_score:.0f}/100. {sa.storage_recommendations[0] if sa.storage_recommendations else ''}",
            "type": "spoilage",
        })
    recommendations.append({
        "title": "Run the Farm-to-Market Intelligence Engine",
        "detail": "Combine mandi prices, spoilage exposure, and vehicle freight estimates in one unified recommendation below.",
        "type": "engine",
    })

    return {
        "farmer": UserOut.model_validate(current_user).model_dump(),
        "location": loc_label,
        "weather": weather,
        "focus_crop": focus_crop,
        "summary": {
            "total_farms": len(farms),
            "registered_crops_count": len(crops),
            "total_inventory_quintals": total_qty,
            "best_modal_price": best_price,
            "avg_modal_price": avg_price,
            "active_bookings": len([b for b in bookings if b.status in ("Requested", "Confirmed", "In Transit")]),
            "unread_notifications": unread_notifications,
        },
        "crops": [CropOut.model_validate(c).model_dump() for c in crops],
        "nearby_opportunities": opportunities,
        "market_data_source": prices_bundle["data_source"],
        "spoilage_alerts": [
            {
                "id": s.id,
                "crop_name": s.crop_name,
                "risk_score": s.risk_score,
                "risk_category": s.risk_category,
                "estimated_safe_window_days": s.estimated_safe_window_days,
                "created_at": s.created_at.isoformat(),
            }
            for s in spoilage_alerts
        ],
        "recent_predictions": [
            {
                "id": p.id,
                "crop_name": p.crop_name,
                "market_name": p.market_name,
                "current_modal_price": p.current_modal_price,
                "predicted_modal_price": p.predicted_modal_price,
                "trend_direction": p.trend_direction,
                "confidence_level": p.confidence_level,
                "horizon_days": p.horizon_days,
                "data_source": p.data_source,
            }
            for p in recent_predictions
        ],
        "logistics_updates": [
            {
                "id": b.id,
                "crop_name": b.crop_name,
                "quantity_quintals": b.quantity_quintals,
                "delivery_destination": b.delivery_destination,
                "pickup_date": b.pickup_date.isoformat(),
                "estimated_cost_inr": b.estimated_cost_inr,
                "status": b.status,
            }
            for b in bookings
        ],
        "recommendations": recommendations,
    }
