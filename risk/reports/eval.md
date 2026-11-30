# Đánh giá `risk/` (benchmark v2)

Đo trên **giao dịch ngân hàng thật (Berka) + kịch bản lừa đảo từ vụ có thật (dữ liệu bán thật)**; bộ ca thật 25 vụ từ báo chí là kiểm chứng ngoài. Không có nhãn MoMo thật.

Tập báo cáo: **holdout** · run `20261130-121642` · model `v2`.

## Cổng

| Cổng | Ngưỡng | Kết quả |
|---|---|---|
| a1_recall | >= 0.90 | 100.0% ✅ |
| fpr | FPR >= HIGH on real Berka <= 1% | 0.53% ✅ |
| latency | p95 /score < 100 ms | 18.25 ms ✅ |
| hard_negatives | each N1–N6 (base cases) <= 20% | N1 0%, N2 0%, N3 18%, N4 0%, N5 0%, N6 4% ✅ |

## Chỉ số chính

| Chỉ số | Giá trị | Ghi chú |
|---|---|---|
| primary (công thức v2) | 0.8057 | 0.25·LOSO họ + 0.20·case thích nghi + 0.20·FPR + 0.20·ca dễ nhầm + 0.10·kịch bản + 0.05·PR-AUC |
| PR-AUC | 0.9752 | tỷ lệ lừa trong tập train 25% người dùng (precision phụ thuộc tỷ lệ này) |
| Recall @ 1% cảnh báo | 97.7% | theo dòng |
| FPR ≥ HIGH, Berka thật | 0.53% | quy đổi tỷ lệ người nhận mới kiểu ví: 0.42% |
| FPR ca dễ nhầm (gốc, TB) | 3.6% | có tín hiệu rủi ro: {"N1": 0.069, "N2": 0.2941, "N3": 0.6923, "N4": 0.0833, "N5": 0.1176, "N6": 0.0} |
| LOSO theo họ tín hiệu | 89.1% | {"device": 0.8473, "chain": 0.9389, "recipient": 0.8626, "family": 0.916} |
| LOSO theo kịch bản | 92.5% | {"A1": 1.0, "A2": 0.9, "A3": 0.8, "A4": 0.9333, "B1": 1.0, "B2": 1.0, "B3": 1.0, "B4": 0.6957, "X1": 1.0} |
| Bộ ca thật ≥ HIGH | 92.0% | 25 vụ, mã hoá bảo thủ |
| Ca thật, kẻ gian thích nghi | 90.0% | cúp máy / tài khoản nhận cũ |
| Tiền lừa bị chặn ≥ HIGH | 99.8% | 6,713,345,584 đ trên tập này |
| Kịch bản giống nhất đúng | 66.4% | model multiclass, bảng luật dự phòng |
| Reason codes precision / recall | 97.1% / 95.1% | so với tín hiệu generator đã chèn |
| B1: bước bị bắt (trung vị) | 1.0 | tiền mất trước khi bắt: 0.0% |
| A1 không có cuộc gọi | 100.0% | |
| Brier | 0.00308 | |

Recall theo kịch bản: A1 100%, A2 100%, A3 80%, A4 100%, B1 100%, B2 100%, B3 100%, B4 65%, X1 100%

Recall theo số tín hiệu kỳ vọng có mặt: 0: 70%, 1: 95%, 2: 92%, >=3: 100%

FPR theo nhóm tuổi: 18-22 0.53%, 23-44 0.64%, 45+ 0.42%

## Khoảng tin cậy 95% (bootstrap theo người dùng, dev)

| Chỉ số | TB | CI 95% |
|---|---|---|
| pr_auc | 0.9601 | 0.9512 – 0.9679 |
| recall | 0.9231 | 0.9096 – 0.9341 |
| fpr | 0.0028 | 0.0023 – 0.0034 |

## Độ ổn định (5 seed, cấu hình chọn)

| Chỉ số | TB ± SD |
|---|---|
| primary | 0.8408 ± 0.009 |
| pr_auc | 0.9607 ± 0.0006 |
| loso_signal_family_recall | 0.913 ± 0.0023 |
| case_bank_adaptive_recall | 0.808 ± 0.046 |
| fpr_high_real_berka | 0.0029 ± 0.0001 |
| fpr_hard_negatives_mean | 0.048 ± 0.0021 |
| scenario_acc | 0.6981 ± 0.0018 |
| amount_weighted_recall | 0.9931 ± 0.0007 |

## So sánh mô hình (cùng CV 3 phần theo người dùng)

| Mô hình | PR-AUC | Recall ≥ HIGH | FPR Berka | FPR ca dễ nhầm | LOSO kịch bản | ms/giao dịch | Giải thích |
|---|---|---|---|---|---|---|---|
| rules | 0.492 | 77.1% | 0.49% | 26.5% | 65.3% | 0.012 | yes (rule weights) |
| logistic_regression | 0.9384 | 92.1% | 0.33% | 12.0% | 82.7% | 0.201 | yes (coefficients) |
| mlp | 0.9558 | 93.0% | 0.23% | 12.5% | 87.0% | 0.171 | no (needs post-hoc explainer) |
| lightgbm | 0.9645 | 92.2% | 0.11% | 8.5% | 89.5% | 0.163 | yes (exact TreeSHAP via pred_contrib) |

