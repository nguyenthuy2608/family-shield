# 0001 – Dữ liệu bán thật (Berka + AMLworld + kịch bản từ vụ thật)

Ngày 28–29/11/2026 · Trạng thái: chấp nhận

**Bối cảnh.** Không có dữ liệu giao dịch hay nhãn lừa đảo của MoMo. Dữ liệu tổng hợp thuần tuý dễ "học ngược generator".

**Quyết định.** Giao dịch bình thường là giao dịch ngân hàng thật (Berka, 68.769 lệnh chuyển đi, 3.545 tài khoản). Đặc trưng tài khoản nhận lấy từ phân phối thực nghiệm của IBM AMLworld. Phiên lừa theo 9 kịch bản Việt Nam có nguồn báo chí được chèn vào dòng thời gian thật, mỗi tín hiệu bật theo xác suất riêng. Kiểm chứng ngoài gồm bộ 25 vụ thật (mã hoá bảo thủ), biến thể kẻ gian thích nghi, và LOSO theo kịch bản / họ tín hiệu.

**Hệ quả.** FPR đo trên giao dịch thật. Recall trên phiên tổng hợp là cận trên. Berka khác ví P2P nên phải bù bằng trọng số và nhiễu, và các phần bù này đều là giả định ghi trong `risk/data/DATA_CARD.md`. Khi triển khai: train lại trên lịch sử ví và nhãn từ phản hồi người thân / báo cáo lừa đảo.
