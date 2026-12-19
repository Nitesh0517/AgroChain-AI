"""Admin & Data Management router (protected by admin role)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_admin
from app.models.models import (
    Crop,
    CropQualityAssessment,
    Market,
    MarketPrice,
    PricePrediction,
    SpoilageAssessment,
    TransportBooking,
    TransportListing,
    TransportProvider,
    User,
)

router = APIRouter(prefix="/api/admin", tags=["Admin & Data Management"])


@router.get("/overview")
def admin_overview(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return {
        "counts": {
            "users": db.query(User).count(),
            "crops": db.query(Crop).count(),
            "markets": db.query(Market).count(),
            "market_prices": db.query(MarketPrice).count(),
            "predictions": db.query(PricePrediction).count(),
            "quality_assessments": db.query(CropQualityAssessment).count(),
            "spoilage_assessments": db.query(SpoilageAssessment).count(),
            "transport_providers": db.query(TransportProvider).count(),
            "transport_listings": db.query(TransportListing).count(),
            "transport_bookings": db.query(TransportBooking).count(),
        },
        "users": [
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "role": u.role,
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat(),
            }
            for u in db.query(User).order_by(User.created_at.desc()).limit(25).all()
        ],
    }
