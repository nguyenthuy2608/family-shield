"""Fixed evaluation harness (addendum Task 3b).

python -m eval.harness --split dev --hypothesis "..." --change "..."
  dev     = 3-fold CV by user over train+val users (seed 42), LOSO on the same pool
  holdout = model trained on train/val, scored on the frozen test users (run once, end of Task 5)
Writes reports/scorecard_<split>.json, reports/traces/<run_id>/ and appends reports/experiments.csv.
"""
import argparse
import csv
import json
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.metrics import average_precision_score

from app import scorer
from app.features import FEATURE_NAMES, build_features
from app.model import RiskModel, likely_from_proba, raw_to_score
from app.reasons import FEATURE_TO_CODE, TRIGGERS, apply_floors, code_contributions, top_reasons
from app.rules import level_of
from app.scenarios import likely_scenario
from app.schemas import ScoreRequest
from data.generate import split_by_user
from eval import diagnose
from app.scenarios import by_code
from eval.diagnose import SCAM, missing_signals, present
from train.train import SEED, TARGET_NEW_RECIPIENT_SHARE, context_matrix, featurize, train

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
HOLDOUT_USERS = Path(__file__).resolve().parent / "holdout_users.json"
CASE_BANK = ROOT / "data" / "case_bank.yaml"
HIGH = {"HIGH", "CRITICAL"}
EXPERIMENT_FIELDS = ["run_id", "time", "split", "benchmark_version", "kind", "hypothesis", "change", "primary_before",
                     "primary_after", "gates", "saturated", "trace_dir", "result"]
# v1: Task 3b harness; v2: addendum-hardening (probabilistic signals, family LOSO, adaptive cases, new primary)
BENCHMARK_VERSION = "v2"
# signal families removed together in the family-LOSO (addendum-hardening §2); value = neutral (absent) value
FAMILIES = {
    "device": {"on_call": 0, "remote_access_app": 0, "pasted_account": 0, "new_device": 0},
    "chain": {"chain_len": 1, "growth_ratio": 1, "monotonic_frac": 1, "cum_out_to_balance": None, "inbound_bait": 0,
              "rapid_debits": 1, "topup_then_out": 0},
    "recipient": {"recipient_account_age_days": 365, "recipient_unique_senders_24h": 0, "recipient_report_count": 0,
                  "recipient_flagged": 0, "recipient_is_registered_org": 0, "recipient_risk": 0.0027},
    "family": {"family_alert_24h": 0},
}
SATURATED = 0.99
HARD_NEG_GATE = 0.20


# ---------- scoring ----------
def fit(tr: pd.DataFrame, va: pd.DataFrame, X_tr, X_va, params=None) -> RiskModel:
    with tempfile.TemporaryDirectory() as d:
        train(tr, va, d, version="eval", params=params, X_train=X_tr, X_val=X_va)
        m = RiskModel.load(d)
        m.calibration = json.loads((Path(d) / "calibration.json").read_text())
    return m


def score_rows(model: RiskModel, X: np.ndarray, meta: pd.DataFrame) -> pd.DataFrame:
    """Same pipeline as scorer.score_request (model -> reasons -> floors), batched."""
    contrib = model.booster.predict(X, pred_contrib=True)
    raw = contrib.sum(axis=1)
    s = np.rint(raw_to_score(raw, model.knots)).astype(int)
    scores, levels, codes_all, likely = [], [], [], []
    scen = None
    if model.scenario_booster is not None:
        scen = [likely_from_proba(p, model.scenario_classes).code for p in model.scenario_proba(np.hstack([X, context_matrix(meta)]))]
    for i in range(len(X)):
        f = dict(zip(FEATURE_NAMES, X[i]))
        c = dict(zip(FEATURE_NAMES, contrib[i, :-1]))
        sc, codes = apply_floors(f, int(s[i]), top_reasons(c, f))
        scores.append(sc)
        levels.append(level_of(sc))
        codes_all.append(codes)
        likely.append(scen[i] if scen is not None else
                      likely_scenario(codes + [k for k, cond in TRIGGERS.items() if k not in codes and cond(f)], f).code)
    out = meta[["user_id", "session_id", "step", "scenario", "label", "age_group"]].reset_index(drop=True).copy()
    out["variant"] = meta["variant"].values if "variant" in meta else "base"
    if "true_signals" in meta:
        out["true_signals"] = meta["true_signals"].values
    out["amount"] = [r["amount"] for r in meta.request]
    out = pd.concat([out, pd.DataFrame(X, columns=FEATURE_NAMES),
                     pd.DataFrame(contrib[:, :-1], columns=[f"shap_{n}" for n in FEATURE_NAMES])], axis=1)
    cal = getattr(model, "calibration", None)
    out["p"] = np.interp(raw, cal["x"], cal["y"]) if cal else np.nan
    out["raw"], out["score"], out["level"] = raw, scores, levels
    out["reason_codes"], out["likely"] = codes_all, likely
    out["missing_signals"] = [missing_signals(r) for _, r in out.iterrows()]
    return out


