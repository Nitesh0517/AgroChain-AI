"""Deterministic, clearly-labeled demo dataset seeder for AgroChain AI.

Provides realistic multi-state Indian APMC mandi records (180+ days per market-crop),
sample farmer & admin accounts, transport providers, listings, bookings,
spoilage assessments, and notifications so the platform runs richly out of the box
without external paid APIs.
"""

import csv
import math
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.logging_config import logger
from app.core.security import hash_password
from app.models.models import (
    Crop,
    Farm,
    FarmerProfile,
    Market,
    MarketPrice,
    Notification,
    SpoilageAssessment,
    TransportBooking,
    TransportListing,
    TransportProvider,
    User,
)
from app.utils.geo import estimate_transport_cost, estimated_road_distance_km

REPO_ROOT = Path(__file__).resolve().parents[3]
DATASETS_DIR = REPO_ROOT / "datasets"

# Demo accounts documented in README.md
DEMO_FARMER_EMAIL = "farmer@agrochain.ai"
DEMO_FARMER_PASSWORD = "AgroUser@2026"
DEMO_ADMIN_EMAIL = "admin@agrochain.ai"
DEMO_ADMIN_PASSWORD = "AgroAdmin@2026"

MARKETS_CATALOG = [
    {"name": "Siliguri Regulated Mandi", "state": "West Bengal", "district": "Darjeeling", "lat": 26.7161, "lng": 88.4270, "type": "APMC Mandi", "enam": True},
    {"name": "Jalpaiguri Krishi Bazar", "state": "West Bengal", "district": "Jalpaiguri", "lat": 26.5435, "lng": 88.7196, "type": "APMC Mandi", "enam": True},
    {"name": "Malda Wholesale Market", "state": "West Bengal", "district": "Malda", "lat": 25.0108, "lng": 88.1411, "type": "Wholesale Hub", "enam": True},
    {"name": "Koley Market Kolkata", "state": "West Bengal", "district": "Kolkata", "lat": 22.5675, "lng": 88.3712, "type": "Terminal Market", "enam": True},
    {"name": "Ranchi Pandra Mandi", "state": "Jharkhand", "district": "Ranchi", "lat": 23.3853, "lng": 85.2768, "type": "APMC Mandi", "enam": True},
    {"name": "Patna Musallahpur Hat", "state": "Bihar", "district": "Patna", "lat": 25.6164, "lng": 85.1665, "type": "Wholesale Hub", "enam": False},
    {"name": "Azadpur Mandi Delhi", "state": "Delhi", "district": "North Delhi", "lat": 28.7169, "lng": 77.1726, "type": "Terminal Market", "enam": True},
    {"name": "Lasalgaon Mandi Nashik", "state": "Maharashtra", "district": "Nashik", "lat": 20.1489, "lng": 74.2286, "type": "APMC Mandi", "enam": True},
    {"name": "Gultekdi Market Pune", "state": "Maharashtra", "district": "Pune", "lat": 18.4876, "lng": 73.8674, "type": "Terminal Market", "enam": True},
    {"name": "Yeshwanthpur APMC", "state": "Karnataka", "district": "Bengaluru", "lat": 13.0256, "lng": 77.5499, "type": "Terminal Market", "enam": True},
]

