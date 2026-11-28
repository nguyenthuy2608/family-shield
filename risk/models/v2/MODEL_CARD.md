# Model card – Family Shield `risk/` v2

**Việc của model:** ước lượng xác suất một lệnh chuyển tiền P2P là lừa đảo chuyển tiền tự nguyện (APP fraud), quy ra điểm 0–100 và 4 mức LOW / MEDIUM / HIGH / CRITICAL. Model không chặn tiền; hành động theo mức do `api/` quyết định, người dùng luôn là người quyết định cuối cùng.

## Thành phần
| File | Nội dung |
|---|---|
| `model.txt` | LightGBM nhị phân, 33 đặc trưng, ràng buộc đơn điệu (`features.json`) |
| `thresholds.json` | Ngưỡng trên điểm thô: MEDIUM = 3%, HIGH = 0,5%, CRITICAL = 0,2% giao dịch thường (phân vị có trọng số kiểu ví); nội suy tuyến tính từng đoạn vào 30/60/80 |
| `calibration.json` | Isotonic trên validation → $p_t$ (chỉ để báo Brier / reliability) |
| `scenario_model.txt`, `scenario.json` | LightGBM multiclass 9 kịch bản cho `likely_scenario` (≥ 0,5 high, 0,3–0,5 medium); bảng luật làm dự phòng |
| `metrics.json` | Kết quả holdout + độ trễ + CI + so sánh mô hình (sinh bởi `eval/run_eval.py`) |
| `../recipient_v1/` | LightGBM rủi ro tài khoản nhận (AMLworld), đầu ra là đặc trưng `recipient_risk` |

Sàn luật (`app/reasons.py: apply_floors`): người nhận trong danh sách cảnh báo → ≥ 80; hỏi lại "Có người hướng dẫn" hoặc "bị dặn giữ bí mật" + ≥ 1 dấu hiệu khác có điều kiện đúng → ≥ 80; ≥ 3 báo cáo → ≥ 60; tài khoản < 7 ngày và ≥ 5 người gửi/24h → ≥ 80. Lý do: TreeSHAP chính xác (`pred_contrib`), gộp thành ≤ 3 mã; một mã chỉ được nêu khi điều kiện thật đúng và mang ≥ 10% đóng góp dương.

## Dữ liệu
Bán thật: giao dịch thường là giao dịch ngân hàng thật Berka (68.769 lệnh, 3.545 tài khoản). Phiên lừa theo 9 kịch bản Việt Nam được chèn vào dòng thời gian thật; tài khoản nhận lấy mẫu từ IBM AMLworld. Berka được bù để giống ví P2P (trọng số, nhiễu). Toàn bộ giả định: `risk/data/DATA_CARD.md`. Chia theo người dùng; holdout 15% người dùng, chỉ chạy một lần.

## Đặc trưng (ràng buộc: ↑ tăng không làm giảm điểm, ↓ ngược lại)
Giao dịch (tỷ lệ số dư ↑, số tiền ↑, số tiền so trung vị ↑, người nhận mới ↑, giờ) · chuỗi 24h với cùng người nhận (độ dài ↑, tăng trưởng ↑, tổng/số dư ↑, tiền vào trước đó, nhiều lệnh 10 phút ↑, nạp rồi chuyển ↑) · người nhận (tuổi ↓, số người gửi ↑, số báo cáo ↑, danh sách cảnh báo ↑, tổ chức đã đăng ký ↓, rủi ro AMLworld ↑) · thiết bị giả lập (đang gọi ↑, điều khiển từ xa ↑, dán STK, thiết bị mới ↑) · gia đình ↑ · hỏi lại ↑ · từ khoá nội dung ↑ · hành vi so với lịch sử của chính người dùng (so p90 ↑, so max ↑, ngoài giờ quen ↑, ngủ đông rồi chuyển lớn ↑, tốc độ, tỷ lệ người nhận mới).

## Kết quả holdout (benchmark v2, 29/11/2026)
| Chỉ số | Giá trị |
|---|---|
| Cổng | A1 recall 100% · FPR ≥ HIGH trên Berka thật 0,53% · ca dễ nhầm gốc ≤ 17,9% mỗi loại · p95 /score < 100 ms → **đạt cả 4** |
| PR-AUC | 0,974 |
| Recall khi bỏ hẳn một họ tín hiệu lúc train (TB) | 89,1% |
| Recall trên kịch bản chưa thấy khi train (LOSO, TB) | 92,5% |
| Bộ 25 vụ thật / biến thể kẻ gian thích nghi | 92% / 90% |
| Tỷ lệ tiền lừa bị chặn ≥ HIGH | 99,8% |
| Reason codes precision / recall (so tín hiệu đã chèn) | 97,1% / 95,1% |
| Kịch bản giống nhất đúng | 64,1% (mục tiêu 70% chưa đạt) |
So sánh luật / Logistic Regression / MLP / LightGBM, ablation, CI bootstrap, độ ổn định 5 seed, hiệu chuẩn: `risk/reports/eval.md`.

## Giới hạn
- Nhãn và phiên lừa là tổng hợp: recall là cận trên; FPR đo trên giao dịch thật nhưng là giao dịch ngân hàng Séc 1993–1998, không phải ví Việt Nam.
- Tín hiệu thiết bị và cuộc gọi là giả lập; trong app thật phải lấy từ SDK.
- Yếu ở kịch bản tín hiệu yếu: B4 (tài khoản người quen bị chiếm) 65%, A3 80%; ca dễ nhầm có thêm tín hiệu rủi ro (mừng cưới lúc 22h, học phí cho tài khoản mới của trường) vẫn bị báo nhầm tới 69%.
- Câu trả lời hỏi lại "Có" nhầm (0,2–0,3% giao dịch thường trong dữ liệu) + một dấu hiệu bất kỳ đều lên CRITICAL: chủ ý ưu tiên an toàn, làm FPR Berka tăng từ 0,25% lên 0.53%.
- `recipient_risk` chỉ hơn fan-in rất ít trên AMLworld.

## Train lại với nhãn thật
1. Thay Berka bằng lịch sử ví (cùng `ScoreRequest`, `api/` tính `user_*` và tổng hợp người nhận).
2. Nhãn từ phản hồi người thân (Lừa đảo / An toàn), báo cáo lừa đảo và tra soát; giữ cờ "đã xác minh".
3. Giữ chia theo người dùng, giữ `monotone_constraints`; chạy `eval/harness.py` (cổng, LOSO, ca thật) trước khi phát hành; ngưỡng đặt lại theo tỷ lệ cảnh báo thật.
