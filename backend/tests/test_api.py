"""End-to-end backend test suite covering auth, markets, ML, quality, spoilage,
logistics, AI assistant fallback, decision engine, analytics, and notifications.
"""

import io
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Use isolated temp DB for clean deterministic tests
os.environ["DATABASE_URL"] = "sqlite:///./data/test_agrochain.db"
os.environ["ENABLE_LIVE_WEATHER"] = "false"
os.environ["GEMINI_API_KEY"] = ""
os.environ["DATA_GOV_IN_API_KEY"] = ""

from app.core.database import Base, engine
from app.main import app


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    db_file = Path("data/test_agrochain.db")
    if db_file.exists():
        try:
            db_file.unlink()
        except Exception:
            pass


def _auth_headers(client: TestClient, email="farmer@agrochain.ai", password="AgroUser@2026"):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_health_endpoint(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "healthy"
    assert body["data_mode"] == "DEMO DATA"


def test_register_login_and_me(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Kisan",
            "mobile_number": "9876543210",
            "email": "testkisan@example.com",
            "password": "StrongPassword123",
            "state": "West Bengal",
            "district": "Malda",
            "village": "English Bazar",
            "preferred_language": "bn",
            "farm_size_acres": 3.5,
            "primary_crops": ["Mango", "Tomato"],
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    assert reg.json()["user"]["email"] == "testkisan@example.com"
    assert "password_hash" not in reg.json()["user"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["profile"]["district"] == "Malda"

    # Duplicate email returns 409
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Dup",
            "mobile_number": "9876543211",
            "email": "testkisan@example.com",
            "password": "StrongPassword123",
            "state": "West Bengal",
            "district": "Malda",
        },
    )
    assert dup.status_code == 409

    # Unauthenticated protected route returns 401
    assert client.get("/api/farmer/dashboard").status_code == 401


def test_market_intelligence(client):
    m = client.get("/api/markets")
    assert m.status_code == 200
    assert m.json()["count"] >= 8

    prices = client.get("/api/markets/prices?crop=Tomato")
    assert prices.status_code == 200
    assert prices.json()["data_source"] == "DEMO DATA"
    assert len(prices.json()["records"]) >= 5

    comp = client.get("/api/markets/compare?crop=Tomato")
    assert comp.status_code == 200
    assert comp.json()["highest_market"]["modal_price"] >= comp.json()["lowest_market"]["modal_price"]

    hist = client.get("/api/markets/history?crop=Tomato&days=60")
    assert hist.status_code == 200
    assert len(hist.json()["series"]) >= 30


def test_price_prediction_and_metrics(client):
    headers = _auth_headers(client)
    pred = client.post(
        "/api/predictions/price",
        headers=headers,
        json={"crop_name": "Tomato", "horizon_days": 10},
    )
    assert pred.status_code == 200, pred.text
    body = pred.json()
    assert len(body["forecast_points"]) == 10
    assert body["predicted_high"] >= body["predicted_low"]
    assert body["metrics_json"]["best_metrics"] is not None
    assert "mae" in body["metrics_json"]["best_metrics"]

    hist = client.get("/api/predictions/history", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()) >= 1


def test_crop_quality_image_upload(client):
    headers = _auth_headers(client)
    img = Image.new("RGB", (200, 200), color=(215, 45, 32))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)

    resp = client.post(
        "/api/quality/analyze",
        headers=headers,
        data={"crop_name": "Tomato"},
        files={"image": ("tomato_test.jpg", buf.getvalue(), "image/jpeg")},
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["crop_name"] == "Tomato"
    assert "DEMO MODE" in body["model_mode"]
    assert "not an official" in body["disclaimer"].lower()

    # Reject non-image upload
    bad = client.post(
        "/api/quality/analyze",
        headers=headers,
        data={"crop_name": "Tomato"},
        files={"image": ("bad.txt", b"not an image", "text/plain")},
    )
    assert bad.status_code == 400


def test_spoilage_assessment(client):
    headers = _auth_headers(client)
    r = client.post(
        "/api/spoilage/assess",
        headers=headers,
        json={
            "crop_name": "Tomato",
            "harvest_date": (date.today() - timedelta(days=3)).isoformat(),
            "storage_temp_c": 34.0,
            "storage_humidity_pct": 94.0,
            "storage_condition": "Open Floor Heap",
            "transport_hours": 10.0,
            "crop_condition": "Fair / Minor Bruising",
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["risk_category"] == "High"
    assert body["risk_score"] >= 65
    assert len(body["contributing_factors"]) >= 2


def test_logistics_and_booking_flow(client):
    headers = _auth_headers(client)
    listings = client.get("/api/logistics/listings?quantity_quintals=10", headers=headers)
    assert listings.status_code == 200
    items = listings.json()["listings"]
    assert len(items) >= 4
    target = next(i for i in items if i["available_capacity_quintals"] >= 10)

    booking = client.post(
        "/api/logistics/bookings",
        headers=headers,
        json={
            "listing_id": target["id"],
            "crop_name": "Potato",
            "quantity_quintals": 8.0,
            "pickup_location": "Matigara Farm",
            "delivery_destination": target["destination_market"],
            "pickup_date": (date.today() + timedelta(days=2)).isoformat(),
            "notes": "Test booking",
        },
    )
    assert booking.status_code == 201, booking.text
    bid = booking.json()["id"]

    upd = client.patch(
        f"/api/logistics/bookings/{bid}/status",
        headers=headers,
        json={"status": "Cancelled"},
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "Cancelled"


def test_multilingual_assistant_fallback(client):
    headers = _auth_headers(client)
    for lang, msg in [
        ("en", "Which nearby mandi has a better tomato price?"),
        ("hi", "मेरी फसल को खराब होने से कैसे बचाएं?"),
        ("bn", "আমার টমেটো কোথায় বিক্রি করলে ভালো দাম পাব?"),
    ]:
        r = client.post(
            "/api/assistant/chat",
            headers=headers,
            json={"message": msg, "language": lang, "selected_crop": "Tomato"},
        )
        assert r.status_code == 200, r.text
        assert r.json()["source_mode"] == "FAQ FALLBACK"
        assert len(r.json()["assistant_message"]["content"]) > 30


def test_decision_engine_analytics_and_notifications(client):
    headers = _auth_headers(client)
    rec = client.post(
        "/api/decision-engine/recommend",
        headers=headers,
        json={"crop_name": "Tomato", "quantity_quintals": 20.0},
    )
    assert rec.status_code == 200, rec.text
    assert rec.json()["recommended_market"] is not None
    assert len(rec.json()["options"]) >= 3

    dash = client.get("/api/farmer/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["summary"]["registered_crops_count"] >= 4

    ov = client.get("/api/analytics/overview", headers=headers)
    assert ov.status_code == 200

    csv_resp = client.get("/api/analytics/export-csv?crop=Tomato&days=30", headers=headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]

    notifs = client.get("/api/notifications", headers=headers)
    assert notifs.status_code == 200
    assert len(notifs.json()["notifications"]) >= 1

    # Admin RBAC check
    assert client.get("/api/admin/overview", headers=headers).status_code == 403
    admin_headers = _auth_headers(client, "admin@agrochain.ai", "AgroAdmin@2026")
    assert client.get("/api/admin/overview", headers=admin_headers).status_code == 200
