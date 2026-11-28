# 0003 – `risk/` không lưu trạng thái; ngữ cảnh agent ký HMAC

Ngày 29/11/2026 · Trạng thái: chấp nhận

**Bối cảnh.** Agent trợ lý người thân / sau khi chuyển cần dữ liệu ca nhưng chỉ được thấy phần người được bảo vệ đã đồng ý. Prompt injection không được phép mở rộng phạm vi dữ liệu.

**Quyết định.** `api/` xác thực, kiểm tra quyền theo ca và đồng ý, lọc dữ liệu, rồi ký `ctx` bằng `HMAC-SHA256(AGENT_CONTEXT_SECRET, canonical_json(ctx))` với hạn 15 phút. `risk/` không đọc DB và không lưu chat; tool chỉ đọc từ `ctx` đã ký. Sai chữ ký, hết hạn hoặc thiếu secret thì trả 401 (fail closed). Lịch sử hội thoại do `api/` gửi, tối đa 6 lượt, phần cũ được tóm tắt.

**Hệ quả.** Một khoá chung phải được quản lý ở cả hai dịch vụ. Agent không bao giờ thấy trường chưa được đồng ý (có test). Mỗi lượt cần ký lại `ctx` (kèm `ctx_version`) để phản ánh trạng thái mới.