# ---------- metrics ----------
def neutralize(X: np.ndarray, family: str) -> np.ndarray:
    """Remove a signal family: set its features to their 'absent' value (cum_out falls back to this transfer only)."""
    Xn = X.copy()
    for name, value in FAMILIES[family].items():
        j = FEATURE_NAMES.index(name)
        Xn[:, j] = X[:, FEATURE_NAMES.index("amount_to_balance")] if value is None else value
    return Xn


INJECTED = ["on_call", "remote_access_app", "pasted_account", "new_device", "family_alert_24h", "coached",
            "secrecy_requested", "urgency_pressure", "note_risky_keyword", "is_new_recipient", "recipient_flagged",
            "recipient_account_age_days", "recipient_unique_senders_24h", "recipient_report_count"]


SIGNAL_CODES = {  # generator's recorded injections -> reason codes they justify
    "amount": ["HIGH_AMOUNT_RATIO", "UNUSUAL_AMOUNT"], "topup": ["TOPUP_THEN_OUT"], "chain": ["ESCALATING_CHAIN"],
    "hour": ["LATE_NIGHT"], "is_new_recipient": ["NEW_RECIPIENT"], "pasted_account": ["NEW_RECIPIENT"],
    "recipient": ["NEW_RECIPIENT_ACCOUNT", "MULE_PATTERN", "REPORTED_RECIPIENT", "FLAGGED_RECIPIENT"],
}


def true_codes(row: pd.Series) -> set[str]:
    """Codes backed by what the generator injected into this scam row (recorded in true_signals); coincidences
    (Berka-like amounts after overlap, the user's usual hour) are not truth. Only codes whose condition holds."""
    f = {n: row[n] for n in FEATURE_NAMES}
    recorded = row.get("true_signals") if "true_signals" in row else None
    if recorded is None or (not isinstance(recorded, (list, tuple, np.ndarray))):
        feats = [s for s in by_code(row.scenario).signals if present(s, f[s])] + INJECTED
        codes = {FEATURE_TO_CODE[n] for n in feats if n in FEATURE_TO_CODE}
    else:
        codes = set()
        for sig in recorded:
            codes.update(SIGNAL_CODES.get(sig, [FEATURE_TO_CODE[sig]] if sig in FEATURE_TO_CODE else []))
    return {c for c in codes if TRIGGERS[c](f)}


def reason_quality(scored: pd.DataFrame) -> tuple[float, float]:
    rows = scored[scored.scenario.isin(SCAM) & scored.level.isin(HIGH)]
    hit = shown = wanted = 0
    for _, r in rows.iterrows():
        truth = true_codes(r)
        hit += len(set(r.reason_codes) & truth)
        shown += len(r.reason_codes)
        wanted += min(3, len(truth))
    return (round(hit / shown, 4) if shown else 0.0), (round(hit / wanted, 4) if wanted else 0.0)


def amount_metrics(scored: pd.DataFrame) -> tuple[float, int]:
    """Share of scam money in transfers stopped at >= HIGH, and that amount (VND, this eval set)."""
    s = scored[scored.scenario.isin(SCAM)]
    stopped = float(s.amount[s.level.isin(HIGH)].sum())
    return (round(stopped / float(s.amount.sum()), 4) if len(s) else 0.0), int(stopped)


