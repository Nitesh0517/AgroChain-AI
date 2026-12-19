"""AI Price Prediction router."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.ml.price_prediction.trainer import get_model_metrics_summary, predict_prices
from app.models.models import Market, PricePrediction, User
from app.schemas.schemas import PricePredictionOut, PricePredictionRequest

router = APIRouter(prefix="/api/predictions", tags=["Price Prediction"])


@router.post("/price")
def create_price_prediction(
    payload: PricePredictionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    market_id = payload.market_id
    if not market_id and payload.market_name:
        m = db.query(Market).filter(Market.name.ilike(f"%{payload.market_name}%")).first()
        market_id = m.id if m else None

    try:
        result = predict_prices(
            db=db,
            crop_name=payload.crop_name.strip(),
            market_id=market_id,
            horizon_days=payload.horizon_days,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    record = PricePrediction(
        user_id=current_user.id,
        crop_name=result["crop_name"],
        market_id=result["market_id"],
        market_name=result["market_name"],
        horizon_days=result["horizon_days"],
        current_modal_price=result["current_modal_price"],
        predicted_modal_price=result["predicted_modal_price"],
        predicted_low=result["predicted_low"],
        predicted_high=result["predicted_high"],
        trend_direction=result["trend_direction"],
        confidence_level=result["confidence_level"],
        model_used=result["model_used"],
        metrics_json=result["metrics_json"],
        forecast_points=result["forecast_points"],
        data_source=result["data_source"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        **result,
        "id": record.id,
        "created_at": record.created_at.isoformat(),
    }


@router.get("/history", response_model=list[PricePredictionOut])
def get_prediction_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(PricePrediction)
        .filter(PricePrediction.user_id == current_user.id)
        .order_by(PricePrediction.created_at.desc())
        .limit(25)
        .all()
    )
    return [PricePredictionOut.model_validate(r) for r in rows]


@router.get("/model-metrics")
def get_model_metrics(db: Session = Depends(get_db)):
    return {
        "models": get_model_metrics_summary(db),
        "methodology": (
            "Chronological 80/20 split evaluating Linear Regression (baseline), "
            "Random Forest Regressor, and Gradient Boosting Regressor using lag, rolling, arrival, and cyclical calendar features."
        ),
    }
