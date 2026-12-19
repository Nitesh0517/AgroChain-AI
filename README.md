# AgroChain AI

> **From Farm to Market, Powered by Intelligence.**

AgroChain AI is a full-stack AI-powered agricultural supply chain intelligence platform built for the **Adaptics – Open Innovation Hackathon 2026** by **Nitesh Kumar Barnwal**.

It unites **market intelligence**, **machine-learning price forecasting**, **visual crop quality assessment**, **post-harvest spoilage risk scoring**, **smart logistics matching**, and a **multilingual Gemini AI farmer assistant** (English, Hindi, Bengali) around one central decision-support workflow: **The Farm-to-Market Intelligence Engine**.

---

## Live Deployment

| Service | URL |
| :--- | :--- |
| **Live Web App (Vercel)** | https://agrochain-ai-ip8q.vercel.app |
| **Backend API (Render)** | https://agrochain-ai.onrender.com |
| **Interactive API Docs (Swagger)** | https://agrochain-ai.onrender.com/docs |
| **GitHub Repository** | https://github.com/Nitesh0517/AgroChain-AI |

> *Note: The backend runs on Render's free tier, so the first request after inactivity may take 30–60 seconds to wake up.*

---

## Key Differentiator: The Farm-to-Market Intelligence Engine

Rather than isolating AI tools into disconnected tabs, AgroChain AI combines them into a single net-realization recommendation:

1. Fetches available mandi prices across candidate markets (clearly tagged `LIVE DATA`, `CACHED DATA`, or `DEMO DATA`).
2. Computes estimated road freight using matched transport vehicles and load capacity.
3. Evaluates post-harvest spoilage risk using crop-specific storage temperature/humidity/condition parameters.
4. Incorporates the latest visual crop quality scan (when uploaded) and ML price forecast trend.
5. Ranks markets by **estimated net realization (`Gross Revenue − Estimated Freight − Transit Spoilage Exposure`)** and explains every factor transparently.

---

## Demo Credentials (Hackathon Evaluation)

Demo mode works out of the box **without** configuring any paid API keys.

| Role | Email | Password |
| :--- | :--- | :--- |
| **Demo Farmer** | `farmer@agrochain.ai` | `AgroUser@2026` |
| **Demo Admin** | `admin@agrochain.ai` | `AgroAdmin@2026` |

---

## Technology Stack

- **Frontend:** React 18, Vite, Tailwind CSS, Framer Motion, React Router, TanStack Query, Axios, Recharts, Lucide React, React Hook Form, Zod, Leaflet + OpenStreetMap
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, JWT (`pyjwt`), `bcrypt`, `httpx`
- **Database:** SQLite (zero-config local dev) / PostgreSQL (production via `DATABASE_URL`)
- **AI / ML:** Scikit-learn (`LinearRegression`, `RandomForestRegressor`, `GradientBoostingRegressor`), Pandas, NumPy, Joblib, Pillow, Google Gemini API (`google-genai` SDK)

---

## Project Structure

```text
agrochain-ai/
├── frontend/                  # React + Vite + Tailwind web application
│   └── src/
│       ├── components/        # Logo, SourceBadge, UIHelpers
│       ├── contexts/          # AuthContext, LanguageContext (EN/HI/BN)
│       ├── layouts/           # AppLayout (sidebar, search, notifications)
│       ├── pages/             # All 11 feature modules
│       └── services/          # Axios client + JWT interceptors
├── backend/                   # FastAPI REST API & ML pipeline
│   ├── app/
│   │   ├── api/               # 12 modular FastAPI routers
│   │   ├── core/              # config, database, security, rate limiting
│   │   ├── models/            # 15 SQLAlchemy relational entities
│   │   ├── schemas/           # Pydantic v2 request/response schemas
│   │   ├── services/          # Market provider, weather, assistant, decision engine
│   │   ├── ml/                # price_prediction, crop_quality, spoilage
│   │   ├── data/              # Idempotent demo dataset seeder
│   │   └── main.py
│   ├── alembic/               # Database migration configuration
│   └── tests/                 # End-to-end pytest suite
├── datasets/                  # Sample CSV datasets (clearly labeled DEMO DATA)
├── docs/                      # Architecture, API, and ML methodology docs
├── docker-compose.yml
├── .env.example
└── LICENSE
```

---

## Quick Start (Local Development)

### 1. Backend Setup

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- On first startup, AgroChain AI automatically creates the SQLite database (`backend/data/agrochain.db`), seeds realistic clearly-labeled demo data across 10 Indian markets and 8 crops (180 days of historical prices), and exports `datasets/sample_market_prices.csv`.
- Interactive Swagger docs: `http://localhost:8000/docs`

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

- Open `http://localhost:5173` (Vite proxies `/api` requests to `http://localhost:8000`).

### 3. Optional ML Pre-Training & Tests

```bash
cd backend
.\.venv\Scripts\python.exe app/ml/price_prediction/run_train.py
.\.venv\Scripts\pytest.exe -v
```

---

## Optional Environment Variables

Copy `.env.example` to `backend/.env` (and `frontend/.env.example` to `frontend/.env`) to enable external integrations:

| Variable | Purpose | Default / Fallback |
| :--- | :--- | :--- |
| `SECRET_KEY` | JWT signing secret | Dev fallback (override in prod) |
| `DATABASE_URL` | PostgreSQL connection string | Local SQLite DB |
| `DATA_GOV_IN_API_KEY` | Official AGMARKNET mandi price feed (`data.gov.in`) | `DEMO DATA` provider |
| `GEMINI_API_KEY` | Backend-only Google Gemini API key (EN/HI/BN assistant) | Context-aware FAQ fallback |
| `ENABLE_LIVE_WEATHER` | Open-Meteo live weather (no API key required) | `true` (with offline fallback) |
| `QUALITY_MODEL_PATH` | Optional path for custom vision weights | Heuristic Pillow/NumPy demo mode |
| `VITE_API_BASE_URL` | Backend base URL for deployed frontend | Vite proxy (`http://localhost:8000`) |

---

## Docker Compose Deployment

```bash
docker compose up --build
```

Spins up PostgreSQL 16, FastAPI backend (`:8000`), and Nginx-served React frontend (`:5173`).

---

## Data Transparency & Limitations

- **Market Prices:** Demo records are simulated using an AGMARKNET-compatible schema and visibly tagged `DEMO DATA`. They are never represented as live transactions.
- **Price Predictions:** Models are evaluated honestly via chronological 80/20 splits (MAE, RMSE, R²). Insufficient history lowers the confidence badge explicitly.
- **Crop Quality Assessment:** Without trained neural checkpoints, the module executes real Pillow/NumPy color, uniformity, dark-spot, and sharpness analysis labeled as demonstration mode — **not** an official grading certificate or internal defect scanner.
- **Spoilage Risk:** Explainable crop-physiology heuristic baseline — not lab-validated shelf-life prediction.
- **Logistics Routing:** Displays estimated straight-line corridors (`1.28×` road winding factor) on OpenStreetMap via Leaflet — no invented live vehicle GPS locations.
