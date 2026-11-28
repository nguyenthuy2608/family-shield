# 0004 – LLM không quyết định rủi ro

Ngày 28–29/11/2026 · Trạng thái: chấp nhận

**Bối cảnh.** Phản mục tiêu của spec: "LLM tự quyết rủi ro hoặc bịa lý do". Giám khảo có thể dùng demo khi hết quota.

**Quyết định.** Mức rủi ro chỉ do model + sàn luật quyết định. LLM chỉ làm ba việc:
1. viết lại template lời giải thích đã duyệt (có validator, cache sẵn 1.150 tổ hợp);
2. đọc câu trả lời hỏi lại, kết quả chỉ được OR với nút bấm, không bao giờ làm giảm;
3. trả lời người thân bằng tool chỉ đọc, mọi khẳng định phải trích id có trong kết quả tool.

Lỗi, hết quota hay JSON sai đều rơi về template, và mọi phản hồi ghi `llm_mode: live|template|cap_reached`.

**Hệ quả.** Demo vẫn chạy đầy đủ khi không có key. Chi phí LLM nhỏ (gpt-6-luna, `reasoning_effort=none`, cache). Agent có eval riêng: 50+ ca mỗi agent, chaos test, perception, fact retention.
