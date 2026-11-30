"""Trained LightGBM + score mapping, loaded from risk/models/<version>/."""
import json
from pathlib import Path

import lightgbm as lgb
import numpy as np

from app.features import FEATURE_NAMES, SCENARIO_CONTEXT
from app.scenarios import by_code
from app.schemas import LikelyScenario

MODEL_DIR = Path(__file__).resolve().parent.parent / "models" / "v2"


def raw_to_score(raw: np.ndarray, knots_raw: list[float]) -> np.ndarray:
    """Piecewise-linear map: [lo, t30, t60, t80, hi] -> [0, 30, 60, 80, 100]."""
    return np.interp(raw, knots_raw, [0, 30, 60, 80, 100])


SCENARIO_HIGH, SCENARIO_MEDIUM = 0.5, 0.3


class RiskModel:
    def __init__(self, booster: lgb.Booster, knots: list[float], version: str,
                 scenario_booster: lgb.Booster | None = None, scenario_classes: list[str] | None = None):
        self.booster, self.knots, self.version = booster, knots, version
        self.scenario_booster, self.scenario_classes = scenario_booster, scenario_classes or []

    def scenario_proba(self, X: np.ndarray) -> np.ndarray:
        return self.scenario_booster.predict(X)

    def likely(self, f: dict[str, float], context: list[float] | None = None) -> LikelyScenario:
        """Multiclass scenario model (Task 3d): top class with p >= 0.5 -> high, 0.3-0.5 -> medium, else none.
        context = features.scenario_context(age_group, at, caller_identity); None -> unknown (NaN)."""
        ctx = context if context is not None else [float("nan")] * len(SCENARIO_CONTEXT)
        p = self.scenario_proba(np.array([[f[n] for n in FEATURE_NAMES] + list(ctx)], dtype=float))[0]
        return likely_from_proba(p, self.scenario_classes)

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
        scen, classes = None, None
        try:  # optional: missing/corrupt scenario model -> rule table (scenarios.likely_scenario)
            classes = json.loads((d / "scenario.json").read_text(encoding="utf-8"))["classes"]
            scen = lgb.Booster(model_file=str(d / "scenario_model.txt"))
            if scen.num_feature() != len(FEATURE_NAMES) + len(SCENARIO_CONTEXT):
                raise ValueError("scenario model feature count mismatch")
        except Exception:
            scen, classes = None, None
        return cls(booster, th["knots"], meta["version"], scen, classes)

    def predict_raw(self, X: np.ndarray) -> np.ndarray:
        return self.booster.predict(X, raw_score=True)

    def predict(self, f: dict[str, float]) -> tuple[int, dict[str, float]]:
        x = np.array([[f[n] for n in FEATURE_NAMES]], dtype=float)
        contrib = self.booster.predict(x, pred_contrib=True)[0]
        raw = contrib.sum()  # SHAP values + bias = raw margin
        score = int(round(float(raw_to_score(np.array([raw]), self.knots)[0])))
        return score, {n: float(c) for n, c in zip(FEATURE_NAMES, contrib[:-1])}


def likely_from_proba(p: np.ndarray, classes: list[str]) -> LikelyScenario:
    k = int(np.argmax(p))
    match = "high" if p[k] >= SCENARIO_HIGH else "medium" if p[k] >= SCENARIO_MEDIUM else "none"
    if match == "none":
        return LikelyScenario()
    return LikelyScenario(code=classes[k], name=by_code(classes[k]).name, match=match)


def try_load(d: str | Path = MODEL_DIR) -> RiskModel | None:
    try:
        return RiskModel.load(d)
    except Exception:
        return None
