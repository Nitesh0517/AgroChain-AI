# AgroChain AI — ML & Intelligence Methodology

## 1. Price Prediction Pipeline (`backend/app/ml/price_prediction/trainer.py`)

- **Features engineered (11):** `lag_1`, `lag_3`, `lag_7`, `lag_14`, `roll_mean_7`, `roll_mean_14`, `roll_std_7`, `arrival_tonnes`, `month_sin`, `month_cos`, `day_of_week`.
- **Models compared:**
  1. `Linear Regression` (interpretable baseline)
  2. `Random Forest Regressor` (`n_estimators=120, max_depth=8, min_samples_leaf=3`)
  3. `Gradient Boosting Regressor` (`n_estimators=100, learning_rate=0.06, max_depth=4`)
- **Validation:** Chronological 80/20 split (no random shuffling leakage).
- **Metrics reported:** MAE (₹/qtl), RMSE (₹/qtl), and R² computed on held-out test rows. The lowest-RMSE estimator is persisted via `joblib` and used for iterative multi-step forecasting.
- **Uncertainty bands:** Expanding `±1.65 × residual_std × (1 + 0.045 × step)`.
- **Insufficient-data guardrail:** Fewer than 45 records skips ML training and returns a moving average baseline labeled `Limited (Insufficient History)`.

> Note: When operating on `DEMO DATA`, metrics reflect simulated seasonal time series and must not be claimed as live market accuracy.

## 2. Crop Quality Assessment (`backend/app/ml/crop_quality/analyzer.py`)

- Modular pipeline accepting a custom model checkpoint via `QUALITY_MODEL_PATH`.
- Default demo mode performs genuine **Pillow + NumPy** image feature extraction:
  - Foreground masking (excludes bright studio backgrounds)
  - Crop-specific HSV ripe-hue alignment (`color_match_pct`)
  - Luminance uniformity (`uniformity_pct`)
  - Foreground dark-spot/blemish proxy (`dark_spot_pct`)
  - Edge-variance sharpness (`sharpness_score`)
- Always emits an explicit non-certification disclaimer and states clearly that invisible internal defects cannot be diagnosed from a standard photograph.

## 3. Spoilage Risk Model (`backend/app/ml/spoilage/risk_engine.py`)

- Explainable crop-physiology additive heuristic scoring (0–100) using recommended horticultural temperature/humidity ranges:
  - Temperature deviation penalty (scaled by crop perishability)
  - Relative humidity deviation (excess fungal/rot vs low-RH shriveling)
  - Post-harvest age ratio
  - Physical crop condition modifier
  - Storage infrastructure modifier (cold storage vs open floor)
  - Transit duration heat/vibration factor
- Outputs categorized risk (`Low`, `Moderate`, `High`), ranked factor breakdown, actionable recommendations, and an illustrative safe-window estimate explicitly marked heuristic.