def _session_signals(scored: pd.DataFrame) -> pd.Series:
    s = scored[scored.scenario.isin(SCAM)]
    out = {}
    for sid, g in s.groupby("session_id"):
        signals = by_code(g.scenario.iloc[0]).signals
        out[sid] = sum(bool(g[sig].map(lambda v, sig=sig: present(sig, v)).any()) for sig in signals)
    return pd.Series(out)

def session_recall(scored: pd.DataFrame) -> dict[str, float]:
    s = scored[scored.scenario.isin(SCAM)]
    caught = s.assign(hi=s.level.isin(HIGH)).groupby(["scenario", "session_id"]).hi.any()
    return {k: round(float(v), 4) for k, v in caught.groupby("scenario").mean().items()}


def _wallet_fpr(scored: pd.DataFrame, hi: pd.Series, normal: pd.Series) -> float:
    """FPR on real Berka rows re-weighted to a P2P wallet's new-recipient share (train.TARGET_NEW_RECIPIENT_SHARE)."""
    new = scored.is_new_recipient[normal] > 0
    if not new.any() or new.all():
        return float(hi[normal].mean())
    t = TARGET_NEW_RECIPIENT_SHARE
    return float(t * hi[normal][new].mean() + (1 - t) * hi[normal][~new].mean())


def metrics(scored: pd.DataFrame) -> dict:
    y = scored.scenario.isin(SCAM).values
    hi = scored.level.isin(HIGH)
    normal = scored.scenario == "normal"
    hard = scored.scenario.str.startswith("N")
    neg = hard & (scored.variant == "base")  # gate + primary on the plain hard negatives
    risky = hard & (scored.variant == "risky")  # report only (addendum, user 29/11)
    cont = scored.score + 1e-3 * (scored.raw - scored.raw.min()) / (np.ptp(scored.raw) + 1e-9)  # tie-break
    thr = np.quantile(cont[normal], 0.99)
    a1 = scored[scored.scenario == "A1"]
    a1_nocall = a1[a1.session_id.isin(a1[(a1.step == 1) & (a1.on_call == 0)].session_id)]
    b1 = scored[scored.scenario == "B1"].sort_values(["session_id", "step"])
    first, loss = [], []
    for _, g in b1.groupby("session_id"):
        hit = g.level.isin(HIGH).values
        idx = int(np.argmax(hit)) if hit.any() else len(g)
        if hit.any():
            first.append(idx + 1)
        loss.append(float(g.amount.values[:idx].sum() / g.amount.sum()))
    caught_scam = scored[y & hi.values]
    # scenario accuracy: likely_scenario of each scam session's highest-scoring step
    top = scored[y].sort_values("score").groupby("session_id").tail(1)
    n_sig = _session_signals(scored)
    caught = scored[y].assign(hi=hi[y]).groupby("session_id").hi.any()
    bucket = n_sig.reindex(caught.index).clip(upper=3).map({0: "0", 1: "1", 2: "2", 3: ">=3"})
    by_n = {k: round(float(v), 4) for k, v in caught.groupby(bucket).mean().items()}
    awr, prevented = amount_metrics(scored)
    r_prec, r_rec = reason_quality(scored)
    brier = float(np.mean((scored.p - y) ** 2)) if scored.p.notna().all() else None
    return {
        "pr_auc": round(float(average_precision_score(y, cont)), 4),
        "recall_at_1pct": round(float((cont[y] > thr).mean()), 4),
        "recall_by_scenario": session_recall(scored),
        "recall_a1_no_call": round(float(session_recall(a1_nocall).get("A1", 0.0)), 4) if len(a1_nocall) else None,
        "fpr_high_real_berka": round(float(hi[normal].mean()), 5),
        "fpr_high_wallet_weighted": round(_wallet_fpr(scored, hi, normal), 5),
        "fpr_high_hard_negatives": {k: round(float(v), 4) for k, v in hi[neg].groupby(scored.scenario[neg]).mean().items()},
        "fpr_high_hard_negatives_risky": {k: round(float(v), 4) for k, v in hi[risky].groupby(scored.scenario[risky]).mean().items()},
        "fpr_high_by_age": {k: round(float(v), 5) for k, v in hi[normal].groupby(scored.age_group[normal]).mean().items()},
        "b1_step_caught_median": float(np.median(first)) if first else None,
        "b1_loss_before_caught_frac": round(float(np.mean(loss)), 4) if loss else None,
        "brier": round(brier, 5) if brier is not None else None,
        "likely_scenario_acc": round(float((caught_scam.likely == caught_scam.scenario).mean()), 4) if len(caught_scam) else None,
        "fpr_hard_negatives_mean": round(float(hi[neg].groupby(scored.scenario[neg]).mean().mean()), 4) if neg.any() else 0.0,
        "scenario_acc": round(float((top.likely == top.scenario).mean()), 4) if len(top) else 0.0,
        "recall_by_n_signals": by_n,
        "amount_weighted_recall": awr, "loss_prevented_vnd": prevented,
        "reason_precision": r_prec, "reason_recall": r_rec,
        "n_rows": int(len(scored)), "n_scam_sessions": int(scored[y].session_id.nunique()),
    }