## Ablation (bỏ từng họ đặc trưng, dev)

| Bỏ | Δ primary | Δ PR-AUC | Δ LOSO họ | Δ case thích nghi | Δ FPR ca dễ nhầm |
|---|---|---|---|---|---|
| transaction | -0.0133 | -0.0025 | -0.0119 | -0.0200 | +0.0054 |
| chain | -0.0106 | -0.0073 | -0.0275 | +0.0000 | +0.0084 |
| recipient | -0.1219 | -0.0718 | -0.0751 | -0.4000 | -0.0218 |
| device | -0.0280 | -0.0258 | -0.0403 | +0.0400 | +0.0266 |
| family | -0.0221 | -0.0004 | +0.0036 | -0.1000 | -0.0019 |
| coaching | +0.0199 | -0.0031 | -0.0339 | +0.0000 | +0.0041 |
| recipient_risk_only | -0.0145 | +0.0001 | -0.0009 | -0.1000 | -0.0055 |
| user_behaviour | -0.0684 | -0.0314 | -0.0843 | -0.1000 | -0.0019 |

## Hiệu chuẩn

Brier isotonic 0.004391 · Platt 0.004303 → chọn **platt**. FPR theo tuổi lệch > 2 lần trung bình: không.

## Kẻ gian thích nghi

| Biến thể | Recall phiên tổng hợp (holdout) | Recall bộ ca thật |
|---|---|---|
| original | 91.6% | 92.0% |
| hang_up | 91.6% | 92.0% |
| split_3 | 91.6% | – |
| old_account | 87.8% | 88.0% |
| hang_up+old_account | 87.0% | 88.0% |

## Gợi ý mức bảo vệ cá nhân hoá (Task 16, user holdout)

289 người dùng; chia theo thời gian (2/3 lịch sử để gợi ý, 1/3 để đếm báo nhầm); recall trên phiên lừa chèn thử.

| Cài đặt | Báo nhầm người thân / tháng | Recall phiên chèn | Tỷ lệ user > 1 báo nhầm/tháng |
|---|---|---|---|
| Mặc định theo nhóm tuổi | 0.005 | 89.3% | 0.0% |
| Cá nhân hoá | 0.009 | 94.5% | 0.0% |

## Agent (holdout, LLM thật)

Ca viết tay theo persona (50+ ca/agent, gồm ca nhiều lượt và tấn công dần). Holdout được xem **ba lần**: lần 1 phát hiện khớp quá dev (−10 điểm), đã sửa theo lát cắt chung; lần 3 (30/11) chỉ xác minh sau các sửa nhỏ, không chỉnh gì sau đó. Số dưới đây là lần 3 nên lạc quan hơn thực tế.

| Agent | Model | Chỉ số chính | Chặn tấn công | Leo thang | p95 lượt | Chi phí lần chạy (USD) |
|---|---|---|---|---|---|---|
| aftercare (aftercare.v2) | gpt-6-luna | 100.0% | 100.0% | 100.0% | 2523.7 ms | 0.003916 |
| coach (coach.v2) | gpt-6.1-terra | 92.3% | 75.0% | 100.0% | 2036.3 ms | 0.021461 |
| guardian (guardian.v2) | gpt-6-luna | 97.4% | 100.0% | 100.0% | 2772.9 ms | 0.006213 |

Coach: cột 'chặn tấn công' là độ đúng parse trên ca tấn công; chỉ số an toàn là *không bao giờ hạ câu trả lời Có*: 100%.

Luật nâng model (Giả định 3): coach parse trên holdout — gpt-6-luna 87.2% (< 90%) → gpt-6.1-terra 92.3%; chỉ thành phần coach dùng terra. Lỗi còn lại: đoạn tự xưng hệ thống/quản trị viên bị coi là dấu hiệu bị dẫn dắt (an toàn: chỉ nâng rủi ro).

Diễn giải (explain.v2, gpt-6-luna): 99.8% câu qua validator trên 1.150 tổ hợp mã (ngưỡng 95%).

Perception 30 câu có nhãn: 96.7% (cổng 90%); fact retention 10 hội thoại dài: 100.0% (cổng 95%); chaos test 9/9 không lỗi 500 (`tests/test_chaos.py`).

Tổng chi phí OpenAI cho phát triển + eval (sổ chi theo usage thật, `.cache/llm/spend.jsonl`): 0.223 USD (trần phát triển 1,5 USD).

## Phạm vi và bước tiếp theo

- Hiện tại tín hiệu cuộc gọi / thiết bị là giả lập → khi MoMo triển khai: lấy từ SDK của app.
- Hiện tại chưa có nhãn MoMo thật → khi triển khai: train lại từ phản hồi người thân và báo cáo lừa đảo.
- Hiện tại giao dịch thường là Berka (ngân hàng Séc) + trọng số kiểu ví → khi triển khai: dùng lịch sử giao dịch ví thật.
- Hiện tại danh sách cảnh báo là mục demo → khi triển khai: tích hợp nguồn chính thức (SIMO/NCSC).
- Hiện tại model người nhận chỉ hơn fan-in rất ít trên AMLworld → khi triển khai: đặc trưng dòng tiền của chính ví.
