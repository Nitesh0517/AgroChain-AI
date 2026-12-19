# Datasets Directory

This directory contains sample CSV datasets exported automatically by `backend/app/data/seed.py`:

- `sample_market_prices.csv` — Multi-state simulated Indian mandi price records (AGMARKNET-compatible schema) tagged `DEMO DATA`.
- `sample_crop_data.csv` — Reference optimal post-harvest temperature, humidity, and ambient shelf-life parameters used by the explainable spoilage risk baseline.

> **Transparency Notice:** All records in `sample_market_prices.csv` are synthetic demonstration series generated for offline hackathon evaluation and ML pipeline verification. Configure `DATA_GOV_IN_API_KEY` in `backend/.env` to connect live AGMARKNET feeds.
