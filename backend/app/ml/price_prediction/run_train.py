"""CLI script to train & evaluate price prediction models for major crops."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.core.database import Base, SessionLocal, engine
from app.data.seed import seed_database
from app.ml.price_prediction.trainer import train_and_evaluate
from app.models.models import Market


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db, export_csv=True)
        markets = db.query(Market).order_by(Market.id.asc()).limit(3).all()
        crops = ["Tomato", "Potato", "Onion", "Mango", "Rice"]
        print("Training AgroChain AI price prediction models...")
        for m in markets:
            for crop in crops:
                res = train_and_evaluate(db, crop, m.id)
                if res.get("trained"):
                    bm = res["best_metrics"]
                    print(
                        f"  [OK] {crop:8s} @ {m.name:28s} | {res['model_name']:28s} | "
                        f"MAE={bm['mae']:6.2f} RMSE={bm['rmse']:6.2f} R2={bm['r2']:.3f}"
                    )
                else:
                    print(f"  [SKIP] {crop} @ {m.name}: {res.get('reason')}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
