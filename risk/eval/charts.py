"""Task 13: pitch charts -> reports/charts/*.png (+ the same data as CSV, the table view).

python -m eval.charts
Palette: reference categorical slots 1-3 (validated: CVD ΔE 12.6, normal 28.1; contrast WARN -> direct labels on
every line/bar end). One axis per chart, thin marks, recessive grid, text in text inks.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import precision_recall_curve  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "charts"
SERIES = {"lightgbm": "#257de0", "rules": "#f47230", "logistic_regression": "#00b894"}
LABEL = {"lightgbm": "LightGBM (v2)", "rules": "Bộ luật", "logistic_regression": "Logistic Regression"}
TEXT, TEXT2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"


def _style(ax, title: str, xlabel: str = "", ylabel: str = "") -> None:
    ax.set_facecolor(SURFACE)
    ax.set_title(title, loc="left", color=TEXT, fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel(xlabel, color=TEXT2, fontsize=9)
    ax.set_ylabel(ylabel, color=TEXT2, fontsize=9)
    ax.tick_params(colors=TEXT2, labelsize=9, length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="x" if ax.get_xlabel() and not ax.get_ylabel() else "both", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _save(fig, name: str, table: pd.DataFrame) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=180, bbox_inches="tight", facecolor=SURFACE)
    table.to_csv(OUT / f"{name}.csv", index=False)
    plt.close(fig)


def hbar(values: dict[str, float], title: str, name: str, xlabel: str, fmt="{:.0%}", ref: float | None = None,
         ref_label: str = "") -> None:
    items = sorted(values.items(), key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(7, 0.42 * len(items) + 1.2))
    y = np.arange(len(items))
    ax.barh(y, [v for _, v in items], height=0.6, color=SERIES["lightgbm"], edgecolor=SURFACE, linewidth=2)
    ax.set_yticks(y, [k for k, _ in items])
    for yi, (_, v) in zip(y, items):
        ax.text(v, yi, " " + fmt.format(v), va="center", ha="left" if v >= 0 else "right", color=TEXT, fontsize=9)
    lo, hi = min(0, min(v for _, v in items)), max(0, max(v for _, v in items))
    span = (hi - lo) or 1
    ax.set_xlim(lo - 0.18 * span if lo < 0 else 0, hi + 0.15 * span)
    if ref is not None:
        ax.axvline(ref, color=TEXT2, linewidth=1, linestyle=(0, (3, 3)))
        ax.text(ref, len(items) - 0.4, f" {ref_label}", color=TEXT2, fontsize=8, va="bottom")
    _style(ax, title, xlabel)
    ax.grid(axis="y", visible=False)
    _save(fig, name, pd.DataFrame(items, columns=["item", "value"]))


def pr_curves(curves: dict[str, tuple[np.ndarray, np.ndarray]], name: str = "pr_curve") -> None:
    fig, ax = plt.subplots(figsize=(7, 4.6))
    rows = []
    anchor = {"lightgbm": (0.86, (-110, -28)), "logistic_regression": (0.955, (-150, -36)), "rules": (0.55, (6, 6))}
    for k, (rec, prec) in curves.items():
        ax.plot(rec, prec, color=SERIES[k], linewidth=2)
        at, off = anchor.get(k, (0.5, (6, 6)))
        i = int(np.argmin(np.abs(rec - at)))  # direct label, staggered so labels never collide
        ax.annotate(LABEL[k], (rec[i], prec[i]), xytext=off, textcoords="offset points", color=TEXT, fontsize=9,
                    arrowprops=dict(arrowstyle="-", color=SERIES[k], linewidth=1))
        rows += [{"model": k, "recall": r, "precision": p} for r, p in zip(rec[::max(1, len(rec) // 200)],
                                                                           prec[::max(1, len(prec) // 200)])]
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    _style(ax, "Precision–Recall (dev, 1 phần CV)", "Recall", "Precision")
    _save(fig, name, pd.DataFrame(rows))


def b1_steps(steps: list[int], name: str = "b1_step_caught") -> None:
    s = pd.Series(steps).value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(6, 3.6))
    xs = np.arange(len(s))
    shares = s.values / s.sum()
    ax.bar(xs, shares, width=0.6, color=SERIES["lightgbm"], edgecolor=SURFACE, linewidth=2)
    ax.set_xticks(xs, [str(i) for i in s.index])
    for x, v in zip(xs, shares):
        ax.text(float(x), float(v), f"{v:.0%}", ha="center", va="bottom", color=TEXT, fontsize=9)
    _style(ax, "Task scam (B1): bước đầu tiên bị chặn ≥ HIGH", "Bước trong chuỗi", "Tỷ lệ phiên")
    ax.grid(axis="x", visible=False)
    _save(fig, name, pd.DataFrame({"step": s.index, "sessions": s.values}))


def _pr_data():
    """Fold 0 of the dev CV: LightGBM vs rules vs LR on the same users."""
    from app.features import FEATURE_NAMES
    from app.rules import rule_score
    from eval.compare import candidates
    from eval.harness import _freeze_holdout, _inner_split, fit, score_rows
    from train.train import build_dataset, featurize, sample_weights
    df = build_dataset()
    X = featurize(df)
    hold = _freeze_holdout(df)
    pool = ~df.user_id.isin(hold).values
    users = np.array(sorted(df[pool].user_id.unique()))
    np.random.default_rng(42).shuffle(users)
    ev = pool & df.user_id.isin(set(users[0::3])).values
    inner = np.flatnonzero(pool & ~ev)
    itr, iva = _inner_split(df.iloc[inner], 43)
    tr, va = inner[itr], inner[iva]
    y = df.scenario.isin(["A1", "A2", "A3", "A4", "B1", "B2", "B3", "B4", "X1"]).values[ev]
    m = fit(df.iloc[tr], df.iloc[va], X[tr], X[va])
    scored = score_rows(m, X[ev], df[ev])
    lr = candidates()["logistic_regression"]().fit(X[tr], df.label.values[tr], sample_weights(df.iloc[tr]))
    raw = {"lightgbm": scored.score.values + 1e-3 * scored.raw.values,
           "rules": np.array([rule_score(dict(zip(FEATURE_NAMES, x)))[0] for x in X[ev]], float),
           "logistic_regression": lr.raw(X[ev])}
    curves = {}
    for k, v in raw.items():
        p, r, _ = precision_recall_curve(y, v)
        curves[k] = (r, p)
    b1 = scored[scored.scenario == "B1"].sort_values(["session_id", "step"])
    steps = [int(g.step.values[np.argmax(g.level.isin(["HIGH", "CRITICAL"]).values)])
             for _, g in b1.groupby("session_id") if g.level.isin(["HIGH", "CRITICAL"]).any()]
    return curves, steps


def main() -> None:
    reports = ROOT / "reports"
    sc = json.loads((reports / ("scorecard_holdout.json" if (reports / "scorecard_holdout.json").exists()
                                else "scorecard_dev.json")).read_text())
    hbar(sc["recall_by_scenario"], "Recall theo kịch bản lừa đảo (≥ HIGH)", "recall_by_scenario", "Tỷ lệ phiên bị chặn",
         ref=0.9, ref_label="mục tiêu A1 90%")
    abl = json.loads((reports / "ablation.json").read_text()) if (reports / "ablation.json").exists() else None
    if abl:
        hbar({k: v["delta_primary"] for k, v in abl.items() if k != "baseline"},
             "Bỏ từng họ đặc trưng: thay đổi điểm tổng (primary)", "ablation", "Δ primary", fmt="{:+.3f}", ref=0.0)
    comp = json.loads((reports / "model_comparison.json").read_text()) if (reports / "model_comparison.json").exists() else None
    if comp:
        hbar({LABEL.get(k, k): v["pr_auc"] for k, v in comp.items()}, "So sánh mô hình: PR-AUC (dev)", "models_pr_auc",
             "PR-AUC", fmt="{:.3f}")
        hbar({LABEL.get(k, k): v["fpr_hard_negatives_mean"] for k, v in comp.items()},
             "So sánh mô hình: báo nhầm ca dễ nhầm (thấp là tốt)", "models_fpr_hard_negatives", "FPR ≥ HIGH", fmt="{:.1%}")
    curves, steps = _pr_data()
    pr_curves(curves)
    b1_steps(steps)


if __name__ == "__main__":
    main()