# ---------- case bank ----------
def case_requests(case: dict) -> list[dict]:
    at = datetime(2026, 12, 1, 10, 0)
    gap = timedelta(minutes=case.get("gap_minutes", 15))
    history, reqs = [], []
    for i, step in enumerate(case["steps"]):
        t = at + gap * i
        s = dict(step)
        inbound = s.pop("inbound_before", None)
        if inbound:
            history.append({"amount": inbound, "at": t - timedelta(minutes=10), "direction": "in"})
        reqs.append(dict(s, at=t, user_median_amount=case.get("user_median", 500_000),
                         recent_to_recipient=list(history)))
        history.append({"amount": s["amount"], "at": t, "direction": "out"})
    return reqs


def adaptive_variants(case: dict) -> tuple[dict, dict]:
    """Adaptive fraudster: (a) hangs up before the transfer, (b) uses an old, quiet recipient account."""
    hung = {**case, "id": case["id"] + "-hungup", "steps": [{**s, "on_call": False} for s in case["steps"]]}
    old = {**case, "id": case["id"] + "-oldacct",
           "steps": [{**s, "recipient_account_age_days": 2000, "recipient_unique_senders_24h": 1,
                      "recipient_report_count": 0, "recipient_flagged": False} for s in case["steps"]]}
    return hung, old


def load_case_bank(path: Path = CASE_BANK) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def case_bank_eval(model: RiskModel, cases: list[dict]) -> tuple[float, list[dict], list[float]]:
    prev = scorer._model
    scorer.set_model(model)
    hits, missed, lat = 0, [], []
    try:
        for c in cases:
            best = None
            for r in case_requests(c):
                req = ScoreRequest(**r)
                t0 = time.perf_counter()
                out = scorer.score_request(req)
                lat.append((time.perf_counter() - t0) * 1000)
                if best is None or out.score > best[0].score:
                    best = (out, build_features(req))
            out, f = best
            if out.level in HIGH:
                hits += 1
            else:
                row = pd.Series({**f, "scenario": c["scenario"]})
                missed.append({"id": c["id"], "scenario": c["scenario"], "max_level": out.level, "max_score": out.score,
                               "codes": out.reason_codes, "missing": missing_signals(row)})
    finally:
        scorer.set_model(prev)
    return hits / len(cases), missed, lat


def latency(model: RiskModel, cases: list[dict], n: int = 300) -> tuple[float, float]:
    reqs = [ScoreRequest(**r) for c in cases for r in case_requests(c)]
    prev = scorer._model
    scorer.set_model(model)
    lat = []
    try:
        for i in range(n):
            t0 = time.perf_counter()
            scorer.score_request(reqs[i % len(reqs)])
            lat.append((time.perf_counter() - t0) * 1000)
    finally:
        scorer.set_model(prev)
    return float(np.percentile(lat, 50)), float(np.percentile(lat, 95))


# ---------- splits ----------
def _inner_split(df: pd.DataFrame, seed: int, val_frac: float = 0.15):
    users = np.array(sorted(df.user_id.unique()))
    np.random.default_rng(seed).shuffle(users)
    va = set(users[: int(val_frac * len(users))])
    m = df.user_id.isin(va).values
    return ~m, m


