# MoMo Tech Contest 2026: thể thức chấm, giám khảo, đối thủ và cách thắng

> Ngày kiểm tra: **2026-11-24**. Bổ sung cho [tech-research.md, mục 1](./tech-research.md) (lịch, điều kiện, tiêu chí, giải thưởng đã có ở đó, không nhắc lại).
> Quy ước:
> - **[BC]**: có bằng chứng, kèm link nguồn.
> - **[SL]**: suy luận của người viết từ bằng chứng, không phải quy định.
> - **[CHƯA XÁC MINH]**: nguồn không chính thức hoặc không mở được trang gốc.
>
> Nguồn chính: [Thể lệ PDF v1.0](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf) (gọi tắt "TL"), [content.json](https://techday.momo.vn/content/content.json), [exam.json](https://techday.momo.vn/content/exam.json).

---

## 0. TL;DR: 10 điểm ảnh hưởng tới quyết định

1. **Chưa có FAQ chính thức nào, thể lệ vẫn là v1.0.** Đến 24/11:
   - `content.json` sửa lần cuối 20/11 09:52 GMT, `exam.json` 20/11 03:00 GMT, PDF thể lệ 13/11 06:54 GMT (theo header `last-modified`).
   - Mục FAQ trên site vẫn là 10 câu hỏi hành chính cũ.
   - [BC, [content.json](https://techday.momo.vn/content/content.json), [TL, nhật ký phiên bản](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf)]
2. **Vòng sơ loại chấm hoàn toàn bất đồng bộ, không có vòng thuyết trình:**
   - Mỗi bài có ≥ 3 giám khảo chấm độc lập. 5 đội điểm cao nhất vào chung kết.
   - Hòa điểm thì Trưởng BGK quyết. Không phúc khảo điểm.
   - [BC, TL Điều 19, 20, 32]
   - Thứ giám khảo thật sự xem là **PDF 1 trang + link sản phẩm + video ≤ 3 phút + slide ≤ 10 trang + zip code**.
   - Từ 04/12 đến 08/12 chỉ có khoảng 4 ngày, nên **vài phút đầu với PDF và video gần như quyết định** [SL].
3. **Slide nộp ngày 03/12 chính là slide trình bày chung kết và không được sửa** [BC, [exam.json](https://techday.momo.vn/content/exam.json)]. Vì vậy slide phải dùng được cho cả hai việc: giám khảo tự đọc ở sơ loại, và làm nền cho bài nói trên sân khấu. Nên có sẵn ảnh chụp demo làm phương án dự phòng [SL].
4. **Sản phẩm đang chạy bị "đóng băng" từ 03/12 đến hết 11/12** (không được cập nhật link đã nộp) [BC, TL Điều 10.5, 31.4]. Lỗi phát hiện sau 03/12 sẽ không được sửa. Tiêu chí "Chất lượng" chấm theo *thời điểm nộp bài*: "vận hành ổn định, người dùng có thể trải nghiệm trực tiếp" [BC, TL Điều 18].
5. **Có dấu hiệu BTC cấp "AWS Sandbox" (IAM User) và hướng dẫn đăng nhập Kiro cho đội đã đăng ký** [CHƯA XÁC MINH]:
   - Hai repo của đội khác ghi điều này: [momoTech](https://github.com/ManhCuong150206/momoTech), [ShiftGen](https://github.com/Nor262/ShiftGen---MoMo-Tech-Contest).
   - ShiftGen còn ghi là "bắt buộc cho cuộc thi".
   - Thể lệ và đề **không** nói vậy. Chỉ có câu chung "tài nguyên BTC cung cấp (nếu có)" (TL Điều 11, 28.2).
   - **Việc cần làm:** đọc kỹ email xác nhận đăng ký, và hỏi BTC trước 27/11.
6. **Chống lừa đảo là mảng quá đông.** Có 16 repo công khai rõ ràng dự thi. Khoảng 12/16 thuộc chống lừa đảo hoặc phát hiện gian lận. Nhiều repo trùng cả mô thức:
   - người dùng "dán tin nhắn/link/QR" rồi nhận điểm rủi ro 0–100 và lời giải thích;
   - thêm một "workspace cho nhân viên điều tra";
   - kiến trúc "luật tất định chấm điểm + LLM viết giải thích".

   Các nhánh *An ninh mạng thuần* (lỗ hổng, xâm nhập), *Trợ lý bán hàng cho merchant* và *Trợ lý cá nhân* gần như chưa ai làm [BC: mục 4; kết luận "đông/vắng" là SL, mẫu nhỏ].
7. **Giám khảo biết rõ MoMo đã làm gì.** MoMo đã có sẵn nhiều thứ, nên ý tưởng trùng các tính năng này khó ghi điểm "Sáng tạo" (vốn được định nghĩa là "khác biệt so với giải pháp hiện có") [BC, TL Điều 18; SL]:
   - Chấm rủi ro giao dịch real-time bằng hàng chục mô hình, mỗi giao dịch xử lý trong 100–300 ms.
   - Nhãn cảnh báo tài khoản nhận tiền rủi ro.
   - Phân tích đồ thị tài khoản, thiết bị, IP.
   - Phát hiện deepfake khi eKYC (Flashmask).
   - Nút "Báo cáo lừa đảo".
   - Trợ lý Moni.
   - AI Credit Scoring.

   Nguồn: [vtcnews 13/05/2026](https://vtcnews.vn/dung-ai-chong-lai-lua-dao-bang-ai-ar1017693.html), [momo.vn 14/05/2026](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/cach-lam-khac-biet-de-bao-ve-nguoi-dung-so-tu-8721), [Nhân Dân 05/08/2026](https://nhandan.vn/ocop/momo-dong-hanh-cung-cac-co-quan-chinh-phu-trong-chien-dich-tinai-post979861.html).
8. **Lãnh đạo MoMo nói công khai và lặp lại cùng một thông điệp.** Thông điệp đó gồm 4 ý:
   - AI chạy ngầm và giúp con người, không thay con người.
   - Can thiệp đúng thời điểm, thay vì chỉ chặn.
   - "Bảo vệ người tốt khỏi mắc sai lầm" thay cho "chặn kẻ xấu".
   - Dữ liệu phải đúng trước. CEO nói "90% bài toán không nằm ở mô hình thuật toán".

   Đây là thước đo ngầm cho "Tiềm năng tác động" [BC, nguồn ở mục 2.3].
9. **Đây có vẻ là mùa đầu tiên của cuộc thi dành cho sinh viên.**
   - Không tìm thấy mùa trước, đội thắng hay nhận xét BGK nào.
   - MoMo từng tổ chức *Generative AI Hackathon 2023*, nhưng chỉ cho nhân viên, gồm 3 vòng: Sơ loại, Thuyết trình, Chung kết.
   - Các cuộc thi fintech/AI tương tự đều chấm nặng các ý sau: **khả năng triển khai thật, mở rộng, phương pháp minh bạch, hiểu bài toán kinh doanh**. Ví dụ Techcombank nói rõ "mô hình tốt nhất chưa chắc thắng" [BC, mục 3].
10. **Không tìm thấy thông tin về thể thức chung kết:** thời lượng thuyết trình, thời lượng Q&A, có demo live hay không, thứ tự trình bày. Chỉ biết: thuyết trình và trả lời BGK trực tiếp, phải dựa trên bài đã nộp, đủ thành viên có mặt [BC, TL Điều 15.3, 19.2]. **Nên hỏi BTC trước 27/11.**

---

## 1. Thể thức chi tiết (từ nguồn chính)

### 1.1 Có gì mới từ 20/11 đến 24/11

| Hạng mục | Trạng thái 24/11 | Nguồn |
|---|---|---|
| FAQ chính thức về đề (TL Điều 13) | **Chưa có.** BTC chỉ tổng hợp sau khi hết hạn hỏi (27/11). | [content.json](https://techday.momo.vn/content/content.json) |
| Phiên bản thể lệ | 1.0 (13/11/2026). Muốn đổi lịch hoặc điều kiện thì phải báo trước ít nhất 3 ngày. | [TL Điều 36](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf) |
| Cổng nộp bài | Google Form ([link trong exam.json](https://techday.momo.vn/content/exam.json)). Mở link thì bị **chuyển sang trang đăng nhập Google**, nên trưởng nhóm cần tài khoản Google. Form kiểu này thường có trường tải file, và giới hạn dung lượng do chủ form đặt [SL]. **Nên mở thử form sớm để xem giới hạn dung lượng video/zip.** | kiểm tra trực tiếp 24/11 |
| Mã đội | Sau khi đăng ký, mỗi thành viên nhận email kèm **mã đội**, "dùng để xác định tác giả khi nộp bài". Không được chia sẻ mã này. | [content.json → registerPage](https://techday.momo.vn/content/content.json) |
| Điều kiện "chưa tốt nghiệp" | Trang đăng ký ghi: mọi thành viên phải là "sinh viên **chưa tốt nghiệp** tính đến hết ngày thi TechDay". PDF chỉ ghi "đang theo học". Bản trên web chặt hơn. | [content.json → registerPage](https://techday.momo.vn/content/content.json), [TL Điều 4](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf) |
| Giám khảo | 7 người, danh sách không đổi (xem mục 2). | [content.json → speakers](https://techday.momo.vn/content/content.json) |

### 1.2 Vòng sơ loại: BGK nhận gì và chấm thế nào

| Câu hỏi | Trả lời | Nguồn |
|---|---|---|
| Ai chấm? | Ít nhất 3 giám khảo cho mỗi bài, chấm **độc lập**. Không nêu cách gộp điểm (trung bình hay tổng). | TL Điều 19.1 |
| Theo thang nào? | 3 tiêu chí (Sáng tạo, Chất lượng & mức độ hoàn thiện, Tiềm năng tác động). "Cách tính điểm chi tiết do BGK thống nhất **trước khi chấm**", áp dụng như nhau cho mọi bài. Không công bố trọng số hay rubric. | TL Điều 18 |
| BGK nhận gì? | 4 thành phần trong bảng dưới. | [exam.json](https://techday.momo.vn/content/exam.json) |
| BGK có tự chạy code không? | Không có quy định. Đề yêu cầu sản phẩm "không phụ thuộc vào máy local của đội", nên nhiều khả năng BGK **dùng link là chính**, còn zip dùng để kiểm tra tính trung thực và tài sản có sẵn [SL]. | exam.json |
| Hòa điểm | Trưởng BGK quyết và ghi lý do vào biên bản. | TL Điều 20 |
| Thay thế đội | Đội top 5 bỏ thi hoặc bị loại thì đội điểm cao kế tiếp được thay vào, nếu còn kịp. | TL Điều 19.1 |
| Khiếu nại | **Không** nhận phúc khảo điểm, đánh giá chuyên môn hay thứ hạng. Chỉ nhận phản ánh về tổ chức hoặc vi phạm, trong 7 ngày làm việc. | TL Điều 32 |
| Số lần nộp | Nộp bao nhiêu lần cũng được, nhưng **chỉ chấm bản cuối trước hạn**. Mỗi đội chỉ có 1 bài hợp lệ. | TL Điều 10.3 |

4 thành phần BGK nhận (theo [exam.json](https://techday.momo.vn/content/exam.json)):

| Thành phần | Yêu cầu |
|---|---|
| (1) Hướng dẫn | PDF ≤ 1 trang A4, có link "dùng được ngay" và tài khoản thử nếu sản phẩm cần đăng nhập |
| (2) Mã nguồn | .zip toàn bộ code, kèm README |
| (3) Slide | PDF ≤ 10 trang, "nêu rõ vấn đề và giải pháp" |
| (4) Video | MP4 ≤ 3 phút, "quay sản phẩm đang chạy thật" |

### 1.3 Các tình huống bị loại hoặc mất điểm

| Tình huống | Quy định | Hậu quả theo văn bản | Nguồn |
|---|---|---|---|
| Nộp trễ dù 1 giây | Tính theo giờ ghi nhận trên nền tảng nộp bài | "không được chấp nhận / không được chấm". Lỗi mạng hay máy của đội không được gia hạn. | TL Điều 10.1, 14, 17 |
| Video > 3 phút | | **Không bị loại**, nhưng "phần vượt quá 3 phút sẽ không được xem" | exam.json |
| Video không phải sản phẩm chạy thật (chỉ có slide hoặc mockup) | Đề yêu cầu "quay sản phẩm đang chạy thật" | Không ghi chế tài. Nhiều khả năng mất điểm Chất lượng [SL]. | exam.json |
| Sản phẩm chỉ là "bản trình diễn hay bản mẫu thử" | Đề yêu cầu "sử dụng được trực tuyến, **không chỉ là bản trình diễn**" | Không ghi chế tài, nhưng đây là điều kiện của đề | exam.json |
| AI chỉ là tính năng phụ | "AI là thành phần cốt lõi" | Như trên | exam.json |
| Link chết, BGK không dùng được | Đội phải bảo đảm BTC truy cập và dùng được **đến hết ngày TechDay** | Không ghi là loại, nhưng là nghĩa vụ (Điều 10.4) và trực tiếp trừ điểm Chất lượng [SL] | TL Điều 10.4, 18 |
| Sửa code, slide hoặc **cập nhật sản phẩm tại link** sau hạn | Bị cấm | Vi phạm Điều 31.4. BTC chấm theo tệp nộp trước hạn. Có thể bị loại hoặc thu hồi giải (Điều 8.4, 26). | TL Điều 10.5, 31.4 |
| Sai định dạng (không phải PDF, MP4, zip) | Định dạng do đề quy định | Không ghi chế tài cụ thể. Coi là "bài thi phải đầy đủ" theo Điều 10.4. | exam.json, TL Điều 10.4 |
| Không khai báo Tài sản có sẵn | Phần không khai báo bị coi là làm trong thời gian thi. **Cố ý che giấu** là hành vi bị cấm. | Loại hoặc thu hồi giải | TL Điều 28.1, 31.7 |
| Dùng sản phẩm làm từ trước cho chính bài toán này, hoặc sao chép | Bị cấm | Như trên | TL Điều 12.5, 31.1 |
| Người ngoài đội tham gia xây dựng | Bị cấm | Như trên | TL Điều 31.2 |
| Chia sẻ code giữa các đội | Bị cấm trong thời gian thi | Như trên | TL Điều 28.6, 31.3 |
| Dữ liệu cá nhân không ghi nguồn hoặc căn cứ | README phải ghi nguồn, phạm vi và căn cứ được dùng | Không ghi chế tài cụ thể | TL Điều 12.4 |
| Không chứng minh được điều kiện dự thi trong 3 ngày làm việc | Phải nộp thẻ sinh viên hoặc giấy xác nhận, và CCCD khi được yêu cầu | Coi như không đủ điều kiện, bị loại | TL Điều 8 |
| Đội vào chung kết không xác nhận, hoặc thiếu thành viên | Phải đủ thành viên có mặt | BTC "có quyền xem xét không công nhận" | TL Điều 15.3 |

### 1.4 Chung kết (11/12, The Adora Premium)

| Câu hỏi | Biết gì | Nguồn |
|---|---|---|
| Hình thức | 5 đội trình bày sản phẩm và trả lời câu hỏi của BGK **trực tiếp trên sân khấu TechDay** (có khán giả) | TL Điều 19.2, [content.json → event/day](https://techday.momo.vn/content/content.json) |
| Nội dung | "Phải dựa trên bài dự thi đã nộp". Slide dùng bản đã nộp, không được sửa. | TL Điều 19.2, exam.json |
| Thời lượng thuyết trình và Q&A | **Không tìm thấy** | |
| Có demo live không | **Không tìm thấy.** Nếu có demo thì sản phẩm phải là bản đã đóng băng từ 03/12 (TL 31.4) [SL]. | |
| Chung kết chấm theo tiêu chí nào, có cộng điểm sơ loại không | **Không tìm thấy.** Điều 18 chỉ có một bộ tiêu chí chung. | |
| Hướng dẫn chi tiết | "Sẽ được thông báo trên Trang web" | TL Điều 15.2 |

### 1.5 Câu hỏi nên gửi `techday@mservice.com.vn` trước 23:59 ngày 27/11

Đây là các câu bổ sung cho mục 1.5 của tech-research.md. Theo TL Điều 13, chỉ câu trả lời đăng trong FAQ chính thức mới có giá trị.

1. BTC có cấp AWS Sandbox hoặc IAM User không? Có **bắt buộc** deploy trên đó không? Hạn mức Bedrock là bao nhiêu? Sandbox có sống đến hết 11/12 không?
2. Chung kết: mỗi đội thuyết trình bao nhiêu phút, Q&A bao nhiêu phút? Có máy chiếu/HDMI và mạng cho demo live không? Có được demo live trên bản đã đóng băng không?
3. Điểm chung kết có kế thừa điểm sơ loại không?
4. Form nộp bài giới hạn dung lượng thế nào (video MP4, zip)? Có được nộp video bằng link (Drive/YouTube) không?
5. Sau 03/12, có được khởi động lại server hoặc gia hạn quota API (không đổi code) nếu sản phẩm sập không? (Câu này đã có ở tech-research, nhắc lại vì rất quan trọng.)

---

## 2. Ban giám khảo

Danh sách lấy từ [content.json → speakers](https://techday.momo.vn/content/content.json). Chỉ ghi thông tin nghề nghiệp công khai.

### 2.1 Từng giám khảo

| Giám khảo | Chức danh trên site | Thông tin công khai tìm được | Quan tâm gì (theo nguồn) |
|---|---|---|---|
| **Thái Trí Hùng** | CTO | Gia nhập MoMo từ 2013. Dẫn dắt chiến lược Mobile-first (2013), Data-First (2015), AI-First (2018). Thành viên BCH Hiệp hội Dữ liệu Quốc gia 2025–2030. Nhiều phát biểu công khai (xem cột bên). | Xem các ý ngay dưới bảng. |
| **Hồng Trung Dũng** | Head of AI & Data | Năm 2019 là Phó Giám đốc Trung tâm Công nghệ, TS. Năm 2022 CTO kể anh "xây nền móng Data/AI" của MoMo rồi rời đi, "hứa sẽ quay lại" ([techsignin 21/01/2022](https://www.techsignin.com/179478-momo-noi-thuc-ve-ai/)). Nay được ghi là Head of AI & Data. **Không tìm thấy bài nói 2025–2026.** | 2019: coi trọng người **học nhanh, theo đuổi đến cùng, cởi mở**, và vòng đời sản phẩm data science end-to-end ([VnExpress 19/12/2019](https://vnexpress.net/tiem-nang-nhan-luc-ai-va-data-science-trong-linh-vuc-fintech-4029478.html)) |
| **Nguyễn Tiến Huy** | Manager, Research Scientist | Có thể là hồ sơ [LinkedIn "ntienhuy"](https://vn.linkedin.com/in/ntienhuy): data scientist mảng **NLP và xử lý tiếng nói**, có MoMo trong kinh nghiệm. [CHƯA XÁC MINH là cùng người, không mở được trang] | Suy ra: tiếng Việt, giọng nói, đánh giá mô hình [SL] |
| **Nguyễn Đăng Phước** | Sr. Manager, Software Engineering | **Không tìm thấy** thông tin công khai đáng tin | Suy ra từ vai trò: kiến trúc, độ ổn định, chất lượng code [SL] |
| **Lê Ngọc Thạch** | Sr. Lead, AI Engineering | Chỉ có lời nhắn trên site: kêu gọi biến ý tưởng táo bạo thành **sản phẩm thật** và rèn kỹ năng cùng đội công nghệ MoMo ([content.json → testimonials](https://techday.momo.vn/content/content.json)) | Sản phẩm thật, không phải ý tưởng suông |
| **Nguyễn Tiến Đạt** | Head of ITC Hanoi | Không tìm thấy hồ sơ. "ITC" trong tin tuyển dụng của MoMo là Trung tâm Công nghệ Thông tin ở Hà Nội, có nhóm Data Science làm recommendation, face payment, lọc spam ([momo.careers](https://momo.careers/jobs/software-engineer-hanoi-11989)) [CHƯA XÁC MINH về vai trò cá nhân] | Không rõ |
| **Phạm Thành Trí** | Manager, AI Engineering | **Không tìm thấy** | Không rõ |

Các ý của CTO Thái Trí Hùng:

- AI chạy xuyên suốt hành trình người dùng, phòng vệ nhiều lớp, bảo vệ cả người dùng chứ không chỉ doanh nghiệp. Phân tích dòng tiền và hành vi. Có công cụ tự quét các nhóm chia sẻ cách tấn công. Cảnh báo phải ngắn, thân thiện, dễ nhớ ([momo.vn 15/05/2024](https://www.momo.vn/tin-tuc/tin-tuc-su-kien/cto-momo-thai-tri-hung-chung-toi-chu-dong-phong-5945)).
- AI làm phần việc "rửa chén quét nhà" để con người chăm sóc khách hàng tốt hơn. Số liệu đi kèm: khiếu nại hàng tuần giảm 75%, mức hài lòng tăng 23% ([Doanh nhân 01/11/2024](https://doanhnhan.baophapluat.vn/cto-momo-thai-tri-hung-cong-cu-ai-thuc-su-giai-phong-nhan-vien-cham-soc-khach-hang-khoi-cong-viec-rua-chen-quet-nha-nham-chan-78750.html)).
- Người dùng không quan tâm MoMo có dùng AI hay không, họ chỉ cần nhu cầu được đáp ứng nhanh ([ĐBND 13/11/2024](https://daibieunhandan.vn/ung-dung-ai-de-giup-nguoi-viet-lam-duoc-nhieu-hon-voi-tien-10351809.html)).
- Dữ liệu phải đúng trước, dữ liệu lớn mà sai thì vô dụng. AI tốt là AI người dùng không nhận ra ([techsignin 2022](https://www.techsignin.com/179478-momo-noi-thuc-ve-ai/)).
- Lời nhắn trên site: con người dẫn dắt AI, không để AI dẫn dắt mình ([content.json](https://techday.momo.vn/content/content.json)).

**Điểm lệch cần biết:** trong cùng `content.json`, chức danh "Head of AI & Data" vừa gán cho Hồng Trung Dũng (mục giám khảo) vừa gán cho **Tăng Thị Hà Yên** (mục chia sẻ, bà không phải giám khảo). Không rõ ai giữ chức này hiện tại [BC về sự lệch, [content.json](https://techday.momo.vn/content/content.json)].

### 2.2 MoMo đã có gì (giám khảo sẽ so sánh với những thứ này)

| Đã có | Nguồn |
|---|---|
| Hàng chục mô hình AI chấm rủi ro mỗi giao dịch theo thời gian thực (100–300 ms), dựa trên hành vi, thiết bị, mạng, sinh trắc | [vtcnews 13/05/2026](https://vtcnews.vn/dung-ai-chong-lai-lua-dao-bang-ai-ar1017693.html) |
| Graph network nối tài khoản, thiết bị, IP, vị trí để phát hiện đường dây | [momo.vn 14/05/2026](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/cach-lam-khac-biet-de-bao-ve-nguoi-dung-so-tu-8721) |
| Flashmask: phát hiện deepfake và giả mạo khuôn mặt khi eKYC | như trên |
| Cảnh báo trước giao dịch rủi ro bằng câu hỏi xác nhận hoặc điểm dừng. Khoảng 29.000 giao dịch đáng ngờ và hơn 10.000 người được cảnh báo mỗi ngày, 99,5% dừng lại | như trên, [AI Awards 2026](https://doanhnhan.baophapluat.vn/cu-dup-cua-momo-tai-ai-awards-2026-kien-tao-trai-nghiem-tai-chinh-so-an-tam-an-toan.html) |
| Cảnh báo tài khoản nhận rủi ro, nút "Báo cáo lừa đảo", giới hạn hạn mức, cẩm nang an toàn | [Nhân Dân 05/08/2026](https://nhandan.vn/ocop/momo-dong-hanh-cung-cac-co-quan-chinh-phu-trong-chien-dich-tinai-post979861.html) |
| Moni (trợ lý tài chính LLM), AI Credit Scoring, cá nhân hóa, chatbot CSKH | [AI Awards 2026](https://doanhnhan.baophapluat.vn/cu-dup-cua-momo-tai-ai-awards-2026-kien-tao-trai-nghiem-tai-chinh-so-an-tam-an-toan.html), [momo.careers (Moni)](https://momo.careers/blog/momo-tech-pioneers-the-minds-behind-ai-advancement-doi-ngu-dung-sau-tro-ly-ao-moni-2152) |
| Agent trong khung chat tự check-out và thanh toán (mua vé, nạp data), năm 2026 | Theo kết quả tìm kiếm trích lời bà Tăng Thị Hà Yên. [CHƯA XÁC MINH, chưa mở được bài gốc trên brandsvietnam (403)] |
| Đang cùng Bộ Công an xây nền tảng chia sẻ tín hiệu rủi ro liên ngành (tài chính, viễn thông, mạng xã hội, TMĐT...) | [vtcnews 13/05/2026](https://vtcnews.vn/dung-ai-chong-lai-lua-dao-bang-ai-ar1017693.html) |

### 2.3 Thông điệp lặp lại của lãnh đạo MoMo

Đây là thước đo ngầm cho "Tiềm năng tác động". Các nguồn này không đến từ giám khảo, nhưng là quan điểm chính thức của công ty.

- **Từ "chặn kẻ xấu" sang "bảo vệ người tốt khỏi mắc sai lầm".** Can thiệp đúng thời điểm bằng cảnh báo hoặc câu hỏi, thay vì chỉ chặn giao dịch. CEO cho rằng phần lớn bài toán nằm ngoài thuật toán ([momo.vn 14/05/2026](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/cach-lam-khac-biet-de-bao-ve-nguoi-dung-so-tu-8721), [vtcnews](https://vtcnews.vn/dung-ai-chong-lai-lua-dao-bang-ai-ar1017693.html)).
- **Khoảng 50% nạn nhân lừa đảo trên MoMo là sinh viên dưới 22 tuổi.** Người Việt mất khoảng 8.000 tỷ đồng vì lừa đảo online năm 2025 ([vtcnews](https://vtcnews.vn/dung-ai-chong-lai-lua-dao-bang-ai-ar1017693.html)). Đây là số liệu có thể trích khi nói về tác động.
- **Hiểu người dùng sâu để đặt đúng bài toán** (lời nhắn của CEO trên site). **Dữ liệu phức tạp, trải nghiệm tinh giản** (đội Moni, [momo.careers](https://momo.careers/blog/momo-tech-pioneers-the-minds-behind-ai-advancement-doi-ngu-dung-sau-tro-ly-ao-moni-2152)). **Kiểm tra tác động xã hội và khả năng giải thích của mô hình** song song với hiệu năng (đội Credit Scoring, [momo.careers](https://momo.careers/blog/momo-tech-pioneers-the-minds-behind-ai-2300)).
- **AI phục vụ cả người không rành công nghệ** ([VietNamNet 23/09/2022](https://vietnamnet.vn/sep-momo-ung-dung-ai-phuc-vu-ca-nhung-nguoi-binh-thuong-khong-biet-ve-cong-nghe-i420032.html)).

---

## 3. Các mùa trước và cuộc thi tương tự

### 3.1 MoMo

| Sự kiện | Thông tin | Nguồn |
|---|---|---|
| MoMo Tech Contest cho sinh viên trước 2026 | **Không tìm thấy.** Site gọi Tech Series là "hằng năm", nhưng mục gallery đang tắt, toàn bộ ảnh là placeholder "[CẦN NHẬP]". Trang MoMo Talent cũng không nhắc mùa trước. | [content.json](https://techday.momo.vn/content/content.json), [momo.careers/momo-talent](https://momo.careers/momo-talent) |
| Generative AI Hackathon 2023 | **Nội bộ** (nhân viên MoMo và công ty thành viên), 16/8–03/10/2023, 3 vòng Sơ loại, Thuyết trình, Chung kết. Không tìm thấy đội thắng hay tiêu chí. | Đoạn trích kết quả tìm kiếm của [momo.careers](https://momo.careers/generative-ai-hackathon-2023-ai-cung-co-the-xai-ai). Trang hiện chuyển hướng sang danh sách bài, [CHƯA XÁC MINH nội dung đầy đủ] |
| "Tech Day MoMo 2025 / H@cking Week" | Một hồ sơ LinkedIn công khai (không phải giám khảo) ghi giải "Champions of H@cking Week – Tech Day MoMo 2025". Có thể là sự kiện nội bộ. | [CHƯA XÁC MINH], chỉ thấy trong snippet tìm kiếm |
| MoMo Talent | Top 3 được miễn các vòng CV, Cognitive và Technical, vào thẳng Leadership Interview (04–24/01/2027). Talent yêu cầu GPA ≥ 3.0, tiếng Anh B2, làm full-time từ 02/2027. | [content.json](https://techday.momo.vn/content/content.json), [momo.careers/momo-talent](https://momo.careers/momo-talent) |

### 3.2 Cuộc thi fintech/AI tương tự ở Việt Nam (để thấy giám khảo ngành thường chấm gì)

| Cuộc thi | Thể thức và tiêu chí | Ai thắng, vì sao | Nguồn |
|---|---|---|---|
| Techcombank "AI Thực chiến" mùa 1 (chung kết 10/01/2026) | Gần 400 đội, 4 đội vào chung kết. Chấm khả năng phân tích, **phương pháp minh bạch, sẵn sàng triển khai**, hiểu bài toán kinh doanh, trách nhiệm cộng đồng, sức thuyết phục. Bài báo nói rõ "mô hình tốt nhất" chưa đủ để thắng. | Đội thắng làm nền tảng AI cho giáo dục. Được đánh giá cao nhờ **mở rộng được, chạy ổn định, thích ứng tình huống thực tế phức tạp**. | [techcombank.com](https://techcombank.com/thong-tin/thong-bao/techcombank-trao-tang-hoc-bong-ai-tri-gia-len-toi-1-trieu-usd-cho-doi-quan-quan-ai-thuc-chien-mua-dau-tien) |
| VPBank Technology Hackathon 2025, Junior (chung kết 02/08/2025) | Ban giám khảo gồm VPBank và AWS. Thuyết trình rồi phản biện. Tiêu chí: kỹ thuật, mở rộng, ứng dụng, triển khai thực tế. Kỹ năng trình bày và phản biện "được đánh giá cao". Có giải riêng cho kiến trúc và cho thuyết trình. | Quán quân làm "LLM-Based IaC Drift Analyzer": xử lý sự cố real-time, **kiến trúc multi-agent rõ ràng**, dùng hiệu quả AWS, "ứng dụng thực tiễn cao tại VPBank". | [thitruongtaichinhtiente.vn](https://thitruongtaichinhtiente.vn/chung-ket-vpbank-technology-hackathon-2025-goi-ten-nhung-giai-phap-cong-nghe-xuat-sac-69620.html) |
| AI Arena 2026 (ĐHQGHN và Google) | 351 đội. Top 8 xây app AI live trong 15–25 phút bằng Gemini. Không công bố tiêu chí. | Không mô tả sản phẩm thắng | [Tiền Phong 04/11/2026](https://tienphong.vn/aivortex-gianh-ngoi-quan-quan-ai-arena-post1891343.tpo) |
| Vietnamese Student HackAIthon 2026 (Vietcombank) | Đại diện ngân hàng ngồi BGK. Không tìm thấy tiêu chí. | Có nhắc các sản phẩm như "trợ lý tài chính AI đa phương thức" (Voicebank Inclusive), AI Agent cho thủ tục hành chính | Snippet tìm kiếm của [Nhân Dân](https://nhandan.vn/ocop/phong-thi-nghiem-vat-ly-ao-ve-nhat-cuoc-thi-lap-trinh-sinh-vien-post977424.html) [CHƯA XÁC MINH chi tiết] |

**Rút ra [SL]:** khi người chấm là kỹ sư hoặc lãnh đạo của doanh nghiệp tài chính, họ thưởng cho: sản phẩm *chạy ổn định*, *kiến trúc rõ ràng, nói được vì sao*, *gắn với bài toán thật của chính doanh nghiệp đó*, và *trả lời phản biện tốt*. Mô hình hay mà không triển khai được thì không đủ.

---

## 4. Đối thủ hiện tại (GitHub công khai, kiểm tra 24/11)

Cách tìm:

- `gh search code` với các chuỗi "Imagine the Future Workspace", "MoMo Tech Contest", "techday.momo.vn", "Human Centered. AI Powered".
- `gh search repos` cho repo tạo từ 13/11.
- Đọc README.

Chỉ liệt kê repo **có nhắc rõ cuộc thi**. Không ghi tên thành viên.

| # | Repo (ngày tạo) | Sản phẩm | Nhánh đề | Ghi chú kỹ thuật |
|---|---|---|---|---|
| 1 | [Nor262/ShiftGen](https://github.com/Nor262/ShiftGen---MoMo-Tech-Contest) (23/11) | **TrustLoop**: bắt kịch bản thao túng chuyển tiền (APP) ngay "phút 00", nối B2C với người giám hộ và "war-room" cho nhân viên | Chống lừa đảo | Vercel + Supabase. Định chuyển sang AWS Sandbox + Bedrock. Cách ly dữ liệu theo `demoSessionId` cho từng giám khảo. Giới hạn số lần gọi LLM mỗi ngày, hết quota thì chuyển sang regex. |
| 2 | [PhamNgocDuyPy/Momo-Sakura](https://github.com/PhamNgocDuyPy/Momo-Sakura) (21/11) | **MoMo Guardian**: trợ lý thanh toán (dán là chuyển, chia hóa đơn, hỏi chi tiêu) có lớp chống APP fraud bên dưới, kèm tiện ích Chrome | Trợ lý thanh toán + Chống lừa đảo | LLM mặc định là `MockLLM` (luật từ khóa) |
| 3 | [ConEchZoTri/la-chan-thanh-toan](https://github.com/ConEchZoTri/la-chan-thanh-toan) (20/11) | **Lá chắn thanh toán**: dán link, QR hoặc tin nhắn, nhận điểm rủi ro 0–100 và giải thích | Chống lừa đảo + Trợ lý thanh toán | Gemini free + Vercel. Không có key thì chạy "chế độ thử" bằng luật. Đã có link live. |
| 4 | [AkiraTomori/ScamShield-Ops](https://github.com/AkiraTomori/ScamShield-Ops) (20/11) | **ScamShield** (người dùng dán tin) + **FraudOps** (hồ sơ điều tra cho nhân viên) | Chống lừa đảo + Trợ lý AI | Luật tính mức rủi ro, LLM chỉ giải thích |
| 5 | [mkhnah/Fintech-AI](https://github.com/mkhnah/Fintech-AI) | **FinGuard OS**: Consumer Shield + Analyst Workspace + đồ thị liên kết vụ việc | Chống lừa đảo | Mới có khung, chưa chạy |
| 6 | [phamhuy273/TraceBoard](https://github.com/phamhuy273/TraceBoard) | Workspace xác minh bằng chứng và điều tra chéo vụ việc | Trợ lý AI + Chống lừa đảo | FastAPI + Next.js + Bedrock, OCR |
| 7 | [trihieuvincentt/MOMO2026](https://github.com/trihieuvincentt/MOMO2026) (21/11) | **ScamGuard AI**: điều tra lừa đảo từ nhiều loại bằng chứng (tin, URL, ảnh) | Chống lừa đảo | Render. Liên quan tới cuộc thi suy ra từ tên repo [SL] |
| 8 | [dothanhtuan1704-droid/MOMO](https://github.com/dothanhtuan1704-droid/MOMO) | Workspace chống gian lận, ML tự host trên CPU (IEEE-CIS, 1 triệu URL phishing), SHAP tiếng Việt | An ninh mạng + Chống lừa đảo | Không dùng LLM trả phí |
| 9 | [tuannghia2457/momo_contest](https://github.com/tuannghia2457/momo_contest) (23/11) | **Nhịp**: chấm điểm rủi ro hành vi cho ví điện tử | An ninh mạng + Chống lừa đảo | Mới có kế hoạch |
| 10 | [ManhCuong150206/momoTech](https://github.com/ManhCuong150206/momoTech) (21/11) | **Việc Thật**: xác minh lời mời việc làm cho sinh viên trước khi đi phỏng vấn hoặc chuyển tiền | Chống lừa đảo | Bedrock + Google Places, EC2, tối ưu cho Safari iPhone |
| 11 | [Thanhtra1702/momo-tech-top1](https://github.com/Thanhtra1702/momo-tech-top1) (22/11) | Trợ lý mua sắm tự chấm rủi ro shop, dẫn tới trang xác nhận thanh toán | Trợ lý mua sắm + Chống lừa đảo | Mới có PLAN |
| 12 | [QCuong-SW/finguard_ai_momohackathon2026](https://github.com/QCuong-SW/finguard_ai_momohackathon2026) (22/11) | "FinGuard AI" (chưa có nội dung) | Chưa rõ | |
| 13 | [thphuc06/HCPUS_MoMoMentum](https://github.com/thphuc06/HCPUS_MoMoMentum) | **Yofina Foresight**: "hũ nhìn trước", dự báo khi nào hũ chi tiêu cạn, mô phỏng "nếu thì" | Trợ lý tài chính | Bedrock AgentCore, Aurora, CDK. LLM không tự tính số. |
| 14 | [XLaiHuy/AI-DSF](https://github.com/XLaiHuy/AI-DSF) | **FinCopilot AI**: trợ lý tài chính cá nhân + "Forensic Auditor" (chat/PDF/VietQR, quy đổi APR thật) | Trợ lý tài chính + Chống lừa đảo | NestJS/Prisma monorepo |
| 15 | [Phat-le2005/momo](https://github.com/Phat-le2005/momo) (22/11) | **FinResolve AI**: điều tra sự cố thanh toán và đơn hàng cho đội CSKH, vận hành, đối soát | Trợ lý AI (vận hành, B2B) | Có trang `/demo`, phiên tách biệt, không cần đăng nhập |
| 16 | [vuthaihung0608/momo](https://github.com/vuthaihung0608/momo) | **MoneyLens-AI**: phân tích sao kê, dự báo dòng tiền | Trợ lý tài chính | Streamlit + Gemini. [CHƯA XÁC MINH là dự thi] |

**Đông và vắng** (mẫu chỉ 16 repo công khai, đa số đội để private nên đây là tín hiệu yếu [SL]):

| Mảng | Số repo | Nhận xét |
|---|---|---|
| Chống lừa đảo: kiểm tra tin, link hoặc QR rồi ra điểm rủi ro | ~8 | **Rất đông.** Còn trùng tính năng MoMo đã có (mục 2.2). |
| Workspace hai phía (người dùng + nhân viên điều tra) | ~5 | Đông. Đây là cách phổ biến để "ăn" vào chữ "Future Workspace". |
| Trợ lý tài chính cá nhân (dự báo, chi tiêu) | 3–4 | Vừa |
| Trợ lý thanh toán hoặc mua sắm | 2–3 | Vừa |
| Vận hành fintech B2B (CSKH, đối soát) | 1 | Vắng |
| An ninh mạng thuần (lỗ hổng, xâm nhập, truy vết) | 0–1 | **Gần như trống** |
| Trợ lý bán hàng cho merchant hoặc SME, Trợ lý cá nhân | 0 | **Trống** |

**Mô thức kỹ thuật đang lặp lại** [BC từ README]:

- "Luật tất định quyết định điểm, LLM chỉ trích tín hiệu và giải thích". Đây là cách chống hallucination khá chuẩn, nên khó còn là điểm khác biệt.
- Gemini free tier, Vercel, Supabase free.
- Fallback sang regex khi hết quota.
- Cách ly phiên cho từng giám khảo.

**Số đội đăng ký:** **không tìm thấy** nguồn nào. BTC chưa công bố, cũng không có bài báo hay post công khai nào (Facebook và LinkedIn không index được).

**Lưu ý luật:** nhiều đội để repo public trong lúc thi. TL Điều 28.6 và 31.3 cấm *chia sẻ code cho đội khác*. Đội mình nên để repo **private**. Được đọc README công khai của đội khác để nắm thị trường, nhưng **không được sao chép** (TL Điều 31.1). Theo TL Điều 28.7, ý tưởng trùng nhau một cách độc lập không bị coi là vi phạm.

---

## 5. Cách thắng (tổng hợp)

### 5.1 Hình dung một giám khảo chấm sơ loại [SL]

1. 7 giám khảo, mỗi bài ≥ 3 người, khoảng 4 ngày (04–07/12). Nếu có khoảng 100 bài thì mỗi giám khảo chấm khoảng 40+ bài [SL, số bài chưa biết], tức **khoảng 5–10 phút mỗi bài**.
2. Thứ tự có khả năng xảy ra: mở PDF 1 trang → bấm link → thử 1–2 luồng → xem video nếu link lỗi hoặc khó dùng → lướt slide. README/zip chỉ mở khi nghi ngờ hoặc thấy hay [SL].
3. Ba giám khảo chấm độc lập, có thể cùng lúc, có thể bằng cùng một tài khoản test. Họ có thể dùng điện thoại [SL]. Đội ManhCuong150206/momoTech tối ưu cho Safari iPhone, đội ShiftGen hỗ trợ laptop + điện thoại.

### 5.2 Nên và không nên với từng thành phần bài nộp

Viết tắt tiêu chí: **S** = Sáng tạo, **C** = Chất lượng & hoàn thiện, **T** = Tiềm năng tác động.

| Thành phần | Nên | Không nên | Tiêu chí | Căn cứ |
|---|---|---|---|---|
| **PDF 1 trang** | Câu đầu nói sản phẩm cho ai, giải quyết gì. Link to, bấm được. Ghi "thử 3 việc này trong 2 phút" (kịch bản có dữ liệu mẫu sẵn). Tài khoản test **riêng cho từng giám khảo** (ví dụ judge1/2/3) hoặc nút "vào demo" không cần mật khẩu. Ghi rõ trình duyệt hoặc thiết bị nên dùng, và cái gì là dữ liệu mô phỏng. | Bắt đăng ký, xác thực email hay OTP. Một tài khoản chung cho cả 3 giám khảo (dữ liệu lẫn nhau). Quá 1 trang. | C | BC: [exam.json](https://techday.momo.vn/content/exam.json) yêu cầu "dùng được ngay". SL: chấm độc lập dễ dẫn tới va chạm trạng thái. |
| **Sản phẩm live** | Luồng chính chạy trơn với dữ liệu tiếng Việt thật. AI là lõi: tắt AI đi thì sản phẩm mất giá trị. Hiện rõ vì sao AI ra kết quả đó và chỗ con người quyết định. Có trang `/health`, có uptime monitor. | Mặc định chạy `MockLLM` hoặc "chế độ thử bằng luật" mà không báo. Như vậy giám khảo thấy sản phẩm *không có AI*, vi phạm "AI là thành phần cốt lõi". Không để luồng nào trả 500. | C, S | BC: exam.json ("không chỉ là bản trình diễn", "AI là thành phần cốt lõi"). BC: hai repo đối thủ có fallback không AI (mục 4). |
| **README/zip** | Khai báo đầy đủ theo 5 mục của đề: cách chạy, công nghệ, Tài sản có sẵn, thư viện OSS kèm license, công cụ AI đã dùng (kể cả AI viết code). Ghi nguồn và căn cứ cho mọi dữ liệu. Có `.env.example` nhưng **không có secret thật**. Có phần "đánh giá", ví dụ bộ test tiếng Việt kèm kết quả. | Để lộ API key trong zip. Không khai thư viện hay template. Chép code đội khác. | C (và tránh bị loại) | BC: TL Điều 12, 28.1, 28.4, 31.7 |
| **Slide ≤ 10 trang** | Viết để **đọc một mình được** (sơ loại) và **nói được** (chung kết). Gợi ý: vấn đề có số liệu VN, người dùng cụ thể, vì sao MoMo chưa giải được, demo bằng ảnh chụp thật, kiến trúc, đánh giá (độ chính xác, độ trễ, chi phí mỗi request), tác động và cách mở rộng lên hàng chục triệu người dùng, rủi ro, quyền riêng tư (Luật BVDLCN), lộ trình. **Phải có ảnh demo làm dự phòng vì slide bị đóng băng.** | Slide chỉ có chữ hoặc chỉ có ý tưởng. Hứa tính năng chưa có trong sản phẩm (BGK sẽ thử và thấy). Quá 10 trang. | S, T, C | BC: exam.json (slide dùng cho chung kết, không sửa), TL Điều 19.2. SL về bố cục. |
| **Video ≤ 3 phút** | 10 giây đầu nói vấn đề, sau đó **quay màn hình sản phẩm chạy thật** trên đúng URL đã nộp. Có 1 ca "trước/sau" rõ ràng. Phụ đề tiếng Việt. Nên dài khoảng 2:45 cho an toàn. | Dài quá 3:00 (phần thừa không được xem). Dựng bằng Figma hay mockup. Nhạc lấn giọng. | C, S | BC: exam.json |
| **Khung câu chuyện** | Đặt sản phẩm vào thông điệp MoMo đang nói: con người cùng AI, can thiệp đúng lúc, bảo vệ người tốt, AI chạy ngầm. Có số liệu VN (50% nạn nhân lừa đảo trên MoMo là sinh viên dưới 22). Định vị là lớp **bổ sung** cho những gì MoMo đã có. | Trình bày như thể MoMo chưa có cảnh báo lừa đảo hay chấm rủi ro real-time (giám khảo biết rõ là có). | S, T | BC: mục 2.2–2.3 |

### 5.3 Các kiểu hỏng thường gặp khi giám khảo tự dùng sản phẩm

Chi tiết hosting xem [tech-research.md, mục 3](./tech-research.md).

| Kiểu hỏng | Vì sao xảy ra trong cuộc thi này | Cách phòng | Loại |
|---|---|---|---|
| Cold start / sleep | Render free ngủ sau 15 phút. Neon scale-to-zero sau 5 phút. Supabase free pause sau 7 ngày không hoạt động. Giám khảo vào rải rác từ 04/12 đến 11/12. | Gói trả phí rẻ, hoặc ping `/health` mỗi 5 phút. Supabase free không hợp để chạy tới 11/12. | BC ([tech-research](./tech-research.md)), SL |
| Hết quota hoặc rate limit LLM | Free tier giới hạn RPM/RPD. 3 giám khảo × nhiều đội chấm dồn trong 4 ngày. Không được sửa sau 03/12. | Key trả phí có hạn mức chi tiêu. Cache kết quả cho kịch bản mẫu. Báo lỗi rõ ràng thay vì im lặng chuyển sang luật. Đặt cảnh báo billing. | SL |
| Hết hạn tài nguyên (sandbox, credit, DB free) | AWS Sandbox do BTC cấp (nếu có) chưa rõ có sống tới 11/12 không. Render Postgres free hết hạn sau 30 ngày. | Hỏi BTC. Ghi ngày hết hạn của mọi tài nguyên vào checklist. | SL, [CHƯA XÁC MINH] |
| Lỡ tay deploy sau 03/12 | Auto-deploy khi push, hoặc dependency tự cập nhật | Tắt auto-deploy, khóa branch, gắn tag bản nộp. Pin phiên bản model LLM (model cũ có thể bị nhà cung cấp tắt). | BC (TL 31.4), SL |
| Đăng nhập rườm rà | OTP, email xác thực, captcha, chặn IP lạ | Tài khoản test riêng, hoặc magic link "Vào demo" | SL |
| Va chạm dữ liệu giữa giám khảo | Cùng một tài khoản, một người xóa hay sửa dữ liệu demo của người khác | Dữ liệu tách theo phiên hoặc tài khoản, có nút "reset demo" | SL (đối thủ ShiftGen, FinResolve đã làm) |
| Lỗi trên điện thoại hoặc Safari | Giám khảo mở link từ PDF trên điện thoại | Test trên iOS Safari và Android Chrome | SL |
| Upload lớn hoặc chậm | Ảnh hay audio nặng, timeout serverless (Vercel có `maxDuration`) | Giới hạn kích thước, xử lý bất đồng bộ, hiện tiến trình | SL |
| LLM trả lời sai hoặc bịa ngay lần thử đầu | Giám khảo AI sẽ cố thử ca khó hoặc prompt injection | Bộ test đối kháng tiếng Việt. Từ chối an toàn. Giải thích có trích bằng chứng. | SL |

### 5.4 Chung kết

Các ý dưới đây là SL, trừ chỗ ghi chú khác.

- **Phân vai rõ:** một người nói câu chuyện, một người demo, một người trả lời kỹ thuật. Thể lệ bắt đủ thành viên có mặt (TL 15.3).
- **Demo live chỉ là phương án phụ:** slide phải tự đứng được khi mạng hội trường hỏng. Mang sẵn video offline. Hỏi BTC trước về mạng và màn hình.
- **Chuẩn bị Q&A** cho 7 giám khảo kỹ thuật (CTO, Head of AI & Data, Research Scientist, 2 người AI Engineering, Software Engineering, Head ITC):
  - đánh giá mô hình thế nào, trên dữ liệu nào, sai ở đâu;
  - độ trễ và chi phí mỗi request khi có hàng chục triệu người dùng;
  - bảo mật, quyền riêng tư dữ liệu (Luật BVDLCN 91/2025, xem tech-research);
  - khác gì với những gì MoMo đang có;
  - con người ở đâu trong vòng lặp;
  - nếu LLM sai thì người dùng mất gì.
- **Điểm sơ loại có được tính vào chung kết không:** không tìm thấy. Nên coi chung kết như một vòng mới.

---

## 6. Không xác minh được hoặc không tìm thấy

- Thời lượng thuyết trình và Q&A ở chung kết, có demo live không, điểm chung kết có kế thừa điểm sơ loại không.
- Rubric hay trọng số chi tiết. Cách gộp điểm của ≥ 3 giám khảo.
- BTC có cấp AWS Sandbox hay không, có bắt buộc dùng không (chỉ thấy trong 2 repo đối thủ).
- Giới hạn dung lượng file của form nộp bài (form yêu cầu đăng nhập Google nên chưa đọc được nội dung).
- Số đội đăng ký.
- Hồ sơ công khai của Nguyễn Đăng Phước, Nguyễn Tiến Đạt, Phạm Thành Trí. Danh tính hồ sơ LinkedIn của Nguyễn Tiến Huy. Hồng Trung Dũng quay lại MoMo khi nào. Ai đang giữ chức "Head of AI & Data" (site ghi hai người).
- Mùa trước của MoMo Tech Contest (có vẻ không có). Đội thắng của Generative AI Hackathon 2023. Sự kiện "Tech Day MoMo 2025 / H@cking Week".
- Post Facebook hoặc LinkedIn của các đội 2026 (không index được). Danh sách đối thủ ở mục 4 chỉ gồm repo GitHub công khai.
