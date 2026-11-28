from app.features import build_features
from app.reasons import apply_floors, code_contributions, top_reasons
from app.rules import level_of, rule_score
from app.scenarios import likely_scenario
from app.schemas import ScoreRequest, ScoreResponse

_model = None  # RiskModel, set by set_model() at startup


def set_model(model) -> None:
    global _model
    _model = model


def score_request(req: ScoreRequest) -> ScoreResponse:
    f = build_features(req)
    engine, version = "rules", "rules-v1"
    if _model is not None:
        try:
            score, contrib = _model.predict(f)
            engine, version = "model", _model.version
        except Exception:  # corrupt model at runtime -> rules, never 500
            score, contrib = rule_score(f)
    else:
        score, contrib = rule_score(f)
    codes = top_reasons(contrib, f)
    score, codes = apply_floors(f, score, codes)
    per_code = code_contributions(contrib, f)
    return ScoreResponse(
        score=score,
        level=level_of(score),
        reason_codes=codes,
        engine=engine,
        model_version=version,
        contributions={c: round(per_code.get(c, 0.0), 3) for c in codes},
        # all supported codes, not only the 3 shown (spec §7b: from reason codes and features)
        likely_scenario=likely_scenario(codes + [c for c in per_code if c not in codes], f),
    )