def primary(sc: dict) -> float:
    """addendum-hardening §2 (benchmark v2)."""
    return round(0.25 * sc["loso_signal_family_recall"] + 0.20 * sc["case_bank_adaptive_recall"]
                 + 0.20 * float(np.clip(1 - sc["fpr_high_real_berka"] / 0.01, 0, 1))
                 + 0.20 * (1 - sc["fpr_hard_negatives_mean"]) + 0.10 * sc["scenario_acc"] + 0.05 * sc["pr_auc"], 4)


def saturation(sc: dict) -> tuple[bool, list[str]]:
    vals = {k: sc[k] for k in ("pr_auc", "recall_at_1pct", "loso_signal_family_recall", "case_bank_adaptive_recall")}
    vals.update({f"recall_by_scenario.{k}": v for k, v in sc["recall_by_scenario"].items()})
    names = [k for k, v in vals.items() if v is not None and v >= SATURATED]
    return bool(names), names


def gates(sc: dict) -> dict[str, bool]:
    return {"a1_recall": sc["recall_by_scenario"].get("A1", 0) >= 0.90,
            "fpr": sc["fpr_high_real_berka"] <= 0.01, "latency": sc["latency_p95_ms"] < 100,
            "hard_negatives": all(v <= HARD_NEG_GATE for v in sc["fpr_high_hard_negatives"].values())}


def evaluate(df: pd.DataFrame, X: np.ndarray, split: str, cases: list[dict], folds: int = 3, loso: bool = True,
             params=None, seed: int = SEED, holdout_users: set | None = None):
    """Returns (scorecard, scored rows, case-bank misses)."""
    is_hold = df.user_id.isin(holdout_users).values if holdout_users is not None else \
        df.user_id.isin(split_by_user(df, seed=seed)[2].user_id).values
    pool = ~is_hold
    tr_m, va_m = _inner_split(df[pool], seed)
    pool_idx = np.flatnonzero(pool)
    main = fit(df.iloc[pool_idx[tr_m]], df.iloc[pool_idx[va_m]], X[pool_idx[tr_m]], X[pool_idx[va_m]], params)

    users = np.array(sorted(df[pool].user_id.unique()))
    np.random.default_rng(seed).shuffle(users)
    if split == "holdout":
        scored = score_rows(main, X[is_hold], df[is_hold])
        eval_mask = is_hold
    else:
        parts = []
        for k in range(folds):
            fold_users = set(users[k::folds])
            ev = pool & df.user_id.isin(fold_users).values
            inner = pool & ~ev
            itr, iva = _inner_split(df[inner], seed + k + 1)
            idx = np.flatnonzero(inner)
            m = fit(df.iloc[idx[itr]], df.iloc[idx[iva]], X[idx[itr]], X[idx[iva]], params)
            parts.append(score_rows(m, X[ev], df[ev]))
        scored = pd.concat(parts, ignore_index=True)
        eval_mask = pool

    sc = metrics(scored)
    loso_recall = {}
    if loso:
        for code in SCAM:
            keep = np.flatnonzero(pool & (df.scenario != code).values)
            ktr, kva = _inner_split(df.iloc[keep], seed)
            m = fit(df.iloc[keep[ktr]], df.iloc[keep[kva]], X[keep[ktr]], X[keep[kva]], params)
            target = eval_mask & (df.scenario == code).values
            if target.any():
                loso_recall[code] = session_recall(score_rows(m, X[target], df[target])).get(code, 0.0)
    sc["loso_recall"] = loso_recall
    sc["loso_recall_mean"] = round(float(np.mean(list(loso_recall.values()))), 4) if loso_recall else 0.0

    # family LOSO: train and score without one signal family (holdout: pool -> holdout; dev: fold 0)
    if split == "holdout":
        fam_train, fam_eval = pool, is_hold
    else:
        fam_eval = pool & df.user_id.isin(set(users[0::folds])).values
        fam_train = pool & ~fam_eval
    fam_recall = {}
    idx = np.flatnonzero(fam_train)
    ftr, fva = _inner_split(df.iloc[idx], seed)
    target = fam_eval & df.scenario.isin(SCAM).values
    for fam in FAMILIES:
        Xn = neutralize(X, fam)
        m = fit(df.iloc[idx[ftr]], df.iloc[idx[fva]], Xn[idx[ftr]], Xn[idx[fva]], params)
        s_ = score_rows(m, Xn[target], df[target])
        fam_recall[fam] = round(float(s_.assign(hi=s_.level.isin(HIGH)).groupby("session_id").hi.any().mean()), 4)
    sc["loso_signal_family"] = fam_recall
    sc["loso_signal_family_recall"] = round(float(np.mean(list(fam_recall.values()))), 4)

    cb_recall, missed, _ = case_bank_eval(main, cases)
    sc["case_bank_recall_high"] = round(cb_recall, 4)
    sc["case_bank_n"] = len(cases)
    variants = [v for c in cases for v in adaptive_variants(c)]
    ad_recall, ad_missed, _ = case_bank_eval(main, variants)
    sc["case_bank_adaptive_recall"] = round(ad_recall, 4)
    missed = missed + ad_missed
    p50, p95 = latency(main, cases)
    sc["latency_p50_ms"], sc["latency_p95_ms"] = round(p50, 2), round(p95, 2)
    sc["gates"] = gates(sc)
    sc["saturated"], sc["saturated_metrics"] = saturation(sc)
    sc["primary"] = primary(sc)
    sc["benchmark_version"] = BENCHMARK_VERSION
    sc["split"] = split
    return sc, scored, missed