# Base modal prices (INR/quintal), seasonal amplitude, volatility, category, base arrival (tonnes)
CROPS_CATALOG = [
    {"name": "Tomato", "category": "Vegetables", "variety": "Hybrid Desi", "base": 2150, "amp": 620, "vol": 95, "arrival": 42, "peak_month": 7},
    {"name": "Potato", "category": "Vegetables", "variety": "Jyoti / Chandramukhi", "base": 1580, "amp": 280, "vol": 55, "arrival": 95, "peak_month": 10},
    {"name": "Onion", "category": "Vegetables", "variety": "Nasik Red", "base": 2480, "amp": 540, "vol": 85, "arrival": 78, "peak_month": 11},
    {"name": "Mango", "category": "Fruits", "variety": "Himsagar / Alphonso", "base": 5200, "amp": 1200, "vol": 180, "arrival": 24, "peak_month": 4},
    {"name": "Banana", "category": "Fruits", "variety": "Cavendish / Robusta", "base": 2650, "amp": 350, "vol": 70, "arrival": 52, "peak_month": 8},
    {"name": "Apple", "category": "Fruits", "variety": "Royal Delicious", "base": 8600, "amp": 1300, "vol": 210, "arrival": 18, "peak_month": 6},
    {"name": "Rice", "category": "Cereals", "variety": "Swarna / Miniket", "base": 3180, "amp": 240, "vol": 45, "arrival": 110, "peak_month": 9},
    {"name": "Wheat", "category": "Cereals", "variety": "Sharbati / Lokwan", "base": 2420, "amp": 190, "vol": 38, "arrival": 125, "peak_month": 2},
]


def _market_price_factor(market_name: str, crop_name: str) -> float:
    """Apply consistent regional demand/transport differentials."""
    seed_val = sum(ord(c) for c in (market_name + ":" + crop_name))
    base_offset = ((seed_val % 21) - 10) / 100.0  # -0.10 .. +0.10
    if "Terminal" in market_name or "Kolkata" in market_name or "Azadpur" in market_name or "Pune" in market_name or "Yeshwanthpur" in market_name:
        base_offset += 0.08
    if market_name == "Lasalgaon Mandi Nashik" and crop_name == "Onion":
        base_offset -= 0.07  # surplus hub
    if market_name == "Jalpaiguri Krishi Bazar" and crop_name == "Tomato":
        base_offset += 0.09  # higher near-term demand example
    if market_name == "Malda Wholesale Market" and crop_name == "Mango":
        base_offset -= 0.05  # origin hub
    return 1.0 + base_offset


