"""Traces -> slices.json + diagnosis.md: where the model fails and what to look at next."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from app.features import FEATURE_NAMES
from app.scenarios import by_code

SCAM = ["A1", "A2", "A3", "A4", "B1", "B2", "B3", "B4", "X1"]

# when is a signal "present" in a row (binary features: > 0)
PRESENT = {"amount_to_balance": 0.5, "cum_out_to_balance": 0.5, "chain_len": 3, "growth_ratio": 2,
           "amount_vs_user_median": 5, "rapid_debits": 3}
SIGNALS = [n for n in FEATURE_NAMES if n not in {"log_amount", "hour", "monotonic_frac", "recipient_account_age_days",
                                                 "recipient_unique_senders_24h", "recipient_report_count"}]

# slice prefix -> what to inspect (feature / generator parameter)
HINTS = {
    "scenario=A1": "on_call, topup_then_out, amount_to_balance; generator A1.p_on_call/amount_frac_balance",
    "scenario=A2": "remote_access_app, rapid_debits; generator A2.gap_minutes/p_remote",
    "scenario=A3": "amount_vs_user_median, on_call; generator A3.amount_vnd",
    "scenario=A4": "inbound_bait, chain window 24h (gaps of days fall outside); generator A4.gap_minutes",
    "scenario=B1": "chain_len, growth_ratio, inbound_bait; generator B1.growth/bait",
    "scenario=B2": "weak signals by design (spec ca khó); is_new_recipient, amount_vs_user_median",
    "scenario=B3": "growth_ratio (jump), on_call; generator B3.jump",
    "scenario=B4": "is_new_recipient, pasted_account, amount_vs_user_median",
    "scenario=X1": "family_alert_24h, amount_vs_user_median; generator X1.p_family_alert",
    "scenario=N": "hard negative: compare its params in scenarios.yaml with the scam it resembles",
    "scenario=normal": "real Berka rows: unconstrained features (hour, log_amount, amount_vs_user_median) and noise rates",
    "age_group=": "user_median per age group; amount_vs_user_median",
    "amount=": "log_amount is unconstrained; check amount buckets vs scam amount ranges",
    "step=": "chain features need earlier steps within 24h",
    "signal:": "noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint",
}

AMOUNT_BINS = [0, 1e6, 5e6, 20e6, 100e6, np.inf]
AMOUNT_LABELS = ["<1tr", "1-5tr", "5-20tr", "20-100tr", ">=100tr"]


def present(name: str, value: float) -> bool:
    return value >= PRESENT[name] if name in PRESENT else value > 0


def missing_signals(row: pd.Series) -> list[str]:
    if row.scenario not in SCAM:
        return []
    return [s for s in by_code(row.scenario).signals if not present(s, row[s])]


def session_signal_count(df: pd.DataFrame) -> pd.Series:
    """Per scam session: how many of its scenario's expected signals are present in any step."""
    from app.features import build_features
    from app.schemas import ScoreRequest
    scam = df[df.scenario.isin(SCAM)]
    counts = {}
    for sid, g in scam.groupby("session_id"):
        feats = [build_features(ScoreRequest(**r)) for r in g.request]
        signals = by_code(g.scenario.iloc[0]).signals
        counts[sid] = sum(any(present(sig, f[sig]) for f in feats) for sig in signals)
    return pd.Series(counts, name="n_signals")


def _rate_table(df: pd.DataFrame, by: pd.Series, err: pd.Series, prefix: str) -> list[dict]:
    g = pd.DataFrame({"k": by.astype(str), "e": err.astype(float)}).groupby("k").e.agg(["mean", "sum", "count"])
    return [{"slice": f"{prefix}{k}", "rate": round(r["mean"], 4), "errors": int(r["sum"]), "n": int(r["count"])}
            for k, r in g.iterrows()]


def slices(scored: pd.DataFrame, case_missed: list[dict]) -> dict:
    """FN: scam rows of sessions never reaching HIGH; FP: negative rows reaching HIGH."""
    hi = scored.level.isin(["HIGH", "CRITICAL"])
    scam = scored.scenario.isin(SCAM)
    caught = hi.groupby(scored.session_id).transform("any")
    fn = scam & ~caught
    s, n = scored[scam], scored[~scam]
    fp = hi[~scam]
    amount = pd.cut(n.amount, AMOUNT_BINS, labels=AMOUNT_LABELS, right=False)
    fn_signal, fp_signal = [], []
    for sig in SIGNALS:
        on_s = s[sig].map(lambda v, sig=sig: present(sig, v))
        on_n = n[sig].map(lambda v, sig=sig: present(sig, v))
        fn_signal += _rate_table(s, on_s.map({True: "present", False: "absent"}), fn[scam], f"signal:{sig}=")
        fp_signal += [r for r in _rate_table(n, on_n.map({True: "present", False: "absent"}), fp, f"signal:{sig}=")
                      if r["slice"].endswith("present")]
    return {
        "fn": {"scenario": _rate_table(s, s.scenario, fn[scam], "scenario="),
               "step": _rate_table(s, s.step, fn[scam], "step="),
               "signal": fn_signal},
        "fp": {"scenario": _rate_table(n, n.scenario, fp, "scenario="),
               "age_group": _rate_table(n, n.age_group, fp, "age_group="),
               "amount": _rate_table(n, amount, fp, "amount="),
               "signal": fp_signal},
        "case_bank_missed": case_missed,
    }


