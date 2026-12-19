"""Farm-to-Market Intelligence Engine router."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User
from app.schemas.schemas import DecisionEngineRequest
from app.services.decision_engine import build_farm_to_market_recommendation

router = APIRouter(prefix="/api/decision-engine", tags=["Farm-to-Market Engine"])


@router.post("/recommend")
def get_recommendation(
    payload: DecisionEngineRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return build_farm_to_market_recommendation(
        db=db,
        user=current_user,
        crop_name=payload.crop_name,
        quantity_quintals=payload.quantity_quintals,
        storage_temp_c=payload.storage_temp_c or 26.0,
        storage_humidity_pct=payload.storage_humidity_pct or 70.0,
        crop_condition=payload.crop_condition or "Good",
        harvest_date=payload.harvest_date,
        horizon_days=payload.horizon_days,
    )
