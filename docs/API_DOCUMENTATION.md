# AgroChain AI — REST API Documentation

Interactive OpenAPI / Swagger UI is served live at `http://localhost:8000/docs`.

## Authentication (`/api/auth`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Public | Register a new farmer account + profile |
| `POST` | `/api/auth/login` | Public | Authenticate & receive JWT access token |
| `GET` | `/api/auth/me` | Bearer | Retrieve current authenticated user profile |

## Farmer & Dashboard (`/api/farmer`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/farmer/dashboard` | Bearer | Aggregated dashboard (weather, KPIs, crops, alerts, opportunities) |
| `GET` / `PUT` | `/api/farmer/profile` | Bearer | View or update farmer profile & language |
| `GET` / `POST` | `/api/farmer/farms` | Bearer | List or add farm plots |
| `GET` / `POST` | `/api/farmer/crops` | Bearer | List or create crop lots |
| `PATCH` / `DELETE` | `/api/farmer/crops/{id}` | Bearer | Update or remove a crop lot (ownership enforced) |

## Market Intelligence (`/api/markets`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/markets` | Optional | List markets + state/crop/category filters |
| `GET` | `/api/markets/prices` | Optional | Latest prices (`LIVE DATA` / `CACHED DATA` / `DEMO DATA`) |
| `GET` | `/api/markets/compare?crop=Tomato` | Optional | Multi-market min/max/modal comparison & spread |
| `GET` | `/api/markets/history?crop=Tomato&days=60` | Public | Historical price time-series |

## AI Price Prediction (`/api/predictions`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/predictions/price` | Bearer | Train/load best regressor & generate multi-day forecast |
| `GET` | `/api/predictions/history` | Bearer | User's past forecast runs |
| `GET` | `/api/predictions/model-metrics` | Public | Saved model comparison metrics (MAE, RMSE, R²) |

## Crop Quality (`/api/quality`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/quality/analyze` | Bearer | Multipart image upload + visual assessment |
| `GET` | `/api/quality/supported-crops` | Public | Supported crop categories |
| `GET` | `/api/quality/history` | Bearer | User's past visual scans |
| `GET` | `/api/quality/images/{filename}` | Public | Serve validated uploaded image safely |

## Spoilage Risk (`/api/spoilage`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/spoilage/assess` | Bearer | Run explainable spoilage risk evaluation |
| `GET` | `/api/spoilage/history` | Bearer | Past spoilage assessments |

## Smart Logistics (`/api/logistics`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/logistics/providers` | Public | Transport provider directory |
| `GET` | `/api/logistics/listings` | Optional | Matched vehicles with distance, freight & match score |
| `POST` | `/api/logistics/listings` | Bearer | Create a transport listing |
| `POST` | `/api/logistics/bookings` | Bearer | Create a booking request & reserve capacity |
| `GET` | `/api/logistics/bookings` | Bearer | User's bookings |
| `PATCH` | `/api/logistics/bookings/{id}/status` | Bearer | Update status (`Cancelled` restores capacity) |

## Multilingual AI Assistant (`/api/assistant`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/assistant/chat` | Bearer | Context-aware Gemini chat (EN/HI/BN) with FAQ fallback |
| `GET` | `/api/assistant/history` | Bearer | List conversations and messages |

## Decision Engine, Analytics, Notifications & Admin

- `POST /api/decision-engine/recommend` — Unified Farm-to-Market recommendation
- `GET /api/analytics/overview`, `/crops`, `/markets`, `/export-csv` — Analytics & CSV report export
- `GET /api/notifications`, `PATCH /api/notifications/{id}/read`, `POST /api/notifications/read-all`
- `GET /api/admin/overview` — Admin-only database & user overview