def seed_database(db: Session, export_csv: bool = True) -> None:
    """Idempotently seed demo data if the database is empty."""
    existing_market_count = db.query(Market).count()
    existing_user_count = db.query(User).count()

    if existing_market_count > 0 and existing_user_count > 0:
        logger.info("Database already seeded (markets=%d, users=%d). Skipping.", existing_market_count, existing_user_count)
        return

    logger.info("Seeding AgroChain AI clearly-labeled DEMO dataset...")
    rng = random.Random(2026)

    # 1. Users & profiles
    farmer = db.query(User).filter(User.email == DEMO_FARMER_EMAIL).first()
    if not farmer:
        farmer = User(
            email=DEMO_FARMER_EMAIL,
            mobile_number="9832012345",
            full_name="Ramesh Mondal",
            password_hash=hash_password(DEMO_FARMER_PASSWORD),
            role="farmer",
            is_active=True,
        )
        db.add(farmer)
        db.flush()
        db.add(
            FarmerProfile(
                user_id=farmer.id,
                state="West Bengal",
                district="Darjeeling",
                village="Matigara",
                preferred_language="en",
                farm_size_acres=6.5,
                primary_crops=["Tomato", "Potato", "Onion", "Rice"],
                latitude=26.7271,
                longitude=88.3953,
            )
        )

    admin = db.query(User).filter(User.email == DEMO_ADMIN_EMAIL).first()
    if not admin:
        admin = User(
            email=DEMO_ADMIN_EMAIL,
            mobile_number="9800000001",
            full_name="AgroChain Admin",
            password_hash=hash_password(DEMO_ADMIN_PASSWORD),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.flush()
        db.add(
            FarmerProfile(
                user_id=admin.id,
                state="West Bengal",
                district="Kolkata",
                village="Salt Lake",
                preferred_language="en",
                farm_size_acres=1.0,
                primary_crops=["Tomato"],
                latitude=22.5726,
                longitude=88.4149,
            )
        )

    # 2. Farms & Crops for Demo Farmer
    if db.query(Farm).filter(Farm.user_id == farmer.id).count() == 0:
        farm1 = Farm(
            user_id=farmer.id,
            name="Green Valley North Plot",
            state="West Bengal",
            district="Darjeeling",
            village="Matigara",
            size_acres=4.0,
            soil_type="Alluvial Loam",
            irrigation_type="Drip Irrigation",
            latitude=26.7271,
            longitude=88.3953,
        )
        farm2 = Farm(
            user_id=farmer.id,
            name="Teesta Basin Plot",
            state="West Bengal",
            district="Jalpaiguri",
            village="Maynaguri",
            size_acres=2.5,
            soil_type="Sandy Loam",
            irrigation_type="Canal & Sprinkler",
            latitude=26.5655,
            longitude=88.8190,
        )
        db.add_all([farm1, farm2])
        db.flush()

        today = date.today()
        db.add_all([
            Crop(
                user_id=farmer.id,
                farm_id=farm1.id,
                crop_name="Tomato",
                variety="Hybrid Desi",
                category="Vegetables",
                quantity_quintals=32.0,
                status="Ready for Harvest",
                planted_date=today - timedelta(days=82),
                expected_harvest_date=today + timedelta(days=2),
                storage_condition="Ventilated Crates",
                is_demo=True,
            ),
            Crop(
                user_id=farmer.id,
                farm_id=farm1.id,
                crop_name="Potato",
                variety="Jyoti",
                category="Vegetables",
                quantity_quintals=65.0,
                status="Harvested",
                planted_date=today - timedelta(days=115),
                expected_harvest_date=today - timedelta(days=5),
                storage_condition="Ambient Shed",
                is_demo=True,
            ),
            Crop(
                user_id=farmer.id,
                farm_id=farm2.id,
                crop_name="Onion",
                variety="Nasik Red",
                category="Vegetables",
                quantity_quintals=24.0,
                status="Growing",
                planted_date=today - timedelta(days=60),
                expected_harvest_date=today + timedelta(days=40),
                storage_condition="Dry Raised Rack",
                is_demo=True,
            ),
            Crop(
                user_id=farmer.id,
                farm_id=farm2.id,
                crop_name="Rice",
                variety="Swarna",
                category="Cereals",
                quantity_quintals=48.0,
                status="Harvested",
                planted_date=today - timedelta(days=140),
                expected_harvest_date=today - timedelta(days=12),
                storage_condition="Dry Gunny Warehouse",
                is_demo=True,
            ),
        ])

    # 3. Markets
    markets = []
    if existing_market_count == 0:
        for m in MARKETS_CATALOG:
            market_obj = Market(
                name=m["name"],
                state=m["state"],
                district=m["district"],
                latitude=m["lat"],
                longitude=m["lng"],
                market_type=m["type"],
                is_enam_integrated=m["enam"],
                data_source="DEMO DATA",
            )
            db.add(market_obj)
            markets.append(market_obj)
        db.flush()
    else:
        markets = db.query(Market).all()

    # 4. Historical Market Prices (180 days, bulk inserted)
    csv_rows = []
    if db.query(MarketPrice).count() == 0:
        today = date.today()
        days_back = 180
        price_batch = []
        now_utc = datetime.now(timezone.utc)

        for market_obj in markets:
            for crop in CROPS_CATALOG:
                factor = _market_price_factor(market_obj.name, crop["name"])
                # Smooth AR(1) random walk around seasonal sine wave
                walk = 0.0
                for d in range(days_back, -1, -1):
                    dt = today - timedelta(days=d)
                    seasonal = crop["amp"] * math.sin(2.0 * math.pi * (dt.month - crop["peak_month"] + 3) / 12.0)
                    trend_drift = (days_back - d) * (0.45 if crop["name"] in ("Tomato", "Onion", "Mango") else 0.15)
                    walk = 0.82 * walk + rng.gauss(0, crop["vol"] * 0.45)
                    raw_modal = (crop["base"] + seasonal * 0.45 + trend_drift + walk) * factor
                    modal = round(max(650.0, raw_modal), 0)
                    spread_pct = rng.uniform(0.06, 0.14)
                    min_p = round(max(450.0, modal * (1.0 - spread_pct)), 0)
                    max_p = round(modal * (1.0 + spread_pct), 0)
                    arrival = round(
                        max(
                            3.0,
                            crop["arrival"]
                            * (1.15 - 0.25 * math.sin(2.0 * math.pi * (dt.month - crop["peak_month"] + 3) / 12.0))
                            * rng.uniform(0.72, 1.28),
                        ),
                        1,
                    )
                    price_batch.append(
                        MarketPrice(
                            market_id=market_obj.id,
                            crop_name=crop["name"],
                            category=crop["category"],
                            variety=crop["variety"],
                            price_date=dt,
                            min_price=min_p,
                            max_price=max_p,
                            modal_price=modal,
                            arrival_tonnes=arrival,
                            unit="INR/quintal",
                            data_source="DEMO DATA",
                            source_name="AgroChain Simulated AGMARKNET-Schema Demo Dataset",
                            fetched_at=now_utc,
                        )
                    )
                    if export_csv and d % 2 == 0:
                        csv_rows.append({
                            "date": dt.isoformat(),
                            "market_name": market_obj.name,
                            "state": market_obj.state,
                            "district": market_obj.district,
                            "crop_name": crop["name"],
                            "category": crop["category"],
                            "variety": crop["variety"],
                            "min_price": min_p,
                            "max_price": max_p,
                            "modal_price": modal,
                            "arrival_tonnes": arrival,
                            "data_source": "DEMO DATA",
                        })

        db.bulk_save_objects(price_batch)
        db.commit()
        logger.info("Inserted %d demo market price records across %d markets.", len(price_batch), len(markets))

    # 5. Export sample CSV datasets to /datasets/
    if export_csv and csv_rows:
        try:
            DATASETS_DIR.mkdir(parents=True, exist_ok=True)
            mp_path = DATASETS_DIR / "sample_market_prices.csv"
            with open(mp_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
                writer.writeheader()
                writer.writerows(csv_rows)

            crop_ref_path = DATASETS_DIR / "sample_crop_data.csv"
            with open(crop_ref_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=["crop_name", "category", "variety", "optimal_temp_min_c", "optimal_temp_max_c", "optimal_humidity_pct", "ambient_shelf_life_days"],
                )
                writer.writeheader()
                writer.writerows([
                    {"crop_name": "Tomato", "category": "Vegetables", "variety": "Hybrid Desi", "optimal_temp_min_c": 12, "optimal_temp_max_c": 15, "optimal_humidity_pct": 88, "ambient_shelf_life_days": 7},
                    {"crop_name": "Potato", "category": "Vegetables", "variety": "Jyoti", "optimal_temp_min_c": 4, "optimal_temp_max_c": 10, "optimal_humidity_pct": 90, "ambient_shelf_life_days": 35},
                    {"crop_name": "Onion", "category": "Vegetables", "variety": "Nasik Red", "optimal_temp_min_c": 0, "optimal_temp_max_c": 5, "optimal_humidity_pct": 68, "ambient_shelf_life_days": 45},
                    {"crop_name": "Mango", "category": "Fruits", "variety": "Himsagar", "optimal_temp_min_c": 10, "optimal_temp_max_c": 13, "optimal_humidity_pct": 88, "ambient_shelf_life_days": 8},
                    {"crop_name": "Banana", "category": "Fruits", "variety": "Cavendish", "optimal_temp_min_c": 13, "optimal_temp_max_c": 15, "optimal_humidity_pct": 90, "ambient_shelf_life_days": 7},
                    {"crop_name": "Apple", "category": "Fruits", "variety": "Royal Delicious", "optimal_temp_min_c": 0, "optimal_temp_max_c": 4, "optimal_humidity_pct": 92, "ambient_shelf_life_days": 40},
                    {"crop_name": "Rice", "category": "Cereals", "variety": "Swarna", "optimal_temp_min_c": 15, "optimal_temp_max_c": 25, "optimal_humidity_pct": 60, "ambient_shelf_life_days": 180},
                    {"crop_name": "Wheat", "category": "Cereals", "variety": "Sharbati", "optimal_temp_min_c": 15, "optimal_temp_max_c": 25, "optimal_humidity_pct": 58, "ambient_shelf_life_days": 180},
                ])
        except Exception as exc:
            logger.warning("Failed to export sample CSVs: %s", exc)

    # 6. Transport Providers, Listings & Sample Booking
    if db.query(TransportProvider).count() == 0:
        p1 = TransportProvider(name="North Bengal Agro Freight", contact_phone="+91-98321-44510", base_state="West Bengal", base_district="Darjeeling", fleet_size=8, has_cold_chain=True, rating=4.7, is_demo=True)
        p2 = TransportProvider(name="Teesta ColdChain Movers", contact_phone="+91-94340-88219", base_state="West Bengal", base_district="Jalpaiguri", fleet_size=6, has_cold_chain=True, rating=4.5, is_demo=True)
        p3 = TransportProvider(name="Eastern Kisan Logistics", contact_phone="+91-98300-77123", base_state="West Bengal", base_district="Malda", fleet_size=12, has_cold_chain=False, rating=4.2, is_demo=True)
        p4 = TransportProvider(name="Jharkhand Express Carriers", contact_phone="+91-97091-30244", base_state="Jharkhand", base_district="Ranchi", fleet_size=10, has_cold_chain=False, rating=4.4, is_demo=True)
        db.add_all([p1, p2, p3, p4])
        db.flush()

        today = date.today()
        listings_data = [
            (p1, "Refrigerated Van", "WB-74-R-2041", "Matigara, Siliguri", 26.7271, 88.3953, "Jalpaiguri Krishi Bazar", 26.5435, 88.7196, 40, 32, 24.0, 450, True, today + timedelta(days=1)),
            (p1, "Mini Truck", "WB-74-T-8812", "Siliguri Hub", 26.7161, 88.4270, "Siliguri Regulated Mandi", 26.7161, 88.4270, 25, 25, 16.0, 280, False, today),
            (p2, "Refrigerated Van", "WB-70-C-5519", "Jalpaiguri Bypass", 26.5435, 88.7196, "Koley Market Kolkata", 22.5675, 88.3712, 80, 60, 28.0, 900, True, today + timedelta(days=2)),
            (p3, "Pickup Utility", "WB-66-P-1102", "Malda Town", 25.0108, 88.1411, "Malda Wholesale Market", 25.0108, 88.1411, 20, 18, 15.0, 300, False, today + timedelta(days=1)),
            (p3, "Heavy Lorry", "WB-66-H-9045", "Siliguri Junction", 26.7161, 88.4270, "Malda Wholesale Market", 25.0108, 88.1411, 120, 85, 22.0, 650, False, today + timedelta(days=3)),
            (p2, "Mini Truck", "WB-70-T-3401", "Matigara, Siliguri", 26.7271, 88.3953, "Malda Wholesale Market", 25.0108, 88.1411, 50, 42, 18.0, 500, False, today + timedelta(days=1)),
            (p4, "Heavy Lorry", "JH-01-L-4720", "Ranchi Ring Rd", 23.3853, 85.2768, "Patna Musallahpur Hat", 25.6164, 85.1665, 140, 110, 21.0, 750, False, today + timedelta(days=2)),
        ]
        created_listings = []
        for row in listings_data:
            prov, vtype, vnum, orig, olat, olng, dest, dlat, dlng, cap, avail, rate, base, reefer, adate = row
            obj = TransportListing(
                provider_id=prov.id,
                vehicle_type=vtype,
                vehicle_number=vnum,
                origin_location=orig,
                origin_lat=olat,
                origin_lng=olng,
                destination_market=dest,
                destination_lat=dlat,
                destination_lng=dlng,
                capacity_quintals=cap,
                available_capacity_quintals=avail,
                rate_per_km_inr=rate,
                base_charge_inr=base,
                is_refrigerated=reefer,
                available_date=adate,
                status="Available",
                is_demo=True,
            )
            db.add(obj)
            created_listings.append(obj)
        db.flush()

        # Sample confirmed booking for demo farmer
        l0 = created_listings[0]
        dist = estimated_road_distance_km(26.7271, 88.3953, l0.destination_lat, l0.destination_lng)
        cost = estimate_transport_cost(dist, l0.rate_per_km_inr, l0.base_charge_inr, 18.0, l0.capacity_quintals)
        db.add(
            TransportBooking(
                user_id=farmer.id,
                listing_id=l0.id,
                crop_name="Tomato",
                quantity_quintals=18.0,
                pickup_location="Matigara, Siliguri",
                delivery_destination="Jalpaiguri Krishi Bazar",
                pickup_date=today + timedelta(days=1),
                estimated_distance_km=dist,
                estimated_cost_inr=cost,
                status="Confirmed",
                notes="Early morning pickup recommended to avoid heat stress.",
            )
        )

    # 7. Sample Spoilage Assessment
    if db.query(SpoilageAssessment).filter(SpoilageAssessment.user_id == farmer.id).count() == 0:
        db.add(
            SpoilageAssessment(
                user_id=farmer.id,
                crop_name="Tomato",
                harvest_date=date.today() - timedelta(days=1),
                storage_temp_c=27.0,
                storage_humidity_pct=78.0,
                storage_condition="Ventilated Crates",
                transport_hours=4.0,
                crop_condition="Good",
                risk_score=58.0,
                risk_category="Moderate",
                contributing_factors=[
                    {"factor": "Storage Temperature", "impact": "High", "detail": "27°C is 12°C above ideal 12–15°C window."},
                    {"factor": "Humidity", "impact": "Low", "detail": "78% RH is slightly below optimal 85–90% RH."},
                ],
                storage_recommendations=["Keep crates shaded with active airflow until dispatch."],
                transport_recommendations=["Dispatch early morning or select refrigerated transport."],
                estimated_safe_window_days=3.8,
                methodology="Explainable Crop-Physiology Baseline Model",
            )
        )

    # 8. Notifications
    if db.query(Notification).filter(Notification.user_id == farmer.id).count() == 0:
        db.add_all([
            Notification(
                user_id=farmer.id,
                title="Market Spread Opportunity (DEMO DATA)",
                message="Jalpaiguri Krishi Bazar shows a higher modal Tomato price than Siliguri Mandi in demo records. Compare transport costs before deciding.",
                category="market",
                severity="success",
                is_read=False,
                is_demo=True,
            ),
            Notification(
                user_id=farmer.id,
                title="Moderate Tomato Spoilage Risk",
                message="Ambient storage above 26°C shortens safe dispatch window for harvested tomatoes. Check Spoilage Risk module for tips.",
                category="spoilage",
                severity="warning",
                is_read=False,
                is_demo=True,
            ),
            Notification(
                user_id=farmer.id,
                title="Transport Booking Confirmed",
                message="North Bengal Agro Freight (WB-74-R-2041) confirmed 18 qtl Tomato pickup for tomorrow.",
                category="logistics",
                severity="info",
                is_read=False,
                is_demo=True,
            ),
            Notification(
                user_id=farmer.id,
                title="ML Price Forecast Refreshed",
                message="Scikit-learn models re-evaluated on latest historical series. Check Price Prediction for MAE, RMSE, and R² scores.",
                category="prediction",
                severity="info",
                is_read=True,
                is_demo=True,
            ),
        ])

    db.commit()
    logger.info("AgroChain AI demo data seeding complete.")
