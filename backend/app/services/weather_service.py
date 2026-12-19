"""Lightweight Open-Meteo weather integration (free, no API key) with demo fallback."""

import time
from typing import Any, Dict, Tuple

import httpx

from app.core.config import settings

_WEATHER_CACHE: Dict[str, Tuple[float, Dict[str, Any]]] = {}
_CACHE_TTL = 1800

WMO_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Mist / Rime fog",
    51: "Light drizzle",
    61: "Light rain",
    63: "Moderate rain",
    65: "Heavy rain",
    80: "Rain showers",
    95: "Thunderstorm",
}


def get_weather(lat: float = 26.7271, lon: float = 88.3953, location_label: str = "Siliguri") -> Dict[str, Any]:
    key = f"{round(lat, 2)}:{round(lon, 2)}"
    cached = _WEATHER_CACHE.get(key)
    if cached and (time.time() - cached[0] <= _CACHE_TTL):
        return {**cached[1], "data_source": "CACHED DATA"}

    if settings.ENABLE_LIVE_WEATHER:
        try:
            url = (
                f"https://api.open-meteo.com/v1/forecast?"
                f"latitude={lat}&longitude={lon}"
                f"&current=temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code"
                f"&timezone=Asia%2FKolkata"
            )
            with httpx.Client(timeout=4.0) as client:
                r = client.get(url)
                r.raise_for_status()
                cur = r.json().get("current", {})
                code = int(cur.get("weather_code", 1))
                result = {
                    "location": location_label,
                    "temperature_c": round(float(cur.get("temperature_2m", 26.0)), 1),
                    "humidity_pct": round(float(cur.get("relative_humidity_2m", 68.0)), 0),
                    "wind_kmh": round(float(cur.get("wind_speed_10m", 9.5)), 1),
                    "condition": WMO_CODES.get(code, "Partly cloudy"),
                    "data_source": "LIVE DATA",
                    "provider": "Open-Meteo",
                }
                _WEATHER_CACHE[key] = (time.time(), result)
                return result
        except Exception:
            pass

    return {
        "location": location_label,
        "temperature_c": 26.4,
        "humidity_pct": 71.0,
        "wind_kmh": 10.2,
        "condition": "Partly cloudy",
        "data_source": "DEMO DATA",
        "provider": "AgroChain Offline Weather Baseline",
    }
