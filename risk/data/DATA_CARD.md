# Data card – Family Shield `risk/` (bán thật / semi-real)

Không có nhãn lừa đảo của MoMo. Dữ liệu train/eval là **giao dịch ngân hàng thật** (Berka) + **phiên lừa đảo tổng hợp** theo 9 kịch bản Việt Nam có nguồn báo chí, chèn vào dòng thời gian thật của từng tài khoản. Mọi tham số không có nguồn được đánh dấu *giả định* (assumption). Dữ liệu gốc và dữ liệu sinh ra từng dòng **không commit**; chỉ commit số liệu tổng hợp và model.

## 1. Nguồn
| Nguồn | Dùng cho | Đã commit | Giấy phép |
|---|---|---|---|
| Berka / PKDD'99 (4.500 tài khoản, 1.056.320 giao dịch, 1993–1998) | Giao dịch bình thường thật: 68.769 lệnh chuyển đi trong 365 ngày cuối (3.545 tài khoản); lịch sử 90 ngày trước mỗi lệnh | Không | Chưa rõ, học thuật / cuộc thi |
| IBM AMLworld HI-Small (5.078.345 giao dịch, 5.177 rửa tiền) | Phân phối fan-in (số người gửi khác nhau/ngày), số người nhận khác nhau, tỷ lệ chuyển tiếp; nhãn cho model rủi ro người nhận | `data/aml_fanin.json`, `data/aml_recipient_joint.json` (phân phối đã lượng tử hoá), `models/recipient_v1/` | CDLA-Sharing-1.0 |
| Báo chí VN (nguồn trong `scenarios.yaml`, `case_bank.yaml`) | Tham số 9 kịch bản; 25 vụ thật làm tập test ngoài | Có (chỉ link + mã hoá) | Trích dẫn |

## 2. Biến đổi Berka
- Lệnh chuyển đi = `type=VYDAJ`, `operation=PREVOD NA UCET`; người nhận = `bank:account`; cửa sổ 365 ngày tính tới lệnh chuyển muộn nhất.
- Quy đổi tiền: một hệ số chung K sao cho trung vị lệnh chuyển trong cửa sổ = 500.000 đ (*giả định*: trung vị lệnh chuyển ví). Số dư trước lệnh = số dư sau + số tiền.
- Giờ trong ngày: Berka chỉ có ngày → lấy mẫu theo phân bố giờ hoạt động `HOUR_W` (*giả định*), giữ thứ tự Berka trong cùng ngày.
- Nhóm tuổi chủ tài khoản từ `birth_number` (nữ: tháng +50), tuổi tại năm cuối dữ liệu.
- Lịch sử người dùng (chỉ nhìn **trước** lệnh hiện tại, test chống rò rỉ): số lệnh 7/30 ngày, p90/max/trung vị 90 ngày, số ngày từ lệnh trước, số người nhận mới 30 ngày. Trung vị người dùng cũng chỉ từ lịch sử (sửa rò rỉ 29/11). Thiếu lịch sử → p90 = max = 1,16 × trung vị (đo trên Berka).
- Người nhận là tổ chức khi `k_symbol ∈ {SIPO, POJISTNE, UVER, LEASING}` (hoá đơn hộ gia đình, bảo hiểm, khoản vay, thuê mua) – dữ liệu thật.

## 3. Khác biệt Berka ↔ ví P2P và cách bù (đều là *giả định*)
| Hiện tượng trong Berka | Ví P2P | Cách bù |
|---|---|---|
| 0,9% lệnh chuyển cho người nhận mới (trả cho người nhận cố định) | nhiều hơn hẳn | Trọng số mẫu: dòng thường chuyển cho người nhận mới chiếm **20%** (train, isotonic, ngưỡng) |
| ~65% lệnh trả cho tổ chức (hoá đơn) | hoá đơn đi kênh khác | Trọng số: dòng thường trả cho tổ chức chiếm **20%** |
| 0% đối tác hai chiều | bạn bè chuyển qua lại | 5% (người quen) / 1% (người mới) có tiền vào từ cùng người trong 24h |
| 0% chuyển nhiều lần trong ngày cho cùng người | trả góp, chia tiền | 5% có 1–2 lệnh trước đó cho cùng người trong 24h |
| — | dán số tài khoản khi chuyển lần đầu | `pasted_account` 30% với người nhận mới, 2% với người quen |
| — | nạp tiền ngay trước khi chuyển | 15% có nạp trong 30 phút trước |
Nhiễu khác trên giao dịch thường: `on_call` 1% (spec), `new_device` 1%, `remote_access_app` 0,1%, `family_alert_24h` 0,5%, hỏi lại "Có" nhầm 0,1–0,5%, từ khoá nội dung 0,5%.

