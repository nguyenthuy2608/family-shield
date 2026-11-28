"""Trained LightGBM + score mapping, loaded from risk/models/<version>/."""
import json
from pathlib import Path

import lightgbm as lgb
import numpy as np

from app.features import FEATURE_NAMES

MODEL_DIR = Path(__file__).resolve().parent.parent / "models" / "v1"


def raw_to_score(raw: np.ndarray, knots_raw: list[float]) -> np.ndarray:
    """Piecewise-linear map: [lo, t30, t60, t80, hi] -> [0, 30, 60, 80, 100]."""
    return np.interp(raw, knots_raw, [0, 30, 60, 80, 100])


class RiskModel:
    def __init__(self, booster: lgb.Booster, knots: list[float], version: str):
        self.booster, self.knots, self.version = booster, knots, version

    @classmethod
    def load(cls, d: str | Path = MODEL_DIR) -> "RiskModel":
        d = Path(d)
        meta = json.loads((d / "features.json").read_text(encoding="utf-8"))
        if meta["features"] != FEATURE_NAMES:
            raise ValueError("feature list mismatch")
        th = json.loads((d / "thresholds.json").read_text(encoding="utf-8"))
        booster = lgb.Booster(model_file=str(d / "model.txt"))
        if booster.num_feature() != len(FEATURE_NAMES):
            raise ValueError("model feature count mismatch")
        return cls(booster, th["knots"], meta["version"])

    def predict_raw(self, X: np.ndarray) -> np.ndarray:
        return self.booster.predict(X, raw_score=True)

    def predict(self, f: dict[str, float]) -> tuple[int, dict[str, float]]:
        x = np.array([[f[n] for n in FEATURE_NAMES]], dtype=float)
        contrib = self.booster.predict(x, pred_contrib=True)[0]
        raw = contrib.sum()  # SHAP values + bias = raw margin
        score = int(round(float(raw_to_score(np.array([raw]), self.knots)[0])))
        return score, {n: float(c) for n, c in zip(FEATURE_NAMES, contrib[:-1])}


def try_load(d: str | Path = MODEL_DIR) -> RiskModel | None:
    try:
        return RiskModel.load(d)
    except Exception:
        return None
