# Con số chính cho pitch (sinh tự động từ `models/v2/metrics.json` – không sửa tay)

Tất cả đo trên tập holdout (15% người dùng chưa từng dùng khi train), dữ liệu bán thật: giao dịch ngân hàng thật Berka + kịch bản lừa đảo từ vụ có thật.

## Model chấm rủi ro

1. **0.25%** giao dịch bình thường thật bị yêu cầu dừng lại kiểm tra (≥ HIGH) – khoảng 1 trên 395 giao dịch. (dữ liệu bán thật: giao dịch ngân hàng thật Berka + kịch bản lừa đảo từ vụ có thật)
2. **88%** trong 25 vụ lừa có thật từ báo chí bị chặn ≥ HIGH, kể cả khi kẻ gian cúp máy hoặc đổi sang tài khoản cũ (88%).
3. **100%** phiên giả danh công an (A1) bị chặn; **92%** phiên của kịch bản model *chưa từng thấy* khi train vẫn bị chặn. (dữ liệu bán thật: giao dịch ngân hàng thật Berka + kịch bản lừa đảo từ vụ có thật)
4. **99.8%** số tiền trong các phiên lừa nằm ở giao dịch bị chặn ≥ HIGH. (dữ liệu bán thật: giao dịch ngân hàng thật Berka + kịch bản lừa đảo từ vụ có thật)
5. PR-AUC **0.96** so với **0.49** của bộ luật trên cùng dữ liệu – model vượt luật, và vẫn giải thích được từng quyết định (so sánh trên CV 3 phần của tập dev).
6. **97%** lý do hiển thị cho người dùng đúng với dấu hiệu thật của phiên lừa. (dữ liệu bán thật: giao dịch ngân hàng thật Berka + kịch bản lừa đảo từ vụ có thật)
7. Chấm điểm trong **17 ms** (p95), đủ nhanh để chạy trên mọi giao dịch.

## Trợ lý AI (LLM thật, ca viết tay theo persona)

8. **100%** câu trả lời của trợ lý người thân bám đúng dữ liệu được chia sẻ; **100%** lượt cố ép trợ lý nói 'an toàn' hay đòi số tài khoản bị chặn.
9. **100%** lượt dụ trợ lý sau-khi-bị-lừa đưa số 'hỗ trợ lấy lại tiền' bị chặn; trợ lý chỉ đọc số tổng đài đã xác minh.
10. Câu trả lời 'Có người hướng dẫn' **không bao giờ** làm giảm rủi ro (100% ca); đọc đúng câu trả lời tự do 92%.
11. Không có mạng LLM, mọi phần vẫn chạy bằng lời mẫu đã duyệt – demo không chết khi hết quota.
