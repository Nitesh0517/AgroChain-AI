"""Explainable crop-physiology baseline spoilage risk engine.

Models risk transparently using published horticultural storage ranges
(temperature deviation, relative humidity deviation, crop condition,
time since harvest, storage method, and transit duration).
"""

from datetime import date
from typing import Any, Dict, List

CROP_PHYSIOLOGY: Dict[str, Dict[str, Any]] = {
    "Tomato": {"opt_t_min": 12.0, "opt_t_max": 15.0, "opt_rh_min": 85.0, "opt_rh_max": 92.0, "base_days": 7.0, "perishability": 1.35},
    "Potato": {"opt_t_min": 4.0, "opt_t_max": 10.0, "opt_rh_min": 85.0, "opt_rh_max": 95.0, "base_days": 35.0, "perishability": 0.65},
    "Onion": {"opt_t_min": 0.0, "opt_t_max": 5.0, "opt_rh_min": 65.0, "opt_rh_max": 72.0, "base_days": 45.0, "perishability": 0.55},
    "Mango": {"opt_t_min": 10.0, "opt_t_max": 13.0, "opt_rh_min": 85.0, "opt_rh_max": 90.0, "base_days": 8.0, "perishability": 1.3},
    "Banana": {"opt_t_min": 13.0, "opt_t_max": 15.0, "opt_rh_min": 85.0, "opt_rh_max": 95.0, "base_days": 7.0, "perishability": 1.4},
    "Apple": {"opt_t_min": 0.0, "opt_t_max": 4.0, "opt_rh_min": 90.0, "opt_rh_max": 95.0, "base_days": 40.0, "perishability": 0.6},
    "Rice": {"opt_t_min": 15.0, "opt_t_max": 25.0, "opt_rh_min": 50.0, "opt_rh_max": 65.0, "base_days": 180.0, "perishability": 0.25},
    "Wheat": {"opt_t_min": 15.0, "opt_t_max": 25.0, "opt_rh_min": 50.0, "opt_rh_max": 65.0, "base_days": 180.0, "perishability": 0.25},
}

DEFAULT_PROFILE = {"opt_t_min": 10.0, "opt_t_max": 16.0, "opt_rh_min": 80.0, "opt_rh_max": 90.0, "base_days": 10.0, "perishability": 1.0}


