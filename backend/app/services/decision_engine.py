"""The Farm-to-Market Intelligence Engine (Core Hackathon Differentiator).

Integrates:
1. Available market prices across nearby mandis (with LIVE / CACHED / DEMO label)
2. ML price forecast trend for the top candidate markets
3. Farmer's latest visual crop quality assessment (if present)
4. Post-harvest spoilage risk assessment
5. Matched transport listings & estimated freight cost
6. Transparent net realization ranking & plain-language explanation
"""

import math
from datetime import date, timedelta
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.ml.price_prediction.trainer import predict_prices
from app.ml.spoilage.risk_engine import assess_spoilage_risk
from app.models.models import (
    CropQualityAssessment,
    FarmerProfile,
    Market,
    TransportListing,
    TransportProvider,
    User,
)
from app.services.market_provider import market_provider
from app.utils.geo import estimate_transport_cost, estimated_road_distance_km


def build_farm_to_market_recommendation(
    db: Session,
    user: User,
    crop_name: str,
    quantity_quintals: float,
    storage_temp_c: float = 26.0,
    storage_humidity_pct: float = 70.0,
    crop_condition: str = "Good",
    harvest_date: date | None = None,
    horizon_days: int = 7,
) -> Dict[str, Any]:
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    origin_lat = profile.latitude if profile and profile.latitude is not None else 26.7271
    origin_lng = profile.longitude if profile and profile.longitude is not None else 88.3953
    origin_label = (
        f"{profile.village + ', ' if profile.village else ''}{profile.district}, {profile.state}"
        if profile
        else "Darjeeling, West Bengal"
    )

    # 1. Spoilage Risk
    h_date = harvest_date or (date.today() - timedelta(days=1))
    spoilage = assess_spoilage_risk(
        crop_name=crop_name,
        harvest_date=h_date,
        storage_temp_c=storage_temp_c,
        storage_humidity_pct=storage_humidity_pct,
        storage_condition="Ventilated Crates",
        transport_hours=4.0,
        crop_condition=crop_condition,
    )

    # 2. Latest Quality Assessment (if any for this user & crop)
    latest_quality = (
        db.query(CropQualityAssessment)
        .filter(
            CropQualityAssessment.user_id == user.id,
            CropQualityAssessment.crop_name.ilike(crop_name),
        )
        .order_by(CropQualityAssessment.created_at.desc())
        .first()
    )

    # 3. Market Prices
    price_bundle = market_provider.get_latest_prices(
        db,
        crop_name=crop_name,
        user_lat=origin_lat,
        user_lng=origin_lng,
        try_live=False,
    )
    records = price_bundle["records"]
    if not records:
        return {
            "crop_name": crop_name,
            "quantity_quintals": quantity_quintals,
            "origin_location": origin_label,
            "data_source": price_bundle["data_source"],
            "summary": f"No market price records available yet for {crop_name}.",
            "options": [],
            "spoilage": spoilage,
            "quality_assessment": None,
            "forecast": None,
            "factors": [],
        }

    # 4. Preload available transport listings
    listings = (
        db.query(TransportListing, TransportProvider)
        .join(TransportProvider, TransportProvider.id == TransportListing.provider_id)
        .filter(TransportListing.status == "Available")
        .all()
    )

    # Evaluate top 5 nearby / highest-price candidate markets
    markets_map = {m.id: m for m in db.query(Market).all()}
    candidates = sorted(
        records,
        key=lambda r: (r["distance_km"] if r.get("distance_km") is not None else 9999),
    )[:5]

    # Add highest modal price overall if not already in top 5 nearest
    highest_price_rec = max(records, key=lambda r: r["modal_price"])
    if all(c["market_id"] != highest_price_rec["market_id"] for c in candidates):
        candidates.append(highest_price_rec)

    options: List[Dict[str, Any]] = []
    for rec in candidates:
        m = markets_map.get(rec["market_id"])
        dest_lat = m.latitude if m else origin_lat
        dest_lng = m.longitude if m else origin_lng
        road_km = estimated_road_distance_km(origin_lat, origin_lng, dest_lat, dest_lng)

        # Match best available vehicle for this market / load (accounting for multi-trip loads)
        best_listing = None
        best_freight = None
        for lst, prov in listings:
            if lst.available_capacity_quintals <= 0:
                continue
            trips_needed = math.ceil(quantity_quintals / max(1.0, lst.available_capacity_quintals))
            if trips_needed == 1:
                rate_cost = estimate_transport_cost(
                    distance_km=road_km,
                    rate_per_km_inr=lst.rate_per_km_inr,
                    base_charge_inr=lst.base_charge_inr,
                    quantity_quintals=quantity_quintals,
                    capacity_quintals=lst.capacity_quintals,
                )
            else:
                per_trip_qty = quantity_quintals / trips_needed
                single_cost = estimate_transport_cost(
                    distance_km=road_km,
                    rate_per_km_inr=lst.rate_per_km_inr,
                    base_charge_inr=lst.base_charge_inr,
                    quantity_quintals=per_trip_qty,
                    capacity_quintals=lst.capacity_quintals,
                )
                rate_cost = round(single_cost * trips_needed, 0)
            # Small bonus if destination matches listing
            dest_bonus = 0.9 if rec["market_name"].lower() in lst.destination_market.lower() else 1.0
            reefer_pref = 0.92 if (spoilage["risk_category"] == "High" and lst.is_refrigerated) else 1.0
            single_trip_pref = 0.95 if trips_needed == 1 else 1.0
            effective_rank = rate_cost * dest_bonus * reefer_pref * single_trip_pref
            if best_freight is None or effective_rank < best_freight["rank"]:
                best_freight = {"cost": rate_cost, "rank": effective_rank, "trips": trips_needed}
                best_listing = (lst, prov)

        if best_freight:
            est_freight = best_freight["cost"]
            trip_suffix = f" ({best_freight['trips']} trips)" if best_freight["trips"] > 1 else ""
            transport_label = f"{best_listing[1].name} · {best_listing[0].vehicle_type}{trip_suffix}"
            is_reefer = best_listing[0].is_refrigerated
        else:
            est_trips = max(1, math.ceil(quantity_quintals / 50.0))
            est_freight = round((350.0 + road_km * 19.0) * est_trips, 0)
            transport_label = f"Standard Rate Estimate ({est_trips} trip{'s' if est_trips > 1 else ''})"
            is_reefer = False

        # Market-specific transit spoilage estimate using actual estimated haul hours
        est_hours = round(road_km / 38.0, 1)
        route_spoilage = assess_spoilage_risk(
            crop_name=crop_name,
            harvest_date=h_date,
            storage_temp_c=storage_temp_c,
            storage_humidity_pct=storage_humidity_pct,
            storage_condition="Refrigerated Van" if is_reefer else "Ventilated Crates",
            transport_hours=est_hours,
            crop_condition=crop_condition,
        )
        base_loss_pct = (route_spoilage["risk_score"] / 100.0) * min(0.16, 0.01 + est_hours * 0.0085)
        if is_reefer:
            base_loss_pct *= 0.45
        gross_revenue = round(rec["modal_price"] * quantity_quintals, 0)
        spoilage_loss_inr = round(gross_revenue * base_loss_pct, 0)
        net_realization = round(gross_revenue - est_freight - spoilage_loss_inr, 0)

        options.append({
            "market_id": rec["market_id"],
            "market_name": rec["market_name"],
            "state": rec["state"],
            "district": rec["district"],
            "modal_price_inr_qtl": rec["modal_price"],
            "arrival_tonnes": rec["arrival_tonnes"],
            "estimated_road_km": road_km,
            "estimated_transit_hours": round(est_hours, 1),
            "gross_revenue_inr": gross_revenue,
            "estimated_freight_inr": est_freight,
            "estimated_spoilage_loss_inr": spoilage_loss_inr,
            "spoilage_loss_pct": round(base_loss_pct * 100, 1),
            "net_realization_inr": net_realization,
            "net_per_quintal_inr": round(net_realization / max(1.0, quantity_quintals), 0),
            "matched_transport": transport_label,
            "is_refrigerated": is_reefer,
            "data_source": rec["data_source"],
        })

    options.sort(key=lambda o: o["net_realization_inr"], reverse=True)
    top_opt = options[0]
    nearest_opt = min(options, key=lambda o: o["estimated_road_km"])

    # 5. ML Forecast for recommended top market
    forecast = None
    try:
        forecast = predict_prices(db, crop_name=crop_name, market_id=top_opt["market_id"], horizon_days=horizon_days)
    except Exception:
        forecast = None

    # Build honest, grounded explanation
    factors = [
        f"Compared {len(options)} candidate markets using {price_bundle['data_source']} modal prices for {quantity_quintals:.0f} qtl of {crop_name}.",
        f"Estimated road freight (1.28× straight-line distance factor) and transit spoilage exposure ({spoilage['risk_category']} risk: {spoilage['risk_score']}/100) are subtracted from gross revenue.",
    ]
    if latest_quality:
        factors.append(
            f"Latest visual quality check ({latest_quality.created_at.date().isoformat()}): {latest_quality.quality_grade} ({latest_quality.model_mode})."
        )
    else:
        factors.append("No visual crop quality scan uploaded yet for this crop — grading quality is assumed 'Good'.")
    if forecast:
        factors.append(
            f"{horizon_days}-day ML price forecast at {top_opt['market_name']}: ₹{forecast['predicted_modal_price']:.0f}/qtl "
            f"({forecast['trend_direction']}, confidence: {forecast['confidence_level']})."
        )

    if top_opt["market_id"] != nearest_opt["market_id"]:
        price_diff = top_opt["modal_price_inr_qtl"] - nearest_opt["modal_price_inr_qtl"]
        net_diff = top_opt["net_realization_inr"] - nearest_opt["net_realization_inr"]
        summary = (
            f"{top_opt['market_name']} currently offers an estimated net realization of ₹{top_opt['net_realization_inr']:,.0f} "
            f"(₹{net_diff:,.0f} ahead of nearest market {nearest_opt['market_name']}), driven by a "
            f"₹{price_diff:,.0f}/qtl higher modal price after accounting for ₹{top_opt['estimated_freight_inr']:,.0f} estimated freight "
            f"and ~{top_opt['spoilage_loss_pct']:.1f}% estimated transit spoilage risk. "
            f"Verify live mandi rates and physical road distance before dispatch."
        )
    else:
        summary = (
            f"{top_opt['market_name']} (your nearest evaluated mandi at ~{top_opt['estimated_road_km']} km) "
            f"shows the strongest estimated net realization of ₹{top_opt['net_realization_inr']:,.0f} "
            f"once transport cost (₹{top_opt['estimated_freight_inr']:,.0f}) and {spoilage['risk_category'].lower()} spoilage risk are factored in."
        )

    return {
        "crop_name": crop_name,
        "quantity_quintals": quantity_quintals,
        "origin_location": origin_label,
        "data_source": price_bundle["data_source"],
        "summary": summary,
        "recommended_market": top_opt,
        "options": options,
        "spoilage": spoilage,
        "quality_assessment": (
            {
                "quality_grade": latest_quality.quality_grade,
                "confidence_score": latest_quality.confidence_score,
                "model_mode": latest_quality.model_mode,
                "created_at": latest_quality.created_at.isoformat(),
            }
            if latest_quality
            else None
        ),
        "forecast": (
            {
                "horizon_days": forecast["horizon_days"],
                "current_modal_price": forecast["current_modal_price"],
                "predicted_modal_price": forecast["predicted_modal_price"],
                "predicted_low": forecast["predicted_low"],
                "predicted_high": forecast["predicted_high"],
                "trend_direction": forecast["trend_direction"],
                "confidence_level": forecast["confidence_level"],
                "model_used": forecast["model_used"],
            }
            if forecast
            else None
        ),
        "factors": factors,
    }