## 4. Phiên lừa (tổng hợp)
- Chèn vào 25% người dùng khi train (spec: ~1,5%; mặc định của `generate()` vẫn 1,5%). Mức cảnh báo dùng phân vị trên giao dịch thường nên recall/FPR không phụ thuộc tỷ lệ này; precision/PR-AUC thì có (xem eval.md).
- Kịch bản chọn theo nhóm tuổi (`MIX`, *giả định*); mỗi kịch bản có ≥ 1 phiên.
- Mỗi tín hiệu kỳ vọng của kịch bản bật theo xác suất riêng `p_signals` trong `scenarios.yaml` (0,4–0,8, *giả định*, A1 `on_call` 0,7 theo spec). 64% phiên lừa có ≤ 2 tín hiệu kỳ vọng.
- 50% phiên ở giờ quen của người dùng; 30% phiên có số tiền giống thường ngày của chính người dùng.
- B4: người nhận quen ở 60% phiên; A4: người nhận đã quen.
- Tài khoản nhận của kẻ gian: 60% mở < 7 ngày (spec), còn lại 7–3.650 ngày (thuê/mua tài khoản cũ, *giả định*); fan-in, số người nhận, tỷ lệ chuyển tiếp lấy mẫu từ ngày-tài-khoản rửa tiền của AMLworld; 30% đã bị báo cáo, 40% nằm trong danh sách cảnh báo (spec); không bao giờ là tổ chức.
- Hỏi lại / từ khoá ở phiên lừa: `coached` 10%, `secrecy` 10%, `urgency` 15%, từ khoá 10%, xuất hiện từ một bước ngẫu nhiên (*giả định*).
- Câu "Ai đang yêu cầu bạn chuyển khoản này?" (`caller_identity`, cùng bước với hỏi lại): **50%** nạn nhân chọn đúng vai kẻ gian xưng (A1/A2/B3 → cơ quan nhà nước, A3/X1 → người báo tin về người thân, B4 → người quen nhắn tin, A4/B1/B2 → việc làm/đầu tư), còn lại chọn "khác" (*giả định*: bị dặn giấu). RNG riêng theo phiên nên dữ liệu của model rủi ro không đổi. Chỉ model kịch bản dùng; mức cải thiện đoán kịch bản phụ thuộc trực tiếp vào tỷ lệ 50% này.
- Thiết bị mặc định: `new_device` 15% (spec; A2 30%), `pasted_account` theo kịch bản.
- 20 phiên mô phỏng mỗi cảnh demo (spec §12), gán mã A1 / B1.
- Nhiễu nhãn: 2% dòng lừa → 0, 0,02% dòng thường → 1.

## 5. Ca dễ nhầm (hard negatives, ≈ 3% số dòng, nhãn 0, trọng số ×3 khi train)
N1 học phí · N2 tiền gửi con hằng tháng · N3 mừng cưới/phúng viếng · N4 hụi · N5 mua online lần đầu · N6 tiểu thương mới mở tài khoản.
- Người nhận là tổ chức đã đăng ký: N1 90%, N5 50%, N6 60%, N4 10% (*giả định*).
- N2, N4 lặp lại: lịch sử 90 ngày đã có khoản tương tự.
- 30% là biến thể "có tín hiệu rủi ro" (1–2 trong: 22–23h, đang gọi, dán STK, thiết bị mới); N1 30% chuyển vào tài khoản mới của trường. Cổng FPR ≤ 20% chỉ áp cho **ca gốc**; biến thể chỉ báo cáo.

## 6. Chia tập
Theo người dùng, seed 42: 70/15/15. Holdout = 15% cuối, đóng băng ở `eval/holdout_users.json`, chỉ chạy một lần ở cuối Task 5. Dev = CV 3 phần theo người dùng trên 85% còn lại.

## 7. Giới hạn đã biết
- Berka là ngân hàng Séc 1993–1998, không phải ví VN; mọi bù trừ ở §3 là giả định.
- Tín hiệu thiết bị và hỏi lại là giả lập.
- Phiên lừa do generator sinh: recall trên phiên tổng hợp là cận trên; bộ ca thật (25 vụ, mã hoá bảo thủ) và biến thể kẻ gian thích nghi là kiểm chứng ngoài.
- Model người nhận AMLworld: 3 trường serving chỉ hơn fan-in rất ít (PR-AUC 0,0139 vs 0,0122, tỷ lệ nền 0,0027); "tuổi xuất hiện" cho 0,14 nhưng là sản phẩm của cửa sổ 18 ngày của bộ mô phỏng nên không dùng.
- Không dùng nội dung chat để train (spec §13 addendum-all D); chỉ phản hồi có cấu trúc của người thân, theo đồng ý.
