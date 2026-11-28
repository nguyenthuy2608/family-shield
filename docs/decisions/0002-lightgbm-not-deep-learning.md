# 0002 – LightGBM có ràng buộc đơn điệu thay vì deep learning

Ngày 28–29/11/2026 · Trạng thái: chấp nhận

**Bối cảnh.** Dữ liệu dạng bảng, cần p95 < 100 ms, cần giải thích từng quyết định cho người dùng và người thân, cần bảo đảm "tín hiệu rủi ro tăng không làm giảm điểm" và "trả lời Không không làm giảm điểm".

**Quyết định.** Dùng LightGBM nhị phân với `monotone_constraints` cho các đặc trưng có hướng rõ, giải thích bằng TreeSHAP chính xác (`pred_contrib=True`), cộng sàn luật (`max(model, floor)`). Kịch bản giống nhất dùng LightGBM multiclass, bảng luật làm dự phòng. Không dùng model chuỗi riêng: đặc trưng chuỗi 24h đủ cho task scam.

**Hệ quả.** Có property test (Hypothesis) cho tính đơn điệu; reason codes đo được precision/recall. So sánh với luật, Logistic Regression và MLP nằm trong `risk/reports/eval.md`; MLP không giải thích được nếu không thêm explainer hậu kiểm.
