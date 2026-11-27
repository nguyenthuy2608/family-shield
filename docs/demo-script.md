# Demo Script

**Nhân vật:** Mẹ (60t, người được bảo vệ) · Con (người thân). Màn `/demo` hiển thị 2 điện thoại cạnh nhau.
**Reset dữ liệu:** `docker compose exec api python seed.py`

| # | Bước | Màn hình | Nói gì |
|---|---|---|---|
| 1 | Mẹ nhận cuộc gọi "công an", chuyển 50tr cho người lạ | Mẹ | Bối cảnh giả danh |
| 2 | Cảnh báo CRITICAL + lý do + giữ 15 phút | Mẹ | AI nhận tín hiệu "đang bị dẫn dắt" |
| 3 | Con nhận thông báo tự động (mẹ đã đồng ý từ trước) | Con | Điểm khác biệt: không cần mẹ chủ động nhờ |
| 4 | Con bấm "Đây là lừa đảo" | Con | |
| 5 | Mẹ thấy phản hồi → huỷ giao dịch | Mẹ | Người dùng vẫn tự quyết |
| 6 | Lịch sử ghi nhận sự kiện | Mẹ | |

**Dự phòng:** video quay sẵn trong `pitch/`.