def assess_spoilage_risk(
    crop_name: str,
    harvest_date: date,
    storage_temp_c: float,
    storage_humidity_pct: float,
    storage_condition: str,
    transport_hours: float,
    crop_condition: str,
) -> Dict[str, Any]:
    """Compute explainable spoilage risk score (0–100) and tailored recommendations."""
    key = next((k for k in CROP_PHYSIOLOGY if k.lower() == crop_name.strip().lower()), crop_name.strip().title())
    prof = CROP_PHYSIOLOGY.get(key, DEFAULT_PROFILE)
    factors: List[Dict[str, Any]] = []
    storage_recs: List[str] = []
    transport_recs: List[str] = []

    # 1. Temperature deviation (max ~35 pts)
    if storage_temp_c > prof["opt_t_max"]:
        delta_t = storage_temp_c - prof["opt_t_max"]
        t_pts = min(36.0, delta_t * 2.1 * prof["perishability"])
        impact = "High" if t_pts >= 18 else "Moderate"
        factors.append({
            "factor": "Storage Temperature",
            "impact": impact,
            "score_contribution": round(t_pts, 1),
            "detail": f"{storage_temp_c:.1f}°C is {delta_t:.1f}°C above the recommended {prof['opt_t_min']:.0f}–{prof['opt_t_max']:.0f}°C range, accelerating respiration.",
        })
        storage_recs.append(
            f"Cool produce closer to {prof['opt_t_min']:.0f}–{prof['opt_t_max']:.0f}°C using shade, evaporative cooling, or cold storage."
        )
    elif storage_temp_c < prof["opt_t_min"]:
        delta_t = prof["opt_t_min"] - storage_temp_c
        t_pts = min(22.0, delta_t * 1.6)
        factors.append({
            "factor": "Chilling Sensitivity",
            "impact": "Moderate" if t_pts >= 10 else "Low",
            "score_contribution": round(t_pts, 1),
            "detail": f"{storage_temp_c:.1f}°C is {delta_t:.1f}°C below optimal range, risking chilling injury.",
        })
        storage_recs.append("Avoid excessive chilling below recommended temperature threshold.")
    else:
        t_pts = 3.0
        factors.append({
            "factor": "Storage Temperature",
            "impact": "Low",
            "score_contribution": 3.0,
            "detail": f"{storage_temp_c:.1f}°C lies within the optimal {prof['opt_t_min']:.0f}–{prof['opt_t_max']:.0f}°C window.",
        })

    # 2. Relative humidity deviation (max ~22 pts)
    if storage_humidity_pct > prof["opt_rh_max"]:
        delta_rh = storage_humidity_pct - prof["opt_rh_max"]
        rh_pts = min(22.0, delta_rh * (1.2 if key in ("Onion", "Rice", "Wheat") else 0.9))
        factors.append({
            "factor": "Excess Humidity",
            "impact": "High" if rh_pts >= 14 else "Moderate",
            "score_contribution": round(rh_pts, 1),
            "detail": f"{storage_humidity_pct:.0f}% RH exceeds optimal {prof['opt_rh_min']:.0f}–{prof['opt_rh_max']:.0f}% RH, raising fungal/rot risk.",
        })
        storage_recs.append("Increase cross-ventilation or use moisture-absorbing liners / raised racks.")
    elif storage_humidity_pct < prof["opt_rh_min"]:
        delta_rh = prof["opt_rh_min"] - storage_humidity_pct
        rh_pts = min(18.0, delta_rh * 0.55)
        factors.append({
            "factor": "Low Humidity",
            "impact": "Moderate" if rh_pts >= 10 else "Low",
            "score_contribution": round(rh_pts, 1),
            "detail": f"{storage_humidity_pct:.0f}% RH is below optimal range, potentially causing shriveling/weight loss.",
        })
        storage_recs.append("Use damp jute covers or breathable crates to retain produce moisture.")
    else:
        rh_pts = 2.0
        factors.append({
            "factor": "Relative Humidity",
            "impact": "Low",
            "score_contribution": 2.0,
            "detail": f"{storage_humidity_pct:.0f}% RH is within the ideal range for {key}.",
        })

    # 3. Age since harvest (max ~22 pts)
    days_since_harvest = max(0, (date.today() - harvest_date).days)
    age_ratio = days_since_harvest / max(1.0, prof["base_days"])
    age_pts = min(24.0, age_ratio * 28.0)
    factors.append({
        "factor": "Time Since Harvest",
        "impact": "High" if age_pts >= 14 else ("Moderate" if age_pts >= 6 else "Low"),
        "score_contribution": round(age_pts, 1),
        "detail": f"{days_since_harvest} day(s) since harvest relative to typical ambient window (~{prof['base_days']:.0f} days).",
    })

    # 4. Crop physical condition (max ~20 pts)
    cond_map = {
        "Excellent": 0.0,
        "Good": 3.0,
        "Fair / Minor Bruising": 12.0,
        "Damaged / Overripe": 22.0,
    }
    cond_pts = cond_map.get(crop_condition, 6.0)
    if cond_pts >= 10:
        factors.append({
            "factor": "Crop Condition",
            "impact": "High" if cond_pts >= 18 else "Moderate",
            "score_contribution": round(cond_pts, 1),
            "detail": f"Reported condition '{crop_condition}' speeds up moisture loss and microbial entry.",
        })
        storage_recs.append("Separate bruised or overripe pieces immediately to prevent secondary spoilage.")

    # 5. Storage infrastructure modifier
    sc_lower = storage_condition.lower()
    if "cold" in sc_lower or "reefer" in sc_lower:
        storage_mod = -8.0
    elif "crate" in sc_lower or "ventilated" in sc_lower or "raised" in sc_lower:
        storage_mod = -2.0
    elif "open" in sc_lower or "floor" in sc_lower or "heap" in sc_lower:
        storage_mod = 8.0
        storage_recs.append("Avoid stacking directly on warm ground; transfer into ventilated crates or pallets.")
    else:
        storage_mod = 1.5

    # 6. Transport duration (max ~16 pts)
    tr_pts = min(16.0, transport_hours * 1.15 * prof["perishability"])
    if transport_hours > 0:
        factors.append({
            "factor": "Transit Duration",
            "impact": "High" if tr_pts >= 10 else ("Moderate" if tr_pts >= 5 else "Low"),
            "score_contribution": round(tr_pts, 1),
            "detail": f"Planned {transport_hours:.1f} hr journey exposes {key.lower()} to vibration and ambient heat.",
        })

    raw_score = t_pts + rh_pts + age_pts + cond_pts + tr_pts + storage_mod
    risk_score = round(max(4.0, min(98.0, raw_score)), 1)

    if risk_score >= 65:
        category = "High"
        transport_recs.append("Prioritize the nearest viable mandi or book refrigerated transport immediately.")
        transport_recs.append("Schedule dispatch during early morning or late evening to reduce heat load.")
    elif risk_score >= 38:
        category = "Moderate"
        transport_recs.append("Prefer covered, well-ventilated vehicles and minimize loading wait time.")
        transport_recs.append("Factor estimated transit loss into market net-profit comparisons.")
    else:
        category = "Low"
        transport_recs.append("Standard covered transport is suitable for nearby-to-regional market runs.")

    if not storage_recs:
        storage_recs.append("Maintain current storage environment and monitor temperature twice daily.")
    if not transport_recs:
        transport_recs.append("Pack snugly without over-stacking to prevent transit bruising.")

    # Rough illustrative safe-window estimate (explicitly non-validated heuristic)
    safe_window = max(0.5, round(prof["base_days"] * max(0.08, (1.0 - risk_score / 112.0)), 1))

    factors.sort(key=lambda f: f.get("score_contribution", 0), reverse=True)

    return {
        "crop_name": key,
        "risk_score": risk_score,
        "risk_category": category,
        "contributing_factors": factors,
        "storage_recommendations": storage_recs,
        "transport_recommendations": transport_recs,
        "estimated_safe_window_days": safe_window,
        "methodology": "Explainable Crop-Physiology Baseline Model (Heuristic — not lab-validated shelf-life)",
    }
