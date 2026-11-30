from app.features import build_features, scenario_context
from app.reasons import TRIGGERS, apply_floors, code_contributions, top_reasons
from app.rules import level_of, rule_score
from app.scenarios import likely_scenario
from app.schemas import ScoreRequest, ScoreResponse

_model = None  # RiskModel, set by set_model() at startup


def set_model(model) -> None:
    global _model
    _model = model


def _likely(engine: str, codes: list[str], per_code: dict, f: dict, req: ScoreRequest):
    if engine == "model" and getattr(_model, "scenario_booster", None) is not None:
        try:
            return _model.likely(f, scenario_context(req.user_age_group, req.at, req.coaching.caller_identity))
        except Exception:  # fall through to the rule table
            pass
    # rule table over every code whose condition holds, not only the 3 shown (spec §7b: codes and features)
    return likely_scenario(codes + [c for c, cond in TRIGGERS.items() if c not in codes and cond(f)], f)


def score_request(req: ScoreRequest, with_counterfactuals: bool = True) -> ScoreResponse:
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
    cfs = None
    if with_counterfactuals and level_of(score) in ("HIGH", "CRITICAL"):
        from app.counterfactual import counterfactuals
        cfs = [c["text"] for c in counterfactuals(req, score)] or None
    return ScoreResponse(
        score=score,
        level=level_of(score),
        reason_codes=codes,
        engine=engine,
        model_version=version,
        contributions={c: round(per_code.get(c, 0.0), 3) for c in codes},
        likely_scenario=_likely(engine, codes, per_code, f, req),
        counterfactuals=cfs,
    )
