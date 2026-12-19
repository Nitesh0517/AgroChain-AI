"""Post-harvest spoilage risk router."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.ml.spoilage.risk_engine import assess_spoilage_risk
from app.models.models import Notification, SpoilageAssessment, User
from app.schemas.schemas import SpoilageAssessmentOut, SpoilageAssessRequest

router = APIRouter(prefix="/api/spoilage", tags=["Spoilage Risk"])


@router.post("/assess", response_model=SpoilageAssessmentOut, status_code=status.HTTP_201_CREATED)
def run_spoilage_assessment(
    payload: SpoilageAssessRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = assess_spoilage_risk(
        crop_name=payload.crop_name,
        harvest_date=payload.harvest_date,
        storage_temp_c=payload.storage_temp_c,
        storage_humidity_pct=payload.storage_humidity_pct,
        storage_condition=payload.storage_condition,
        transport_hours=payload.transport_hours,
        crop_condition=payload.crop_condition,
    )

    record = SpoilageAssessment(
        user_id=current_user.id,
        crop_name=result["crop_name"],
        harvest_date=payload.harvest_date,
        storage_temp_c=payload.storage_temp_c,
        storage_humidity_pct=payload.storage_humidity_pct,
        storage_condition=payload.storage_condition,
        transport_hours=payload.transport_hours,
        crop_condition=payload.crop_condition,
        risk_score=result["risk_score"],
        risk_category=result["risk_category"],
        contributing_factors=result["contributing_factors"],
        storage_recommendations=result["storage_recommendations"],
        transport_recommendations=result["transport_recommendations"],
        estimated_safe_window_days=result["estimated_safe_window_days"],
        methodology=result["methodology"],
    )
    db.add(record)

    if result["risk_category"] == "High":
        db.add(
            Notification(
                user_id=current_user.id,
                title=f"High Spoilage Risk: {result['crop_name']}",
                message=f"Assessment scored {result['risk_score']}/100. Prioritize cooler storage or rapid nearby dispatch.",
                category="spoilage",
                severity="critical",
                is_demo=False,
            )
        )

    db.commit()
    db.refresh(record)
    return SpoilageAssessmentOut.model_validate(record)


@router.get("/history", response_model=list[SpoilageAssessmentOut])
def get_spoilage_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(SpoilageAssessment)
        .filter(SpoilageAssessment.user_id == current_user.id)
        .order_by(SpoilageAssessment.created_at.desc())
        .limit(25)
        .all()
    )
    return [SpoilageAssessmentOut.model_validate(r) for r in rows]
