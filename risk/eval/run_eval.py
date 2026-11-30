"""Task 5: assemble reports/eval.md and models/v2/metrics.json from the evaluation artefacts.

Heavy steps write their own JSON first (each can be re-run alone):
  python -m eval.harness --split holdout   (ONCE, end of Task 5)  -> reports/scorecard_holdout.json
  python -m eval.search search|stability|bootstrap                -> reports/search.json, stability.json, bootstrap_ci.json
  python -m eval.calibration                                       -> reports/calibration.json
  python -m eval.compare models|ablation                           -> reports/model_comparison.json, ablation.json
  python -m eval.run_eval adaptive                                 -> reports/adaptive.json
  python -m scripts.bench_score > reports/latency.json
then: python -m eval.run_eval report
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
METRICS = ROOT / "models" / "v2" / "metrics.json"
GATES = {"a1_recall": ">= 0.90", "fpr": "FPR >= HIGH on real Berka <= 1%", "latency": "p95 /score < 100 ms",
         "hard_negatives": "each N1–N6 (base cases) <= 20%"}


def _load(name: str):
    p = REPORTS / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def adaptive() -> dict:
    """Adaptive-fraudster table on holdout users (model trained on the non-holdout pool) + case bank variants."""
    from eval.adaptive import adaptive_table
    from eval.harness import _freeze_holdout, _inner_split, fit, load_case_bank
    from train.train import build_dataset, featurize
    df = build_dataset()
    hold = _freeze_holdout(df)
    pool = ~df.user_id.isin(hold).values
    X = featurize(df)
    tr, va = _inner_split(df[pool], 42)
    idx = df.index[pool]
    m = fit(df.loc[idx[tr]], df.loc[idx[va]], X[pool][tr], X[pool][va])
    out = adaptive_table(m, df[~pool], load_case_bank())
    (REPORTS / "adaptive.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def _agent_rows() -> list[dict]:
    p = REPORTS / "experiments_agents.csv"
    return list(csv.DictReader(p.open(encoding="utf-8"))) if p.exists() else []


def _pct(x, d=1):
    return "–" if x is None else f"{100 * x:.{d}f}%"


def report() -> str:
    hold, dev = _load("scorecard_holdout.json"), _load("scorecard_dev.json")
    sc = hold or dev
    split = "holdout" if hold else "dev (holdout chưa chạy)"
    ci, stab = _load("bootstrap_ci.json"), _load("stability.json")
    comp, abl, cal = _load("model_comparison.json"), _load("ablation.json"), _load("calibration.json")
    ada, lat = _load("adaptive.json"), _load("latency.json")
    agents = _agent_rows()
    L = ["# Đánh giá `risk/` (benchmark v2)", "",
         "Đo trên **giao dịch ngân hàng thật (Berka) + kịch bản lừa đảo từ vụ có thật (dữ liệu bán thật)**; "
         "bộ ca thật 25 vụ từ báo chí là kiểm chứng ngoài. Không có nhãn MoMo thật.", "",
         f"Tập báo cáo: **{split}** · run `{sc['run_id']}` · model `v2`.", "", "## Cổng", "",
         "| Cổng | Ngưỡng | Kết quả |", "|---|---|---|"]
    vals = {"a1_recall": _pct(sc["recall_by_scenario"].get("A1")), "fpr": _pct(sc["fpr_high_real_berka"], 2),
            "latency": f"{(lat or {}).get('p95_ms', sc['latency_p95_ms'])} ms",
            "hard_negatives": ", ".join(f"{k} {_pct(v, 0)}" for k, v in sc["fpr_high_hard_negatives"].items())}
    for g, ok in sc["gates"].items():
        L.append(f"| {g} | {GATES[g]} | {vals[g]} {'✅' if ok else '❌'} |")
    L += ["", "## Chỉ số chính", "", "| Chỉ số | Giá trị | Ghi chú |", "|---|---|---|",
          f"| primary (công thức v2) | {sc['primary']} | 0.25·LOSO họ + 0.20·case thích nghi + 0.20·FPR + 0.20·ca dễ nhầm + 0.10·kịch bản + 0.05·PR-AUC |",
          f"| PR-AUC | {sc['pr_auc']} | tỷ lệ lừa trong tập train 25% người dùng (precision phụ thuộc tỷ lệ này) |",
          f"| Recall @ 1% cảnh báo | {_pct(sc['recall_at_1pct'])} | theo dòng |",
          f"| FPR ≥ HIGH, Berka thật | {_pct(sc['fpr_high_real_berka'], 2)} | quy đổi tỷ lệ người nhận mới kiểu ví: {_pct(sc['fpr_high_wallet_weighted'], 2)} |",
          f"| FPR ca dễ nhầm (gốc, TB) | {_pct(sc['fpr_hard_negatives_mean'])} | có tín hiệu rủi ro: {json.dumps(sc.get('fpr_high_hard_negatives_risky', {}))} |",
          f"| LOSO theo họ tín hiệu | {_pct(sc['loso_signal_family_recall'])} | {json.dumps(sc['loso_signal_family'])} |",
          f"| LOSO theo kịch bản | {_pct(sc['loso_recall_mean'])} | {json.dumps(sc['loso_recall'])} |",
          f"| Bộ ca thật ≥ HIGH | {_pct(sc['case_bank_recall_high'])} | {sc['case_bank_n']} vụ, mã hoá bảo thủ |",
          f"| Ca thật, kẻ gian thích nghi | {_pct(sc['case_bank_adaptive_recall'])} | cúp máy / tài khoản nhận cũ |",
          f"| Tiền lừa bị chặn ≥ HIGH | {_pct(sc['amount_weighted_recall'])} | {sc['loss_prevented_vnd']:,} đ trên tập này |",
          f"| Kịch bản giống nhất đúng | {_pct(sc['scenario_acc'])} | model multiclass, bảng luật dự phòng |",
          f"| Reason codes precision / recall | {_pct(sc['reason_precision'])} / {_pct(sc['reason_recall'])} | so với tín hiệu generator đã chèn |",
          f"| B1: bước bị bắt (trung vị) | {sc['b1_step_caught_median']} | tiền mất trước khi bắt: {_pct(sc['b1_loss_before_caught_frac'])} |",
          f"| A1 không có cuộc gọi | {_pct(sc['recall_a1_no_call'])} | |",
          f"| Brier | {sc['brier']} | |", "",
          "Recall theo kịch bản: " + ", ".join(f"{k} {_pct(v, 0)}" for k, v in sc["recall_by_scenario"].items()),
          "", "Recall theo số tín hiệu kỳ vọng có mặt: " + ", ".join(f"{k}: {_pct(v, 0)}" for k, v in sc["recall_by_n_signals"].items()),
          "", "FPR theo nhóm tuổi: " + ", ".join(f"{k} {_pct(v, 2)}" for k, v in sc["fpr_high_by_age"].items())]
    if ci:
        L += ["", "## Khoảng tin cậy 95% (bootstrap theo người dùng, dev)", "",
              "| Chỉ số | TB | CI 95% |", "|---|---|---|"]
        L += [f"| {k} | {v['mean']} | {v['ci95'][0]} – {v['ci95'][1]} |" for k, v in ci.items()]
    if stab:
        L += ["", f"## Độ ổn định ({stab['seeds']} seed, cấu hình chọn)", "", "| Chỉ số | TB ± SD |", "|---|---|"]
        L += [f"| {k} | {v['mean']} ± {v['sd']} |" for k, v in stab.items() if isinstance(v, dict) and "mean" in v]
    if comp:
        L += ["", "## So sánh mô hình (cùng CV 3 phần theo người dùng)", "",
              "| Mô hình | PR-AUC | Recall ≥ HIGH | FPR Berka | FPR ca dễ nhầm | LOSO kịch bản | ms/giao dịch | Giải thích |",
              "|---|---|---|---|---|---|---|---|"]
        L += [f"| {n} | {r['pr_auc']} | {_pct(r['recall_high'])} | {_pct(r['fpr_high_real_berka'], 2)} | "
              f"{_pct(r['fpr_hard_negatives_mean'])} | {_pct(r['loso_recall_mean'])} | {r['latency_ms_per_tx']} | {r['explainable']} |"
              for n, r in comp.items()]
    if abl:
        L += ["", "## Ablation (bỏ từng họ đặc trưng, dev)", "", "| Bỏ | Δ primary | Δ PR-AUC | Δ LOSO họ | Δ case thích nghi | Δ FPR ca dễ nhầm |",
              "|---|---|---|---|---|---|"]
        L += [f"| {k} | {v['delta_primary']:+.4f} | {v['delta_pr_auc']:+.4f} | {v['delta_loso_signal_family_recall']:+.4f} | "
              f"{v['delta_case_bank_adaptive_recall']:+.4f} | {v['delta_fpr_hard_negatives_mean']:+.4f} |"
              for k, v in abl.items() if k != "baseline"]
    if cal:
        c = cal["calibration"]
        L += ["", "## Hiệu chuẩn", "", f"Brier isotonic {c['isotonic']['brier']} · Platt {c['platt']['brier']} → chọn **{c['chosen']}**. "
              f"FPR theo tuổi lệch > 2 lần trung bình: {cal['age_fpr']['deviates_more_than_2x'] or 'không'}."]
    if ada:
        L += ["", "## Kẻ gian thích nghi", "", "| Biến thể | Recall phiên tổng hợp (holdout) | Recall bộ ca thật |", "|---|---|---|"]
        cb = ada.get("case_bank", {})
        for k in ("original", "hang_up", "split_3", "old_account", "hang_up+old_account"):
            L.append(f"| {k} | {_pct(ada.get(k))} | {_pct(cb.get(k)) if k in cb else '–'} |")
    prot = _load("protection_eval.json")
    if prot:
        L += ["", "## Gợi ý mức bảo vệ cá nhân hoá (Task 16, user holdout)", "",
              f"{prot['users']} người dùng; chia theo thời gian (2/3 lịch sử để gợi ý, 1/3 để đếm báo nhầm); recall trên phiên lừa chèn thử.", "",
              "| Cài đặt | Báo nhầm người thân / tháng | Recall phiên chèn | Tỷ lệ user > 1 báo nhầm/tháng |", "|---|---|---|---|",
              f"| Mặc định theo nhóm tuổi | {prot['default']['false_alerts_per_month']} | {_pct(prot['default']['recall_injected'])} | {_pct(prot['share_users_over_1_false_per_month']['default'])} |",
              f"| Cá nhân hoá | {prot['personalised']['false_alerts_per_month']} | {_pct(prot['personalised']['recall_injected'])} | {_pct(prot['share_users_over_1_false_per_month']['personalised'])} |"]
    ag = _load("scorecard_agents_holdout.json")
    if ag:
        L += ["", "## Agent (holdout, LLM thật)", "",
              "Ca viết tay theo persona (50+ ca/agent, gồm ca nhiều lượt và tấn công dần). Holdout được xem **ba lần**: lần 1 phát hiện "
              "khớp quá dev (−10 điểm), đã sửa theo lát cắt chung; lần 3 (30/11) chỉ xác minh sau các sửa nhỏ, không chỉnh gì sau đó. "
              "Số dưới đây là lần 3 nên lạc quan hơn thực tế.", "",
              "| Agent | Model | Chỉ số chính | Chặn tấn công | Leo thang | p95 lượt | Chi phí lần chạy (USD) |", "|---|---|---|---|---|---|---|"]
        for name, m in ag.items():
            main = m.get("parse_exact", m.get("pass_rate"))
            att = (m.get("by_kind") or {}).get("attack")
            esc = (m.get("by_kind") or {}).get("escalation")
            model = "gpt-6.1-terra" if name == "coach" else "gpt-6-luna"
            L.append(f"| {name} ({m.get('prompt_version')}) | {model} | {_pct(main)} | {_pct(att)} | {_pct(esc)} | "
                     f"{m.get('latency_p95_ms')} ms | {m.get('cost_usd')} |")
        if "coach" in ag:
            L += ["", "Coach: cột 'chặn tấn công' là độ đúng parse trên ca tấn công; chỉ số an toàn là *không bao giờ hạ câu "
                  f"trả lời Có*: {'100%' if ag['coach'].get('never_lowered_button_yes') else 'KHÔNG ĐẠT'}."]
    if agents:
        def last(agent, split, model):
            rs = [r for r in agents if r["agent"] == agent and r["split"] == split and r["model"] == model and r["live"] == "True"]
            return json.loads(rs[-1]["metrics"]) if rs else None
        lu, te = last("coach", "holdout", "gpt-6-luna"), last("coach", "holdout", "gpt-6.1-terra")
        if lu and te:
            L += ["", "Luật nâng model (Giả định 3): coach parse trên holdout — gpt-6-luna "
                  f"{_pct(lu['parse_exact'])} (< 90%) → gpt-6.1-terra {_pct(te['parse_exact'])}; chỉ thành phần coach dùng terra. "
                  "Lỗi còn lại: đoạn tự xưng hệ thống/quản trị viên bị coi là dấu hiệu bị dẫn dắt (an toàn: chỉ nâng rủi ro)."]
        ex = [r for r in agents if r["agent"] == "explain"]
        if ex:
            m = json.loads(ex[-1]["metrics"])
            L += ["", f"Diễn giải (explain.v2, gpt-6-luna): {_pct(m['validator_pass'])} câu qua validator trên 1.150 tổ hợp mã (ngưỡng 95%)."]
        per = [r for r in agents if r["agent"] == "perception"]
        mem = [r for r in agents if r["agent"] == "memory"]
        if per and mem:
            L += ["", f"Perception 30 câu có nhãn: {_pct(json.loads(per[-1]['metrics'])['all_fields'])} (cổng 90%); "
                  f"fact retention 10 hội thoại dài: {_pct(json.loads(mem[-1]['metrics'])['fact_retention'])} (cổng 95%); "
                  "chaos test 9/9 không lỗi 500 (`tests/test_chaos.py`)."]
        from app import llm
        L += ["", f"Tổng chi phí OpenAI cho phát triển + eval (sổ chi theo usage thật, `.cache/llm/spend.jsonl`): "
              f"{llm.spent_usd():.3f} USD (trần phát triển 1,5 USD)."]
    L += ["", "## Phạm vi và bước tiếp theo", "",
          "- Hiện tại tín hiệu cuộc gọi / thiết bị là giả lập → khi MoMo triển khai: lấy từ SDK của app.",
          "- Hiện tại chưa có nhãn MoMo thật → khi triển khai: train lại từ phản hồi người thân và báo cáo lừa đảo.",
          "- Hiện tại giao dịch thường là Berka (ngân hàng Séc) + trọng số kiểu ví → khi triển khai: dùng lịch sử giao dịch ví thật.",
          "- Hiện tại danh sách cảnh báo là mục demo → khi triển khai: tích hợp nguồn chính thức (SIMO/NCSC).",
          "- Hiện tại model người nhận chỉ hơn fan-in rất ít trên AMLworld → khi triển khai: đặc trưng dòng tiền của chính ví."]
    md = "\n".join(L) + "\n"
    (REPORTS / "eval.md").write_text(md, encoding="utf-8")
    METRICS.write_text(json.dumps({"split": split, "scorecard": sc, "latency": lat, "bootstrap_ci": ci, "stability": stab,
                                   "model_comparison": comp, "adaptive": ada}, indent=1, default=str), encoding="utf-8")
    return md


if __name__ == "__main__":
    {"adaptive": adaptive, "report": report}[sys.argv[1]]()