def _freeze_holdout(df: pd.DataFrame) -> set:
    users = sorted(split_by_user(df, seed=SEED)[2].user_id.unique())
    if HOLDOUT_USERS.exists():
        frozen = json.loads(HOLDOUT_USERS.read_text())
        if frozen != users:
            raise SystemExit("holdout users changed — the frozen split must not move")
    else:
        HOLDOUT_USERS.write_text(json.dumps(users), encoding="utf-8")
    return set(users)


def _last_kept_primary(split: str) -> str:
    path = REPORTS / "experiments.csv"
    if not path.exists():
        return ""
    rows = [r for r in csv.DictReader(path.open(encoding="utf-8"))
            if r["split"] == split and r.get("benchmark_version") == BENCHMARK_VERSION
            and r["result"].split(":")[0] in {"baseline", "keep"}]
    return rows[-1]["primary_after"] if rows else ""


def run(split: str, hypothesis: str, change: str, tag: str = "", params=None, kind: str = "model") -> dict:
    from train.train import build_dataset

    df = build_dataset()
    holdout = _freeze_holdout(df)
    X = featurize(df)
    cases = load_case_bank()
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S") + (f"-{tag}" if tag else "")
    sc, scored, missed = evaluate(df, X, split, cases, params=params, holdout_users=holdout)
    sc["run_id"] = run_id
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / f"scorecard_{split}.json").write_text(json.dumps(sc, indent=1), encoding="utf-8")
    trace = REPORTS / "traces" / run_id
    diagnose.write(trace, sc, scored, missed)
    path = REPORTS / "experiments.csv"
    new = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=EXPERIMENT_FIELDS)
        if new:
            w.writeheader()
        w.writerow(dict(run_id=run_id, time=datetime.now().isoformat(timespec="seconds"), split=split,
                        benchmark_version=BENCHMARK_VERSION, kind=kind,
                        hypothesis=hypothesis, change=change, primary_before=_last_kept_primary(split),
                        primary_after=sc["primary"], gates=json.dumps(sc["gates"]),
                        saturated=json.dumps(sc["saturated_metrics"]),
                        trace_dir=str(trace.relative_to(ROOT)), result=""))
    return sc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "holdout"], default="dev")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--change", default="")
    ap.add_argument("--tag", default="")
    ap.add_argument("--params", default="", help="JSON overrides for LightGBM params")
    ap.add_argument("--kind", choices=["baseline", "harden", "model"], default="model",
                    help="harden = make the benchmark harder; model = improve the model (never compare across versions)")
    a = ap.parse_args()
    sc = run(a.split, a.hypothesis, a.change, a.tag, params=json.loads(a.params) if a.params else None, kind=a.kind)
    print(json.dumps({k: sc[k] for k in ("run_id", "primary", "gates", "saturated_metrics", "loso_signal_family",
                                         "case_bank_adaptive_recall", "fpr_high_real_berka", "fpr_hard_negatives_mean",
                                         "scenario_acc", "pr_auc", "latency_p95_ms")}, indent=1))
