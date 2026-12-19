"""Modular agricultural market data provider with LIVE / CACHED / DEMO transparency.

Supports official AGMARKNET / data.gov.in API integration when DATA_GOV_IN_API_KEY
is supplied, with in-memory TTL caching, graceful timeout/rate-limit handling,
and automatic fallback to the clearly-labeled local DEMO DATA repository.
"""

import time
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging_config import logger
from app.models.models import Market, MarketPrice
from app.utils.geo import haversine_km


class MarketDataProvider:
    def __init__(self):
        self._cache: Dict[str, Tuple[float, List[Dict[str, Any]]]] = {}

    def _cache_get(self, key: str) -> Optional[List[Dict[str, Any]]]:
        entry = self._cache.get(key)
        if not entry:
            return None
        ts, data = entry
        if time.time() - ts <= settings.MARKET_CACHE_TTL_SECONDS:
            return data
        self._cache.pop(key, None)
        return None

    def _cache_set(self, key: str, data: List[Dict[str, Any]]) -> None:
        self._cache[key] = (time.time(), data)

    def fetch_live_agmarknet(
        self,
        commodity: Optional[str] = None,
        state: Optional[str] = None,
        limit: int = 50,
    ) -> Tuple[List[Dict[str, Any]], str]:
        """Attempt fetching live market records from data.gov.in (AGMARKNET).

        Returns (records, data_source_label). Never throws on network/key failure.
        """
        if not settings.DATA_GOV_IN_API_KEY:
            return [], "DEMO DATA"

        cache_key = f"{commodity or 'all'}:{state or 'all'}:{limit}"
        cached = self._cache_get(cache_key)
        if cached is not None:
            return cached, "CACHED DATA"

        url = f"https://api.data.gov.in/resource/{settings.DATA_GOV_IN_RESOURCE_ID}"
        params: Dict[str, Any] = {
            "api-key": settings.DATA_GOV_IN_API_KEY,
            "format": "json",
            "limit": limit,
        }
        if commodity:
            params["filters[commodity]"] = commodity
        if state:
            params["filters[state]"] = state

        try:
            with httpx.Client(timeout=6.0) as client:
                resp = client.get(url, params=params)
                if resp.status_code == 429:
                    logger.warning("data.gov.in rate limit hit; falling back to database records.")
                    return [], "DEMO DATA"
                resp.raise_for_status()
                payload = resp.json()
                raw_records = payload.get("records", [])
                if not raw_records:
                    return [], "DEMO DATA"

                normalized = []
                now_iso = datetime.now(timezone.utc)
                for idx, rec in enumerate(raw_records):
                    try:
                        min_p = float(rec.get("min_price") or 0)
                        max_p = float(rec.get("max_price") or 0)
                        modal_p = float(rec.get("modal_price") or 0)
                        if modal_p <= 0:
                            continue
                        normalized.append({
                            "id": 900000 + idx,
                            "market_id": 0,
                            "market_name": rec.get("market", "Unknown Mandi"),
                            "state": rec.get("state", state or "India"),
                            "district": rec.get("district", ""),
                            "crop_name": rec.get("commodity", commodity or "Commodity"),
                            "category": "Live AGMARKNET",
                            "variety": rec.get("variety", "FAQ"),
                            "price_date": rec.get("arrival_date", date.today().isoformat()),
                            "min_price": min_p,
                            "max_price": max_p,
                            "modal_price": modal_p,
                            "arrival_tonnes": float(rec.get("arrivals_in_qtl", 0) or 0) / 10.0,
                            "unit": "INR/quintal",
                            "data_source": "LIVE DATA",
                            "source_name": "data.gov.in / AGMARKNET API",
                            "fetched_at": now_iso,
                            "distance_km": None,
                        })
                    except Exception:
                        continue

                if normalized:
                    self._cache_set(cache_key, normalized)
                    return normalized, "LIVE DATA"
                return [], "DEMO DATA"
        except Exception as exc:
            logger.warning("AGMARKNET live fetch failed (%s); falling back to DB demo data.", exc)
            return [], "DEMO DATA"

    def get_latest_prices(
        self,
        db: Session,
        crop_name: Optional[str] = None,
        category: Optional[str] = None,
        state: Optional[str] = None,
        district: Optional[str] = None,
        market_id: Optional[int] = None,
        user_lat: Optional[float] = None,
        user_lng: Optional[float] = None,
        try_live: bool = True,
    ) -> Dict[str, Any]:
        """Return latest market prices with source transparency metadata."""
        if try_live and not market_id and not district and settings.DATA_GOV_IN_API_KEY:
            live_records, live_source = self.fetch_live_agmarknet(commodity=crop_name, state=state)
            if live_records:
                return {
                    "records": live_records,
                    "data_source": live_source,
                    "provider": "data.gov.in / AGMARKNET",
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "note": "Retrieved from external AGMARKNET resource via data.gov.in.",
                }

        # Subquery: latest date per (market_id, crop_name)
        sub = (
            db.query(
                MarketPrice.market_id,
                MarketPrice.crop_name,
                func.max(MarketPrice.price_date).label("max_date"),
            )
            .group_by(MarketPrice.market_id, MarketPrice.crop_name)
            .subquery()
        )

        q = (
            db.query(MarketPrice, Market)
            .join(Market, Market.id == MarketPrice.market_id)
            .join(
                sub,
                (MarketPrice.market_id == sub.c.market_id)
                & (MarketPrice.crop_name == sub.c.crop_name)
                & (MarketPrice.price_date == sub.c.max_date),
            )
        )

        if crop_name:
            q = q.filter(MarketPrice.crop_name.ilike(f"%{crop_name}%"))
        if category:
            q = q.filter(MarketPrice.category.ilike(f"%{category}%"))
        if state:
            q = q.filter(Market.state.ilike(f"%{state}%"))
        if district:
            q = q.filter(Market.district.ilike(f"%{district}%"))
        if market_id:
            q = q.filter(Market.id == market_id)

        rows = q.order_by(MarketPrice.modal_price.desc()).all()

        records = []
        latest_ts = None
        for mp, m in rows:
            dist = None
            if user_lat is not None and user_lng is not None:
                dist = haversine_km(user_lat, user_lng, m.latitude, m.longitude)
            if latest_ts is None or mp.fetched_at > latest_ts:
                latest_ts = mp.fetched_at
            records.append({
                "id": mp.id,
                "market_id": m.id,
                "market_name": m.name,
                "state": m.state,
                "district": m.district,
                "latitude": m.latitude,
                "longitude": m.longitude,
                "crop_name": mp.crop_name,
                "category": mp.category,
                "variety": mp.variety,
                "price_date": mp.price_date.isoformat(),
                "min_price": mp.min_price,
                "max_price": mp.max_price,
                "modal_price": mp.modal_price,
                "arrival_tonnes": mp.arrival_tonnes,
                "unit": mp.unit,
                "data_source": mp.data_source,
                "source_name": mp.source_name,
                "fetched_at": mp.fetched_at.isoformat(),
                "distance_km": dist,
            })

        return {
            "records": records,
            "data_source": "DEMO DATA" if not settings.DATA_GOV_IN_API_KEY else "CACHED DATA",
            "provider": (
                "AgroChain Simulated Demo Dataset (AGMARKNET-compatible schema)"
                if not settings.DATA_GOV_IN_API_KEY
                else "Local Database Cache (Live API key configured; fallback active)"
            ),
            "updated_at": latest_ts.isoformat() if latest_ts else datetime.now(timezone.utc).isoformat(),
            "note": (
                "Configure DATA_GOV_IN_API_KEY in backend/.env to enable live AGMARKNET mandi feeds. "
                "Records below are clearly labeled simulated demo data."
                if not settings.DATA_GOV_IN_API_KEY
                else "Showing cached database records."
            ),
        }


market_provider = MarketDataProvider()
