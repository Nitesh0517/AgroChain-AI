"""Analytics and reports router with CSV export."""

import csv
import io
from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    Crop,
    CropQualityAssessment,
    Market,
    MarketPrice,
    PricePrediction,
    SpoilageAssessment,
    TransportBooking,
    User,
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview")
def get_analytics_overview(
    days: int = Query(default=60, ge=7, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cutoff = date.today() - timedelta(days=days)
    crops = db.query(Crop).filter(Crop.user_id == current_user.id).all()
    spoilage = (
        db.query(SpoilageAssessment)
        .filter(SpoilageAssessment.user_id == current_user.id)
        .order_by(SpoilageAssessment.created_at.asc())
        .all()
    )
    bookings = db.query(TransportBooking).filter(TransportBooking.user_id == current_user.id).all()
    preds = db.query(PricePrediction).filter(PricePrediction.user_id == current_user.id).count()
    quality_cnt = db.query(CropQualityAssessment).filter(CropQualityAssessment.user_id == current_user.id).count()

    total_est_freight = round(sum(b.estimated_cost_inr for b in bookings if b.status != "Cancelled"), 0)

    # Latest avg price across crops for inventory valuation estimate
    sub = (
        db.query(MarketPrice.crop_name, func.avg(MarketPrice.modal_price).label("avg_p"))
        .filter(MarketPrice.price_date >= date.today() - timedelta(days=7))
        .group_by(MarketPrice.crop_name)
        .all()
    )
    avg_price_map = {r.crop_name.lower(): float(r.avg_p) for r in sub}
    est_inventory_value = round(
        sum(c.quantity_quintals * avg_price_map.get(c.crop_name.lower(), 2000.0) for c in crops), 0
    )

    return {
        "data_source": "DEMO DATA / USER RECORDS",
        "range_days": days,
        "kpis": {
            "total_inventory_quintals": round(sum(c.quantity_quintals for c in crops), 1),
            "estimated_inventory_value_inr": est_inventory_value,
            "total_bookings": len(bookings),
            "total_estimated_freight_inr": total_est_freight,
            "predictions_generated": preds,
            "quality_scans": quality_cnt,
            "spoilage_checks": len(spoilage),
            "avg_spoilage_risk": round(sum(s.risk_score for s in spoilage) / len(spoilage), 1) if spoilage else 0.0,
        },
        "spoilage_history": [
            {
                "date": s.created_at.date().isoformat(),
                "crop_name": s.crop_name,
                "risk_score": s.risk_score,
                "risk_category": s.risk_category,
            }
            for s in spoilage
            if s.created_at.date() >= cutoff
        ],
        "booking_status_breakdown": [
            {"status": st, "count": len([b for b in bookings if b.status == st])}
            for st in ["Requested", "Confirmed", "In Transit", "Delivered", "Cancelled"]
            if any(b.status == st for b in bookings)
        ],
    }


@router.get("/crops")
def get_crop_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    crops = db.query(Crop).filter(Crop.user_id == current_user.id).all()
    by_name: dict[str, dict] = {}
    for c in crops:
        entry = by_name.setdefault(
            c.crop_name,
            {"crop_name": c.crop_name, "category": c.category, "quantity_quintals": 0.0, "lots": 0, "statuses": []},
        )
        entry["quantity_quintals"] = round(entry["quantity_quintals"] + c.quantity_quintals, 1)
        entry["lots"] += 1
        entry["statuses"].append(c.status)
    return {"crops": list(by_name.values()), "data_source": "USER RECORDS"}


@router.get("/markets")
def get_market_analytics(
    crop: Optional[str] = None,
    days: int = Query(default=45, ge=7, le=180),
    db: Session = Depends(get_db),
):
    cutoff = date.today() - timedelta(days=days)
    q = db.query(
        Market.name.label("market_name"),
        Market.state,
        func.avg(MarketPrice.modal_price).label("avg_modal"),
        func.min(MarketPrice.min_price).label("min_p"),
        func.max(MarketPrice.max_price).label("max_p"),
        func.sum(MarketPrice.arrival_tonnes).label("total_arrivals"),
    ).join(Market, Market.id == MarketPrice.market_id).filter(MarketPrice.price_date >= cutoff)
    if crop:
        q = q.filter(MarketPrice.crop_name.ilike(crop))
    rows = q.group_by(Market.id, Market.name, Market.state).order_by(func.avg(MarketPrice.modal_price).desc()).all()

    return {
        "crop": crop or "All Crops",
        "range_days": days,
        "data_source": "DEMO DATA",
        "markets": [
            {
                "market_name": r.market_name,
                "state": r.state,
                "avg_modal_price": round(float(r.avg_modal), 0),
                "min_price": round(float(r.min_p), 0),
                "max_price": round(float(r.max_p), 0),
                "total_arrivals_tonnes": round(float(r.total_arrivals), 1),
            }
            for r in rows
        ],
    }


@router.get("/export-csv")
def export_report_csv(
    crop: Optional[str] = None,
    days: int = Query(default=30, ge=7, le=180),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cutoff = date.today() - timedelta(days=days)
    q = (
        db.query(MarketPrice, Market)
        .join(Market, Market.id == MarketPrice.market_id)
        .filter(MarketPrice.price_date >= cutoff)
    )
    if crop:
        q = q.filter(MarketPrice.crop_name.ilike(crop))
    rows = q.order_by(MarketPrice.price_date.desc()).limit(500).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Date", "Market", "State", "District", "Crop", "Min Price (INR/qtl)", "Max Price (INR/qtl)", "Modal Price (INR/qtl)", "Arrivals (tonnes)", "Data Source"])
    for mp, m in rows:
        writer.writerow([
            mp.price_date.isoformat(),
            m.name,
            m.state,
            m.district,
            mp.crop_name,
            mp.min_price,
            mp.max_price,
            mp.modal_price,
            mp.arrival_tonnes,
            mp.data_source,
        ])
    buf.seek(0)
    filename = f"agrochain_market_report_{(crop or 'all').lower()}_{days}d.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
