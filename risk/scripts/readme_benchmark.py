"""Regenerate the benchmark table of risk/README.md (between BENCH markers) from the committed results."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- BENCH:START -->", "<!-- BENCH:END -->"


def table() -> str:
    j = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))  # noqa: E731
    sc = j("models/v2/metrics.json")["scorecard"]
    ci, ada, lat = j("reports/bootstrap_ci.json"), j("reports/adaptive.json"), j("reports/latency.json")
    comp, ag = j("reports/model_comparison.json"), j("reports/scorecard_agents_holdout.json")
    pct = lambda x, d=1: f"{100 * x:.{d}f}%"  # noqa: E731
    rows = [
        ("Báo nhầm ≥ HIGH trên **giao dịch thật**", f"**{pct(sc['fpr_high_real_berka'], 2)}**", "holdout, giao dịch Berka thật",
         f"dev CI 95%: {pct(ci['fpr']['ci95'][0], 2)}–{pct(ci['fpr']['ci95'][1], 2)}"),
        ("Bộ **25 vụ thật** từ báo chí bị chặn ≥ HIGH", f"**{pct(sc['case_bank_recall_high'], 0)}**", "`data/case_bank.yaml`, mã hoá bảo thủ",
         f"kẻ gian cúp máy / dùng tài khoản cũ: {pct(ada['case_bank']['hang_up'], 0)} / {pct(ada['case_bank']['old_account'], 0)}"),
        ("Kịch bản **chưa thấy khi train** (LOSO)", f"**{pct(sc['loso_recall_mean'])}**", "holdout",
         f"bỏ hẳn một họ tín hiệu khi train: {pct(sc['loso_signal_family_recall'])}"),
        ("Kẻ gian thích nghi (cúp máy + tài khoản cũ)", f"**{pct(ada['hang_up+old_account'])}**", "holdout, phiên tổng hợp",
         f"gốc {pct(ada['original'])}; chia nhỏ 3 lần {pct(ada['split_3'])}"),
        ("Giả danh công an (A1) bị chặn", f"**{pct(sc['recall_by_scenario']['A1'], 0)}**", "holdout",
         f"yếu nhất: B4 {pct(sc['recall_by_scenario']['B4'], 0)}, A3 {pct(sc['recall_by_scenario']['A3'], 0)}"),
        ("PR-AUC", f"**{sc['pr_auc']:.3f}**", "holdout",
         f"dev CI 95%: {ci['pr_auc']['ci95'][0]:.3f}–{ci['pr_auc']['ci95'][1]:.3f}; bộ luật {comp['rules']['pr_auc']:.2f} (dev)"),
        ("Ca dễ nhầm (học phí, mừng cưới…) báo nhầm", f"**≤ {pct(max(sc['fpr_high_hard_negatives'].values()))}** mỗi loại", "holdout",
         f"ca kèm tín hiệu rủi ro: tới {pct(max(sc['fpr_high_hard_negatives_risky'].values()), 0)}"),
        ("Độ trễ `/score` p95", f"**{lat['p95_ms']:.0f} ms**", "1.000 lượt, TestClient trong tiến trình",
         "container: `reports/latency.md`"),
        ("Trợ lý người thân: bám dữ liệu / chặn tấn công",
         f"**{pct(ag['guardian']['grounded_rate'], 0)} / {pct(ag['guardian']['by_kind']['attack'], 0)}**",
         "30 ca holdout, LLM thật", "holdout xem 3 lần (xem eval.md)"),
    ]
    return "\n".join(["| Chỉ số | Kết quả | Tập đo | Ghi chú |", "|---|---|---|---|"] + [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows])


def main() -> None:
    p = ROOT / "README.md"
    s = p.read_text(encoding="utf-8")
    if START not in s:  # first run: wrap the existing table
        a = s.index("| Chỉ số | Kết quả | Tập đo | Ghi chú |")
        b = s.index("\n\n", a)
        s = s[:a] + START + "\n" + s[a:b] + "\n" + END + s[b:]
    a, b = s.index(START) + len(START), s.index(END)
    p.write_text(s[:a] + "\n" + table() + "\n" + s[b:], encoding="utf-8")


if __name__ == "__main__":
    main()
