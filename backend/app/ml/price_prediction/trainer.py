"""Scikit-learn agricultural price forecasting pipeline.

Compares three regression models on chronological splits:
1. Linear Regression (baseline)
2. Random Forest Regressor
3. Gradient Boosting Regressor

Computes honest MAE, RMSE, and R² metrics on held-out test records,
persists the best model with joblib, and outputs forecast uncertainty intervals.
"""

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sqlalchemy.orm import Session

from app.core.logging_config import logger
from app.models.models import Market, MarketPrice

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

FEATURE_COLUMNS = [
    "lag_1",
    "lag_3",
    "lag_7",
    "lag_14",
    "roll_mean_7",
    "roll_mean_14",
    "roll_std_7",
    "arrival_tonnes",
    "month_sin",
    "month_cos",
    "dow",
]

MIN_RECORDS_FOR_ML = 45
MIN_RECORDS_FOR_MODERATE_CONF = 120


def _artifact_path(crop_name: str, market_id: int) -> Path:
    safe_crop = "".join(c.lower() for c in crop_name if c.isalnum())
    return ARTIFACTS_DIR / f"price_model_{safe_crop}_m{market_id}.joblib"


def _build_feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Create lag, rolling, arrival, and cyclical calendar features."""
    work = df.sort_values("price_date").copy()
    work["modal_price"] = work["modal_price"].astype(float)
    work["arrival_tonnes"] = work["arrival_tonnes"].astype(float)
    work["dt"] = pd.to_datetime(work["price_date"])

    work["lag_1"] = work["modal_price"].shift(1)
    work["lag_3"] = work["modal_price"].shift(3)
    work["lag_7"] = work["modal_price"].shift(7)
    work["lag_14"] = work["modal_price"].shift(14)
    work["roll_mean_7"] = work["modal_price"].shift(1).rolling(7).mean()
    work["roll_mean_14"] = work["modal_price"].shift(1).rolling(14).mean()
    work["roll_std_7"] = work["modal_price"].shift(1).rolling(7).std().fillna(0.0)

    month = work["dt"].dt.month
    work["month_sin"] = np.sin(2.0 * np.pi * month / 12.0)
    work["month_cos"] = np.cos(2.0 * np.pi * month / 12.0)
    work["dow"] = work["dt"].dt.day_of_week

    return work.dropna(subset=FEATURE_COLUMNS + ["modal_price"]).reset_index(drop=True)


def _evaluate_model(model, X_train, y_train, X_test, y_test) -> Tuple[Any, Dict[str, float], float]:
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    mae = float(mean_absolute_error(y_test, preds))
    rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
    r2 = float(r2_score(y_test, preds)) if len(y_test) > 2 and np.std(y_test) > 1e-6 else 0.0
    residuals = y_test - preds
    resid_std = float(np.std(residuals)) if len(residuals) > 1 else rmse
    return model, {"mae": round(mae, 2), "rmse": round(rmse, 2), "r2": round(r2, 4)}, resid_std


def _load_history_df(db: Session, crop_name: str, market_id: Optional[int]) -> Tuple[pd.DataFrame, Optional[Market], str]:
    market = None
    if market_id:
        market = db.query(Market).filter(Market.id == market_id).first()
    if not market:
        market = db.query(Market).order_by(Market.id.asc()).first()
    if not market:
        return pd.DataFrame(), None, "DEMO DATA"

    rows = (
        db.query(MarketPrice)
        .filter(MarketPrice.market_id == market.id, MarketPrice.crop_name.ilike(crop_name))
        .order_by(MarketPrice.price_date.asc())
        .all()
    )
    if not rows:
        return pd.DataFrame(), market, "DEMO DATA"

    data_source = rows[-1].data_source
    df = pd.DataFrame(
        [
            {
                "price_date": r.price_date,
                "modal_price": r.modal_price,
                "min_price": r.min_price,
                "max_price": r.max_price,
                "arrival_tonnes": r.arrival_tonnes,
            }
            for r in rows
        ]
    )
    return df, market, data_source


def train_and_evaluate(db: Session, crop_name: str, market_id: int) -> Dict[str, Any]:
    """Train baseline + ensemble regressors and persist the best model by RMSE."""
    df, market, data_source = _load_history_df(db, crop_name, market_id)
    if df.empty or len(df) < MIN_RECORDS_FOR_ML or not market:
        return {
            "trained": False,
            "reason": f"Insufficient historical records ({len(df)} found, minimum {MIN_RECORDS_FOR_ML} required).",
            "records_count": len(df),
            "data_source": data_source,
        }

    feat_df = _build_feature_frame(df)
    if len(feat_df) < 25:
        return {
            "trained": False,
            "reason": f"Insufficient feature rows after lagging ({len(feat_df)}).",
            "records_count": len(df),
            "data_source": data_source,
        }

    split_idx = max(15, int(len(feat_df) * 0.8))
    train_df = feat_df.iloc[:split_idx]
    test_df = feat_df.iloc[split_idx:]
    if len(test_df) < 5:
        split_idx = len(feat_df) - 5
        train_df = feat_df.iloc[:split_idx]
        test_df = feat_df.iloc[split_idx:]

    X_train, y_train = train_df[FEATURE_COLUMNS].values, train_df["modal_price"].values
    X_test, y_test = test_df[FEATURE_COLUMNS].values, test_df["modal_price"].values

    candidates = {
        "Linear Regression (Baseline)": LinearRegression(),
        "Random Forest Regressor": RandomForestRegressor(
            n_estimators=120, max_depth=8, min_samples_leaf=3, random_state=42
        ),
        "Gradient Boosting Regressor": GradientBoostingRegressor(
            n_estimators=100, learning_rate=0.06, max_depth=4, random_state=42
        ),
    }

    comparison = {}
    best_name = None
    best_rmse = float("inf")
    best_model = None
    best_resid_std = 0.0

    for name, estimator in candidates.items():
        fitted, metrics, resid_std = _evaluate_model(estimator, X_train, y_train, X_test, y_test)
        comparison[name] = metrics
        if metrics["rmse"] < best_rmse:
            best_rmse = metrics["rmse"]
            best_name = name
            best_model = fitted
            best_resid_std = resid_std

    # Refit winning estimator on all feature rows for forward prediction
    best_model.fit(feat_df[FEATURE_COLUMNS].values, feat_df["modal_price"].values)

    artifact = {
        "model": best_model,
        "model_name": best_name,
        "feature_columns": FEATURE_COLUMNS,
        "comparison": comparison,
        "best_metrics": comparison[best_name],
        "residual_std": round(best_resid_std, 2),
        "train_rows": len(train_df),
        "test_rows": len(test_df),
        "total_records": len(df),
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "crop_name": crop_name,
        "market_id": market.id,
        "market_name": market.name,
        "data_source": data_source,
    }

    joblib.dump(artifact, _artifact_path(crop_name, market.id))
    logger.info("Trained %s for %s @ %s | RMSE=%.2f MAE=%.2f R2=%.3f", best_name, crop_name, market.name, comparison[best_name]["rmse"], comparison[best_name]["mae"], comparison[best_name]["r2"])
    return {"trained": True, **artifact}


def predict_prices(
    db: Session,
    crop_name: str,
    market_id: Optional[int] = None,
    horizon_days: int = 14,
) -> Dict[str, Any]:
    """Generate iterative multi-day price forecast with honest uncertainty intervals."""
    df, market, data_source = _load_history_df(db, crop_name, market_id)
    if not market or df.empty:
        raise ValueError(f"No historical price data available for '{crop_name}'.")

    df = df.sort_values("price_date").reset_index(drop=True)
    current_price = float(df["modal_price"].iloc[-1])
    last_date: date = df["price_date"].iloc[-1]
    mean_arrival = float(df["arrival_tonnes"].tail(14).mean())

    # Try loading persisted model; train on demand if missing or outdated
    path = _artifact_path(crop_name, market.id)
    artifact = None
    if len(df) >= MIN_RECORDS_FOR_ML:
        if path.exists():
            try:
                loaded = joblib.load(path)
                if loaded.get("total_records") == len(df):
                    artifact = loaded
            except Exception:
                artifact = None
        if artifact is None:
            result = train_and_evaluate(db, crop_name, market.id)
            if result.get("trained"):
                artifact = result

    # Fallback when historical records are insufficient for ML
    if artifact is None:
        recent_mean = float(df["modal_price"].tail(min(7, len(df))).mean())
        recent_std = float(df["modal_price"].tail(min(14, len(df))).std() or current_price * 0.06)
        forecast_points = []
        for step in range(1, horizon_days + 1):
            f_date = last_date + timedelta(days=step)
            spread = 1.64 * recent_std * (1 + step * 0.04)
            forecast_points.append({
                "date": f_date.isoformat(),
                "predicted_price": round(recent_mean, 0),
                "low": round(max(300.0, recent_mean - spread), 0),
                "high": round(recent_mean + spread, 0),
            })
        return {
            "market_id": market.id,
            "market_name": market.name,
            "crop_name": crop_name,
            "horizon_days": horizon_days,
            "current_modal_price": round(current_price, 0),
            "predicted_modal_price": round(recent_mean, 0),
            "predicted_low": forecast_points[-1]["low"],
            "predicted_high": forecast_points[-1]["high"],
            "trend_direction": "Stable",
            "confidence_level": "Limited (Insufficient History)",
            "model_used": "Moving Average Baseline (Insufficient ML Data)",
            "metrics_json": {
                "comparison": {},
                "best_metrics": None,
                "records_count": len(df),
                "note": f"Only {len(df)} historical records available. At least {MIN_RECORDS_FOR_ML} records are required to train and evaluate ML regressors.",
            },
            "forecast_points": forecast_points,
            "history_tail": [
                {"date": r["price_date"].isoformat(), "modal_price": round(float(r["modal_price"]), 0)}
                for _, r in df.tail(35).iterrows()
            ],
            "data_source": data_source,
        }

    # Iterative multi-step forecast
    model = artifact["model"]
    resid_std = max(float(artifact["residual_std"]), current_price * 0.02)
    history_prices: List[float] = df["modal_price"].astype(float).tolist()
    forecast_points = []

    for step in range(1, horizon_days + 1):
        f_date = last_date + timedelta(days=step)
        lag_1 = history_prices[-1]
        lag_3 = history_prices[-3] if len(history_prices) >= 3 else lag_1
        lag_7 = history_prices[-7] if len(history_prices) >= 7 else lag_1
        lag_14 = history_prices[-14] if len(history_prices) >= 14 else lag_7
        roll_mean_7 = float(np.mean(history_prices[-7:]))
        roll_mean_14 = float(np.mean(history_prices[-14:]))
        roll_std_7 = float(np.std(history_prices[-7:])) if len(history_prices) >= 7 else 0.0
        month = f_date.month
        features = np.array([[
            lag_1,
            lag_3,
            lag_7,
            lag_14,
            roll_mean_7,
            roll_mean_14,
            roll_std_7,
            mean_arrival,
            float(np.sin(2.0 * np.pi * month / 12.0)),
            float(np.cos(2.0 * np.pi * month / 12.0)),
            float(f_date.weekday()),
        ]])
        pred = float(model.predict(features)[0])
        pred = max(350.0, pred)
        # Mild uncertainty expansion with forecast horizon
        half_band = 1.65 * resid_std * (1.0 + 0.045 * step)
        history_prices.append(pred)
        forecast_points.append({
            "date": f_date.isoformat(),
            "predicted_price": round(pred, 0),
            "low": round(max(300.0, pred - half_band), 0),
            "high": round(pred + half_band, 0),
        })

    final_pred = forecast_points[-1]["predicted_price"]
    pct_change = ((final_pred - current_price) / max(1.0, current_price)) * 100.0
    if pct_change > 2.2:
        trend = "Upward"
    elif pct_change < -2.2:
        trend = "Downward"
    else:
        trend = "Stable"

    r2 = artifact["best_metrics"]["r2"]
    n_records = artifact["total_records"]
    if n_records >= MIN_RECORDS_FOR_MODERATE_CONF and r2 >= 0.45:
        confidence = "Moderate"
    elif n_records >= MIN_RECORDS_FOR_ML:
        confidence = "Limited"
    else:
        confidence = "Low"

    return {
        "market_id": market.id,
        "market_name": market.name,
        "crop_name": crop_name,
        "horizon_days": horizon_days,
        "current_modal_price": round(current_price, 0),
        "predicted_modal_price": round(final_pred, 0),
        "predicted_low": forecast_points[-1]["low"],
        "predicted_high": forecast_points[-1]["high"],
        "expected_change_pct": round(pct_change, 2),
        "trend_direction": trend,
        "confidence_level": confidence,
        "model_used": artifact["model_name"],
        "metrics_json": {
            "comparison": artifact["comparison"],
            "best_metrics": artifact["best_metrics"],
            "train_rows": artifact["train_rows"],
            "test_rows": artifact["test_rows"],
            "records_count": n_records,
            "residual_std": artifact["residual_std"],
            "trained_at": artifact["trained_at"],
            "note": (
                "Evaluated on a chronological 80/20 split of historical records. "
                "When using DEMO DATA, metrics reflect simulated seasonal series rather than live mandi volatility."
            ),
        },
        "forecast_points": forecast_points,
        "history_tail": [
            {"date": r["price_date"].isoformat(), "modal_price": round(float(r["modal_price"]), 0)}
            for _, r in df.tail(35).iterrows()
        ],
        "data_source": data_source,
    }


def get_model_metrics_summary(db: Session) -> List[Dict[str, Any]]:
    """Return metrics for all persisted price prediction models."""
    results = []
    for path in sorted(ARTIFACTS_DIR.glob("price_model_*.joblib")):
        try:
            art = joblib.load(path)
            results.append({
                "crop_name": art.get("crop_name"),
                "market_id": art.get("market_id"),
                "market_name": art.get("market_name"),
                "model_used": art.get("model_name"),
                "best_metrics": art.get("best_metrics"),
                "comparison": art.get("comparison"),
                "records_count": art.get("total_records"),
                "train_rows": art.get("train_rows"),
                "test_rows": art.get("test_rows"),
                "trained_at": art.get("trained_at"),
                "data_source": art.get("data_source", "DEMO DATA"),
            })
        except Exception:
            continue
    return results
