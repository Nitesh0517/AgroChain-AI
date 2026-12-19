"""Market Intelligence router: markets, current prices, comparison, history."""

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import distinct, func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_optional_user
from app.models.models import FarmerProfile, Market, MarketPrice, User
from app.schemas.schemas import MarketOut
from app.services.market_provider import market_provider
from app.utils.geo import haversine_km

router = APIRouter(prefix="/api/markets", tags=["Market Intelligence"])


@router.get("")
def list_markets(
    state: Optional[str] = None,
    district: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    q = db.query(Market)
    if state:
        q = q.filter(Market.state.ilike(f"%{state}%"))
    if district:
        q = q.filter(Market.district.ilike(f"%{district}%"))
    if search:
        q = q.filter(
            (Market.name.ilike(f"%{search}%")) | (Market.district.ilike(f"%{search}%")) | (Market.state.ilike(f"%{search}%"))
        )
    markets = q.order_by(Market.state, Market.name).all()

    profile = None
    if current_user:
        profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()

    items = []
    for m in markets:
        out = MarketOut.model_validate(m).model_dump()
        if profile and profile.latitude is not None and profile.longitude is not None:
            out["distance_km"] = haversine_km(profile.latitude, profile.longitude, m.latitude, m.longitude)
        else:
            out["distance_km"] = None
        items.append(out)

    return {
        "markets": items,
        "count": len(items),
        "states": [r[0] for r in db.query(Market.state).distinct().order_by(Market.state).all()],
        "crops": [r[0] for r in db.query(MarketPrice.crop_name).distinct().order_by(MarketPrice.crop_name).all()],
        "categories": [r[0] for r in db.query(MarketPrice.category).distinct().order_by(MarketPrice.category).all()],
    }


@router.get("/prices")
def get_market_prices(
    crop: Optional[str] = None,
    category: Optional[str] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    market_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    profile = None
    if current_user:
        profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    return market_provider.get_latest_prices(
        db=db,
        crop_name=crop,
        category=category,
        state=state,
        district=district,
        market_id=market_id,
        user_lat=profile.latitude if profile else 26.7271,
        user_lng=profile.longitude if profile else 88.3953,
    )


@router.get("/compare")
def compare_markets(
    crop: str = Query(..., min_length=2),
    state: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    profile = None
    if current_user:
        profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    bundle = market_provider.get_latest_prices(
        db=db,
        crop_name=crop,
        state=state,
        user_lat=profile.latitude if profile else 26.7271,
        user_lng=profile.longitude if profile else 88.3953,
        try_live=False,
    )
    records = sorted(bundle["records"], key=lambda r: r["modal_price"], reverse=True)
    if not records:
        return {
            "crop": crop,
            "markets": [],
            "spread_inr": 0,
            "highest_market": None,
            "lowest_market": None,
            "average_modal": 0,
            "data_source": bundle["data_source"],
        }

    modal_vals = [r["modal_price"] for r in records]
    return {
        "crop": crop,
        "markets": records,
        "spread_inr": round(max(modal_vals) - min(modal_vals), 0),
        "highest_market": records[0],
        "lowest_market": records[-1],
        "average_modal": round(sum(modal_vals) / len(modal_vals), 0),
        "data_source": bundle["data_source"],
        "updated_at": bundle["updated_at"],
    }


@router.get("/history")
def get_price_history(
    crop: str = Query(..., min_length=2),
    market_id: Optional[int] = None,
    days: int = Query(default=90, ge=7, le=365),
    db: Session = Depends(get_db),
):
    cutoff = date.today() - timedelta(days=days)
    if market_id:
        market = db.query(Market).filter(Market.id == market_id).first()
        if not market:
            raise HTTPException(status_code=404, detail="Market not found.")
        rows = (
            db.query(MarketPrice)
            .filter(
                MarketPrice.market_id == market_id,
                MarketPrice.crop_name.ilike(crop),
                MarketPrice.price_date >= cutoff,
            )
            .order_by(MarketPrice.price_date.asc())
            .all()
        )
        return {
            "crop": crop,
            "market_id": market.id,
            "market_name": market.name,
            "data_source": rows[-1].data_source if rows else "DEMO DATA",
            "series": [
                {
                    "date": r.price_date.isoformat(),
                    "min_price": r.min_price,
                    "max_price": r.max_price,
                    "modal_price": r.modal_price,
                    "arrival_tonnes": r.arrival_tonnes,
                }
                for r in rows
            ],
        }

    # Aggregate daily average across markets when no market_id supplied
    rows = (
        db.query(
            MarketPrice.price_date,
            func.avg(MarketPrice.min_price).label("min_p"),
            func.avg(MarketPrice.max_price).label("max_p"),
            func.avg(MarketPrice.modal_price).label("modal_p"),
            func.sum(MarketPrice.arrival_tonnes).label("arrivals"),
        )
        .filter(MarketPrice.crop_name.ilike(crop), MarketPrice.price_date >= cutoff)
        .group_by(MarketPrice.price_date)
        .order_by(MarketPrice.price_date.asc())
        .all()
    )
    return {
        "crop": crop,
        "market_id": None,
        "market_name": "All Tracked Markets (Average)",
        "data_source": "DEMO DATA",
        "series": [
            {
                "date": r.price_date.isoformat(),
                "min_price": round(float(r.min_p), 0),
                "max_price": round(float(r.max_p), 0),
                "modal_price": round(float(r.modal_p), 0),
                "arrival_tonnes": round(float(r.arrivals), 1),
            }
            for r in rows
        ],
    }
