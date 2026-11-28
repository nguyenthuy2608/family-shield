# Phân khúc khách hàng MoMo và cơ hội AI

Kiểm tra ngày 25/11/2026. Mục đích: làm nền để chọn đề tài cho MoMo Tech Contest. Số liệu về tỷ lệ từng phân khúc **không được MoMo công bố**; phần "nỗi đau" và "cơ hội AI" là suy luận của đội trừ khi có link.

## Quy mô tổng (nguồn MoMo và báo chí, 2026)

- Hơn **30 triệu người dùng**, hơn **500.000 doanh nghiệp và tiểu thương**, hơn **70 ngân hàng, tổ chức tài chính, bảo hiểm** ([SGGP](https://www.sggp.org.vn/15-nam-momo-chuyen-minh-cung-su-lon-manh-cua-fintech-viet-nam-post825915.html), [Đại biểu Nhân dân](https://daibieunhandan.vn/momo-ky-niem-15-nam-nguoi-khong-lo-fintech-viet-nam-dat-30-trieu-nguoi-dung-cong-nghe-ai-lam-chu-loi-van-hanh-10397472.html)).
- Gen Z được mô tả là nhóm khách hàng chính, nhưng không có tỷ lệ ([ĐH Công Thương TP.HCM](https://ojs.huit.edu.vn/index.php/dai-hoc-cong-thuong/article/view/414)).
- Khoảng 50% nạn nhân lừa đảo trên MoMo là sinh viên dưới 22 tuổi ([vtcnews](https://vtcnews.vn/dung-ai-chong-lai-lua-dao-bang-ai-ar1017693.html)).

## Bản đồ phân khúc

| # | Phân khúc | MoMo đang có gì | Nỗi đau / khoảng trống | Cơ hội AI | Đối thủ trong 16 repo công khai |
|---|---|---|---|---|---|
| 1 | **Gen Z, sinh viên** | Student Pass 18–25 tuổi ([momo.vn/sinh-vien](https://momo.vn/sinh-vien)), ưu đãi theo trường | Nhóm bị lừa nhiều nhất; thu nhập đầu đời, dễ dùng Ví Trả Sau quá tay; lừa việc làm, học bổng | Trợ lý tài chính đầu đời; cảnh báo lừa theo ngữ cảnh sinh viên | Đông (chống lừa đảo, có repo làm lừa việc làm sinh viên) |
| 2 | **Người đi làm, gia đình trẻ** | Trợ thủ AI ghi chi tiêu, ngân sách, hóa đơn ([momo.vn](https://www.momo.vn/quan-ly-chi-tieu)) | Tự ghi chép chỉ cho giao dịch qua MoMo; chia tiền nhóm, hóa đơn định kỳ, mua sắm nhiều nơi | Agent mua sắm và thanh toán thay người (kèm AI safety) | Vừa (3–4 repo trợ lý tài chính) |
| 3 | **Trung niên, cao tuổi, tỉnh lẻ** | Không thấy sản phẩm riêng; nhà đồng sáng lập MoMo kêu gọi công nghệ đơn giản hơn ([VnExpress](https://e.vnexpress.net/news/business/momo-co-founder-calls-for-simpler-more-user-friendly-technology-5134123.html)) | Khó dùng app; bị lừa giả danh cơ quan nhà nước, giả người thân | Trợ lý giọng nói, chế độ đơn giản, người thân giám hộ | Ít (1 repo có phần người giám hộ) |
| 4 | **Người dùng tín dụng** (Ví Trả Sau, vay nhanh) | Điểm Tin Cậy tính bằng AI; Ví Trả Sau phí 33.000đ/tháng ([momo.vn](https://momo.vn/tai-chinh-4-khong)) | Nguy cơ nợ chồng nợ; khó hiểu chi phí thật | Trợ lý nợ: quy đổi chi phí thật, cảnh báo trước khi vay thêm | Ít (1 repo quy đổi APR) |
| 5 | **Tiểu thương, hộ kinh doanh** | QR 2.0 nhận tiền từ mọi app, loa báo chuyển khoản, app Merchant ([momo.vn](https://www.momo.vn/tin-tuc/thong-bao/moi-nang-cap-ma-qr-momo-the-he-20-buon-ban-an-tam-8413)) | **Bỏ thuế khoán từ 01/01/2026**: phải tự kê khai theo doanh thu thật, giữ sổ sách và hóa đơn ([VOH](https://voh.com.vn/kinh-te/tu-112026-chinh-thuc-bo-thue-khoan-chuyen-sang-ke-khai-thue-642709.html), [QĐ 3389/QĐ-BTC](https://luatvietnam.vn/thue/quyet-dinh-3389-qd-btc-cua-bo-tai-chinh-phe-duyet-de-an-chuyen-doi-mo-hinh-va-phuong-phap-quan-ly-thue-doi-voi-ho-kinh-doanh-khi-xoa-bo-thue-khoan-414047-d1.html)); bill chuyển khoản giả | Trợ lý sổ sách: tách doanh thu khỏi tiền cá nhân, ghi tiền mặt bằng giọng nói, chuẩn bị tờ khai | **Trống** |
| 6 | **Người bán online, SME** | MoMo Business, cổng thanh toán | Bán qua mạng xã hội, livestream; trả lời khách; khách lừa ngược | Trợ lý bán hàng; kiểm tra thanh toán thật | **Trống** |
| 7 | **Đối tác** (70+ ngân hàng, bảo hiểm; rạp phim, hãng bay, nhà mạng) | Mini-app, sản phẩm tài chính của đối tác | Phân phối sản phẩm đúng người; tư vấn sai, bán sai | Tư vấn có kiểm soát (không bán sai sản phẩm) | Trống |
| 8 | **Đội vận hành MoMo** (CSKH, tra soát, rủi ro, duyệt merchant) | Hàng chục mô hình chấm rủi ro real-time, graph network ([momo.vn](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/cach-lam-khac-biet-de-bao-ve-nguoi-dung-so-tu-8721)) | Khối lượng case lớn; tra soát, khiếu nại | Copilot vận hành ("Future Workspace") | Đông (~5 repo workspace điều tra) |

## Kiểm tra lại đối thủ cho phân khúc 5–6 (25/11)

Quét khoảng 148 repo GitHub công khai (tìm theo cụm từ của đề và repo tạo từ 13/11), đọc README và proposal, tìm các từ: tiểu thương, hộ kinh doanh, thuế khoán, kê khai, sổ sách, merchant, người bán, chủ shop, cửa hàng, bán hàng.

- **Không repo nào làm sổ sách, thuế hay kê khai cho hộ kinh doanh.** Không README nào nhắc "hộ kinh doanh", "thuế khoán", "kê khai", "sổ sách".
- Chạm một phần vào tiểu thương:
  - [CHIVY2005/Momo_Tech_Contest_Prj](https://github.com/CHIVY2005/Momo_Tech_Contest_Prj) (VeriShield AI, tạo 25/11): sản phẩm chống lừa đảo, có "Merchant mode" soi bill chuyển khoản giả cho tiểu thương và chủ shop online qua bot Telegram.
  - [Phat-le2005/momo](https://github.com/Phat-le2005/momo) (FinResolve AI): đội vận hành thương mại điện tử xử lý sự cố thanh toán và đơn hàng; người dùng là nhân viên vận hành, không phải tiểu thương.
- Repo mới đáng chú ý ngoài phân khúc này: [ptnh4n/momo-contest](https://github.com/ptnh4n/momo-contest) (SafePay Agent: agent thanh toán nhiều bước có phòng thủ nhiều lớp, chống memory poisoning), tức là hướng AI safety cho agent thanh toán đã có đội làm.
- 2 repo trong danh sách ngày 24/11 (ConEchZoTri/la-chan-thanh-toan, phamhuy273/TraceBoard) đã chuyển private hoặc bị xóa.
- Giới hạn: chỉ đọc README và tài liệu chính, không đọc toàn bộ code; đa số đội để repo private.

## Ghi chú

- Chi tiết pháp lý thuế hộ kinh doanh 2026 đang không thống nhất giữa các nguồn thương mại (ngưỡng miễn thuế, số hiệu nghị định/thông tư). Nếu chọn phân khúc 5 phải đọc văn bản gốc.
- Số đối thủ lấy từ [contest-format-competition.md](contest-format-competition.md), mục 4. Mẫu nhỏ, đa số đội để repo private.