def _hint(slice_name: str) -> str:
    for k, v in HINTS.items():
        if slice_name.startswith(k):
            return v
    return ""


def _worst(tables: dict, min_n: int = 5) -> list[dict]:
    """Rank slices by errors x log-lift over the group's overall error rate (excess errors, not size)."""
    first = next(iter(tables.values()))
    base = sum(r["errors"] for r in first) / max(sum(r["n"] for r in first), 1)
    rows = [r for t in tables.values() for r in t if r["n"] >= min_n and r["errors"] > 0 and r["rate"] > base]
    return sorted(rows, key=lambda r: r["errors"] * np.log(r["rate"] / base), reverse=True)[:3]


def _mean_shap(rows: pd.DataFrame, ref: pd.DataFrame | None = None, ascending: bool = False) -> list[tuple[str, float]]:
    """Mean SHAP of the error rows, minus the reference group's mean when given (what sets them apart)."""
    if rows.empty:
        return []
    cols = [f"shap_{n}" for n in FEATURE_NAMES]
    m = rows[cols].mean() - (ref[cols].mean() if ref is not None and len(ref) else 0)
    m.index = FEATURE_NAMES
    return [(k, round(float(v), 3)) for k, v in m.sort_values(ascending=ascending).head(5).items()]


def diagnosis(scorecard: dict, scored: pd.DataFrame, sl: dict) -> str:
    hi = scored.level.isin(["HIGH", "CRITICAL"])
    scam = scored.scenario.isin(SCAM)
    caught = hi.groupby(scored.session_id).transform("any")
    fn_rows = scored[scam & ~caught]
    fp_rows = scored[~scam & hi]
    gates = scorecard["gates"]
    out = [f"# Diagnosis – run {scorecard['run_id']} ({scorecard['split']})", "",
           f"primary = **{scorecard['primary']:.4f}** · gates: " +
           ", ".join(f"{k} {'PASS' if v else 'FAIL'}" for k, v in gates.items()), ""]
    sections = [("FN (scam sessions not reaching HIGH)", sl["fn"], fn_rows, "a1_recall",
                 scored[scam & caught], True, "ΔSHAP vs caught scam rows (most negative = what they lack)"),
                ("FP (negatives reaching HIGH)", sl["fp"], fp_rows, "fpr",
                 scored[~scam], False, "ΔSHAP vs all negatives (what pushes these rows up)")]
    for title, tables, rows, gate, ref, asc, shap_title in sections:
        status = "FAIL" if not gates.get(gate, True) else "pass"
        out += [f"## {title} – gate {gate}: {status}", "", f"{len(rows)} rows.", "", "Top slices:"]
        for r in _worst(tables):
            out.append(f"- `{r['slice']}` rate {r['rate']:.3f} ({r['errors']}/{r['n']}) → {_hint(r['slice'])}")
        out += ["", f"{shap_title}:"]
        out += [f"- {k}: {v}" for k, v in _mean_shap(rows, ref, asc)]
        out += ["", "Examples:"]
        for _, r in rows.head(3).iterrows():
            out.append(f"- {r.scenario} {r.session_id} step {r.step}: score {r.score} {r.level} "
                       f"codes {list(r.reason_codes)} missing {list(r.missing_signals)}")
        out.append("")
    if sl["case_bank_missed"]:
        out += ["## Case bank missed (record only — not for tuning)", ""]
        out += [f"- {c['id']} {c['scenario']}: max {c['max_level']} codes {c['codes']} missing {c['missing']}"
                for c in sl["case_bank_missed"]]
    return "\n".join(out) + "\n"


def write(trace_dir: Path, scorecard: dict, scored: pd.DataFrame, case_missed: list[dict]) -> None:
    trace_dir.mkdir(parents=True, exist_ok=True)
    hi = scored.level.isin(["HIGH", "CRITICAL"])
    scam = scored.scenario.isin(SCAM)
    caught = hi.groupby(scored.session_id).transform("any")
    keep = ["scenario", "session_id", "step", "age_group", "score", "level", "reason_codes", "missing_signals",
            *FEATURE_NAMES, *[f"shap_{n}" for n in FEATURE_NAMES]]
    scored[scam & ~caught][keep].to_parquet(trace_dir / "fn.parquet")
    scored[~scam & hi][keep].to_parquet(trace_dir / "fp.parquet")
    sl = slices(scored, case_missed)
    (trace_dir / "slices.json").write_text(json.dumps(sl, indent=1, ensure_ascii=False), encoding="utf-8")
    (trace_dir / "diagnosis.md").write_text(diagnosis(scorecard, scored, sl), encoding="utf-8")
