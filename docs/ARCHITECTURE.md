# AgroChain AI — System Architecture

## High-Level Flow

```text
React + Vite SPA (Tailwind, TanStack Query, Recharts, Leaflet)
          │  Axios + JWT Bearer Auth
          ▼
FastAPI Modular REST API (12 Routers, Pydantic v2, Rate Limiting)
          ├── Core Layer: Config, SQLAlchemy ORM (15 models), JWT/bcrypt RBAC
          ├── Market Provider: data.gov.in AGMARKNET -> TTL Cache -> Demo DB Fallback
          ├── Weather Service: Open-Meteo -> In-Memory Cache -> Offline Baseline
          ├── ML Layer:
          │     ├── Price Prediction (LinearReg / RandomForest / GradientBoosting)
          │     ├── Crop Quality (Pillow + NumPy heuristic / optional custom weights hook)
          │     └── Spoilage Risk (Explainable crop-physiology scoring model)
          ├── Smart Logistics: Haversine + 1.28x road factor + composite match score
          ├── AI Assistant: Google Gemini (`google-genai`) -> Multilingual FAQ Fallback
          └── Farm-to-Market Decision Engine: Unified Net Realization Synthesizer
          │
          ▼
SQLite (local dev) / PostgreSQL (production)
```

## Database Schema (15 Relational Entities)

1. `users` — auth credentials (`bcrypt` hash), role (`farmer` | `admin`)
2. `farmer_profiles` — state, district, village, coordinates, preferred language (`en`/`hi`/`bn`)
3. `farms` — farmer-owned plots with soil & irrigation metadata
4. `crops` — inventory lots linked to user & optional farm plot
5. `markets` — APMC / wholesale / terminal mandis with geolocation
6. `market_prices` — indexed `(crop_name, price_date)` and `(market_id, crop_name, price_date)`
7. `price_predictions` — persisted forecast runs, metrics JSON, confidence level
8. `crop_quality_assessments` — uploaded image reference, visual metrics, observations, disclaimer
9. `spoilage_assessments` — inputs, risk score, category, contributing factors, recommendations
10. `transport_providers` — carrier directory with cold-chain capability & ratings
11. `transport_listings` — routes, capacity, rates, refrigeration flags
12. `transport_bookings` — user booking requests, distance/cost estimates, status lifecycle
13. `chat_conversations` — multi-turn conversation containers
14. `chat_messages` — user & assistant messages with `source_mode` (`GEMINI LIVE` | `FAQ FALLBACK`)
15. `notifications` — in-app alerts with read/unread state & severity

## Security Controls

- `bcrypt` password hashing (never returned in API responses)
- JWT bearer authentication with expiry validation
- Role-based access guard (`require_admin`) for `/api/admin/*`
- Per-user ownership filters on farms, crops, bookings, predictions, scans, chats, and notifications
- Upload validation (MIME type, extension allowlist, size limit, Pillow integrity check, UUID filename, path traversal guard)
- Sliding-window rate limiting on `/api/assistant/chat`
- Secrets kept strictly in backend environment variables (`.env` gitignored)
