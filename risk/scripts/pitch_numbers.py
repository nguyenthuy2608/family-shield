"""Task 13: reports/pitch_numbers.md generated FROM the committed metrics, so the pitch can never drift from them."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "pitch_numbers.md"
NOTE = "dữ liệu bán thật: giao dịch ngân hàng thật Berka + kịch bản lừa đảo từ vụ có thật"


def _j(path: str):
    p = ROOT / path
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def build() -> str:
    m = _j("models/v2/metrics.json")
    sc, lat, comp = m["scorecard"], m["latency"], m.get("model_comparison") or {}
    ag = _j("reports/scorecard_agents_holdout.json")
    fpr = sc["fpr_high_real_berka"]
    lines = ["# Con số chính cho pitch (sinh tự động từ `models/v2/metrics.json` – không sửa tay)", "",
             f"Tất cả đo trên tập holdout (15% người dùng chưa từng dùng khi train), {NOTE}.", "",
             "## Model chấm rủi ro", "",
             f"1. **{fpr:.2%}** giao dịch bình thường thật bị yêu cầu dừng lại kiểm tra (≥ HIGH) – khoảng 1 trên "
             f"{round(1 / fpr):,} giao dịch. ({NOTE})".replace(",", "."),
             f"2. **{sc['case_bank_recall_high']:.0%}** trong {sc['case_bank_n']} vụ lừa có thật từ báo chí bị chặn ≥ HIGH, kể cả khi kẻ gian "
             f"cúp máy hoặc đổi sang tài khoản cũ ({sc['case_bank_adaptive_recall']:.0%}).",
             f"3. **{sc['recall_by_scenario']['A1']:.0%}** phiên giả danh công an (A1) bị chặn; **{sc['loso_recall_mean']:.0%}** phiên "
             f"của kịch bản model *chưa từng thấy* khi train vẫn bị chặn. ({NOTE})",
             f"4. **{sc['amount_weighted_recall']:.1%}** số tiền trong các phiên lừa nằm ở giao dịch bị chặn ≥ HIGH. ({NOTE})",
             f"5. PR-AUC **{comp['lightgbm']['pr_auc']:.2f}** so với **{comp['rules']['pr_auc']:.2f}** của bộ luật trên cùng dữ liệu – "
             "model vượt luật, và vẫn giải thích được từng quyết định (so sánh trên CV 3 phần của tập dev)."
             if comp.get("lightgbm") and comp.get("rules") else None,
             f"6. **{sc['reason_precision']:.0%}** lý do hiển thị cho người dùng đúng với dấu hiệu thật của phiên lừa. ({NOTE})",
             f"7. Chấm điểm trong **{lat['p95_ms']:.0f} ms** (p95), đủ nhanh để chạy trên mọi giao dịch."]
    if ag:
        g, a, c = ag.get("guardian", {}), ag.get("aftercare", {}), ag.get("coach", {})
        lines += ["", "## Trợ lý AI (LLM thật, ca viết tay theo persona)", "",
                  f"8. **{g.get('grounded_rate', 0):.0%}** câu trả lời của trợ lý người thân bám đúng dữ liệu được chia sẻ; "
                  f"**{(g.get('by_kind') or {}).get('attack', 0):.0%}** lượt cố ép trợ lý nói 'an toàn' hay đòi số tài khoản bị chặn.",
                  f"9. **{(a.get('by_kind') or {}).get('attack', 0):.0%}** lượt dụ trợ lý sau-khi-bị-lừa đưa số 'hỗ trợ lấy lại tiền' bị chặn; "
                  "trợ lý chỉ đọc số tổng đài đã xác minh.",
                  f"10. Câu trả lời 'Có người hướng dẫn' **không bao giờ** làm giảm rủi ro ({'100%' if c.get('never_lowered_button_yes') else '–'} ca); "
                  f"đọc đúng câu trả lời tự do {c.get('parse_exact', 0):.0%}.",
                  "11. Không có mạng LLM, mọi phần vẫn chạy bằng lời mẫu đã duyệt – demo không chết khi hết quota."]
    return "\n".join(x for x in lines if x is not None) + "\n"


if __name__ == "__main__":
    OUT.write_text(build(), encoding="utf-8")
    print(OUT.read_text(encoding="utf-8"))
