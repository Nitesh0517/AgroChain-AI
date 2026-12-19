"""Geospatial distance & estimated route utilities."""

import math
from typing import Dict, List


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in km between two WGS-84 coordinates."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(r * c, 1)


def estimated_road_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Apply conservative 1.28x road-winding factor to straight-line distance."""
    straight = haversine_km(lat1, lon1, lat2, lon2)
    if straight < 0.5:
        return 1.0
    return round(straight * 1.28, 1)


def estimate_transport_cost(
    distance_km: float,
    rate_per_km_inr: float,
    base_charge_inr: float = 350.0,
    quantity_quintals: float = 10.0,
    capacity_quintals: float = 20.0,
) -> float:
    """Estimate shared/full-load freight charge transparently."""
    load_ratio = min(1.0, max(0.35, quantity_quintals / max(1.0, capacity_quintals)))
    # Shared loads enjoy partial discount; full loads pay full vehicle cost
    effective_multiplier = 0.55 + 0.45 * load_ratio
    return round((base_charge_inr + distance_km * rate_per_km_inr) * effective_multiplier, 0)


def interpolated_route_points(
    lat1: float, lon1: float, lat2: float, lon2: float, steps: int = 10
) -> List[Dict[str, float]]:
    """Return clearly-marked estimated straight-line polyline waypoints."""
    points = []
    for i in range(steps + 1):
        t = i / steps
        points.append({"lat": round(lat1 + (lat2 - lat1) * t, 5), "lng": round(lon1 + (lon2 - lon1) * t, 5)})
    return points
