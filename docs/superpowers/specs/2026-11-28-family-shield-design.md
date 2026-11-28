# Family Shield – Design

> Ngày: 28/11/2026 · Hạn nộp và đóng băng sản phẩm/slide: **03/12/2026**
> Nền research: `../momo-tech-contest/docs/research/family-shield-research.md` (bản sao nằm ngoài repo, xem mục 9).
> Nguyên tắc chung của team: **mọi thứ làm đơn giản nhất có thể, trừ AI.**

## 1. Mục đích và lý do

Người bị lừa chuyển tiền thường **tự tay chuyển** trong lúc bị dẫn dắt (theo MoMo, hơn 90% số tiền mất là nạn nhân tự chuyển; khoảng 50% nạn nhân trên MoMo là sinh viên dưới 22 tuổi). Kẻ gian luôn bắt nạn nhân "cắt liên lạc với gia đình", trong khi công an và NHNN khuyên "hỏi ý kiến người thân". Chưa có ví hay ngân hàng Việt Nam nào đưa người thân vào đúng lúc chuyển tiền.

Family Shield: **AI tự nhận ra người dùng đang bị dẫn dắt, và kéo người thân vào trước khi tiền đi.** Mạng lưới gia đình **hai chiều**: ai cũng có thể vừa được bảo vệ vừa bảo vệ người khác (con bảo vệ mẹ khỏi giả danh công an; mẹ bảo vệ con khỏi lừa "làm nhiệm vụ").

Cuộc thi là AI first, chấm 3 tiêu chí: Sáng tạo, Chất lượng & hoàn thiện, Tiềm năng tác động. Giám khảo tự dùng link sản phẩm và xem video ≤ 3 phút.

## 2. Mục tiêu, không làm, phản mục tiêu

**Mục tiêu**
- Mỗi giao dịch được AI chấm rủi ro tự động, người dùng không phải bấm gì.
- Bắt được 2 kiểu: (A) chuyển 1 lần số tiền lớn khi đang bị dẫn dắt; (B) chuỗi chuyển nhỏ tăng dần tới cùng người nhận mới (task scam).
- Ở CRITICAL: giữ giao dịch + tự báo người thân theo đồng ý đặt trước.
- Demo chạy được trên link công khai, có 2 cảnh theo 2 chiều.
- Có số đánh giá model (PR-AUC, tỷ lệ báo nhầm, chuỗi bị bắt ở lần thứ mấy) để đưa lên slide.

**Không làm (cho bản 03/12)**
- Xác thực thật (OTP, mật khẩu), mời người thân qua SMS, xác minh quan hệ gia đình.
- Bảng điều khiển lịch sử đẹp; chỉ cần danh sách đơn giản.
- Đọc cuộc gọi/tin nhắn thật; app native.
- Chuỗi chuyển tiếp người bảo vệ thứ 2 khi người đầu im lặng (báo tất cả người bảo vệ cùng lúc là đủ).

**Phản mục tiêu (làm được mà vẫn là thất bại)**
- Demo chỉ diễn một chiều → mất điểm mới chính.
- LLM tự quyết rủi ro hoặc bịa lý do không có trong reason codes.
- Câu trả lời "không" của người dùng khi AI hỏi lại làm **giảm** rủi ro (kẻ gian dặn nạn nhân trả lời "không").
- Người thân có quyền chặn hoặc tự giải phóng tiền của người khác.
- Link demo chết hoặc hết quota LLM khi giám khảo dùng.

## 3. Ràng buộc

- 3 người: AI (Tuấn), Backend (Diệp Lai), BA/UI-UX + Frontend (Thuỳ). Còn ~5 ngày.
- Không có dữ liệu thật của MoMo → dữ liệu tổng hợp.
- Web không đọc được trạng thái cuộc gọi → demo giả lập tín hiệu thiết bị; pitch nói rõ app thật lấy từ SDK (iOS CallKit, Android trạng thái cuộc gọi).
- Pháp lý (research mục pháp lý): đồng ý tách theo mục đích, không mặc định, rút lại được, có log; giữ lệnh có giới hạn thời gian và huỷ được ngay (TT 40/2024 Điều 28, TT 15/2024 Điều 6). Không gửi dữ liệu cá nhân thật cho LLM.
- Secrets trong `.env`, không commit.

## 4. Các phương án đã cân nhắc

| | Phương án | Kết quả |
|---|---|---|
| 1 | Chỉ luật (giao dịch + chuỗi) | Loại: giống ~12 đội khác, yếu ở tiêu chí AI |
| 2 | Luật trước, model sau | Loại: user chọn AI first |
| **3** | **Model ngay từ đầu** | **Chọn.** Bộ luật hiện có trong `risk/app/rules.py` giữ làm dự phòng khi model lỗi, gần như không tốn công |

Mô hình: **LightGBM** trên dữ liệu bảng (không dùng deep learning: dữ liệu bảng nhỏ, cần giải thích được, cần nhanh). Một model bắt cả 2 kiểu nhờ đặc trưng chuỗi; không làm model chuỗi riêng (LSTM/HMM).

## 5. Những gì đã quyết

### 5.1 Mạng lưới gia đình (đơn giản)
- Dữ liệu demo có sẵn qua `seed.py`: 1 gia đình gồm Mẹ (58t), Con đi làm (30t), Con sinh viên (20t). Quan hệ bảo vệ: Con đi làm và Con SV bảo vệ Mẹ; Mẹ bảo vệ Con SV.
- Mỗi người chọn **người bảo vệ mình** và bật/tắt **riêng cho từng người bảo vệ**: chia sẻ số tiền, chia sẻ tên người nhận (đã che), tự báo khi CRITICAL. Một màn hình đồng ý duy nhất, với người dùng mới mặc định **tắt** hết; mỗi lần bật/tắt ghi vào `consent_events` (ai, cho ai, mục gì, lúc nào). Thay `PUT /families/{id}/consent` bằng `PUT /protections/{protected_id}/{protector_id}`.
- **Gia đình demo có sẵn đồng ý đã bật** (seed), để video không mất thời gian bật; màn đồng ý vẫn mở xem được.
- Không đăng nhập thật: màn chọn "Tôi là…" trong demo.
- **Mỗi phiên trình duyệt có gia đình demo riêng**: lần đầu mở link → `POST /demo/sessions` tạo một gia đình mới từ seed và trả `family_id` (lưu trong URL/localStorage). Mọi bảng đã khoá theo `family_id`, SSE lọc theo `family_id`. "Reset" = tạo gia đình mới. Nhiều giám khảo dùng cùng lúc không đụng nhau.
- Đồng hồ giả lập theo phiên (mặc định 21:30) để `LATE_NIGHT` và chuỗi 24h không phụ thuộc giờ giám khảo mở link.

### 5.2 Mức rủi ro và hành động (logic ở `api/`)
| Mức | Điểm | Hành động |
|---|---|---|
| LOW | 0–29 | Cho qua |
| MEDIUM | 30–59 | Cảnh báo + lý do |
| HIGH | 60–79 | Cảnh báo + **AI hỏi lại** (5.4): phải trả lời 2–3 câu (vài chạm) thì nút "Tiếp tục" mới bật. Có nút "Nhờ người thân kiểm tra" (không bắt buộc). Không giữ giao dịch, nên trạng thái vẫn là `WARNED` |
| CRITICAL | 80–100 | Giữ giao dịch + tự báo tất cả người bảo vệ đã bật tự báo. Phản hồi người thân **chỉ để tham khảo**, vẫn phải chờ hết thời gian giữ. SCAM → màn cảnh báo mạnh hơn |

- Người dùng **huỷ được bất cứ lúc nào**; người dùng luôn là người quyết định cuối.
- Thời gian giữ: cấu hình `HOLD_SECONDS` (mặc định 900 = 15 phút; **demo đặt 60** để quay video). Màn hình nói "15 phút".
- Nếu AI hỏi lại làm điểm vượt 80 → chuyển sang CRITICAL ngay.

### 5.3 Chấm rủi ro (`risk/`, không lưu trạng thái)
`api/` gửi kèm lịch sử cần thiết; `risk/` chỉ tính và trả kết quả.

**Đặc trưng**
| Nhóm | Đặc trưng |
|---|---|
| Giao dịch | `amount`, `balance`, `amount_to_balance`, `hour`, `is_new_recipient`, `recipient_flagged` (danh sách cảnh báo giả lập) |
| Lịch sử người dùng | `amount_vs_user_median`, `days_since_first_tx_to_recipient` |
| Chuỗi (cặp user–người nhận, cửa sổ 24h) | `chain_len`, `growth_ratio`, `monotonic_frac`, `cum_out_to_balance`, `inbound_bait` (đã nhận tiền "hoa hồng" từ người nhận này) |
| Thiết bị (giả lập) | `on_call`, `remote_access_app`, `pasted_account` |
| AI hỏi lại | `coached`, `secrecy_requested`, `urgency_pressure` (0/1, chỉ có sau 5.4) |

**Model**
- LightGBM nhị phân, **monotone constraints** tăng cho: `on_call`, `remote_access_app`, `recipient_flagged`, `amount_to_balance`, `chain_len`, `growth_ratio`, `cum_out_to_balance`, `coached`, `secrecy_requested`, `urgency_pressure`.
- Xác suất → điểm 0–100 bằng hiệu chuẩn trên tập validation, sao cho LOW/MEDIUM/HIGH/CRITICAL có ý nghĩa ổn định.
- `final_score = max(model_score, rule_floor)`. `rule_floor` là các sàn cứng tối thiểu để không bao giờ bỏ sót ca hiển nhiên, ghi trong `risk/app/floors.py`:
  - `recipient_flagged` → ≥ 80.
  - `coached = 1` **và** có ít nhất 1 reason code rủi ro khác → ≥ 80. Đây là lời người dùng tự khai ("có người hướng dẫn"), LLM chỉ chuyển câu chữ thành tín hiệu; một mình `coached` không đủ đẩy lên CRITICAL.
- **Reason codes** từ SHAP (TreeExplainer): gộp đóng góp dương theo bảng ánh xạ đặc trưng → mã (`ON_CALL_DURING_TRANSFER`, `REMOTE_ACCESS_ACTIVE`, `NEW_RECIPIENT`, `HIGH_AMOUNT_RATIO`, `ESCALATING_CHAIN`, `FLAGGED_RECIPIENT`, `LATE_NIGHT`, `UNUSUAL_AMOUNT`, `COACHING_SIGNS`), lấy tối đa 3 mã.
- Model lỗi hoặc chưa có file model → dùng bộ luật hiện tại, trả `engine: "rules"`.
- Latency mục tiêu p95 < 100 ms trên máy demo.

### 5.4 AI hỏi lại (chỉ ở HIGH)
- LLM soạn 2–3 câu hỏi ngắn bằng tiếng Việt, dựa trên reason codes (ví dụ có `ON_CALL_DURING_TRANSFER` → "Có ai đang trên điện thoại yêu cầu bạn chuyển khoản không?"). Mỗi câu có nút Có/Không và ô gõ thêm.
- LLM chuyển câu trả lời thành `coached`, `secrecy_requested`, `urgency_pressure` (JSON theo schema, có validator).
- **Chỉ tăng, không giảm**: "Không" giữ nguyên điểm; gọi lại `/score` với tín hiệu mới.
- LLM lỗi hoặc hết quota → bộ câu hỏi cố định soạn sẵn, map nút Có → tín hiệu = 1.

### 5.5 Giải thích bằng LLM
- Mỗi reason code có câu template đã duyệt. LLM chỉ diễn đạt lại cho dễ hiểu với người lớn tuổi/sinh viên; validator kiểm tra không nhắc lý do ngoài danh sách, sai thì dùng template.
- Sinh trước và cache theo tổ hợp reason codes để giám khảo dùng không tốn quota.
- Không gửi tên, số điện thoại, số tài khoản cho LLM; chỉ gửi mã và số tiền làm tròn.

### 5.6 Dữ liệu tổng hợp và đánh giá
- Generator Python có seed: người dùng bình thường (người nhận quen, số tiền lognormal theo hồ sơ, `on_call` ~1%), tiêm kịch bản lừa theo `risk/data/scenarios.yaml`:
  - Giả danh công an/VNeID: đang gọi, người nhận mới, 50–100% số dư, 1–3 lần.
  - Task scam: nhận "hoa hồng" mồi, rồi 3–8 lần chuyển, mỗi lần ×1,5–3, cách nhau 5–60 phút.
  - Con cấp cứu: 20–100 triệu, khẩn cấp, người nhận mới.
  - Ca dễ nhầm (hard negatives): chuyển lớn cho người quen, trả học phí, đang gọi nhưng chuyển cho người thân quen.
- Chia train/test **theo người dùng** (không rò rỉ).
- Báo cáo `risk/reports/eval.md`: PR-AUC, recall và precision ở tỷ lệ cảnh báo 1–2%, tỷ lệ báo nhầm trên hard negatives, task scam bị bắt ở lần thứ mấy và số tiền đã mất trước đó, latency p50/p95. Kèm bảng so sánh model với bộ luật.
- Test pytest chạy toàn bộ `scenarios.yaml` (mỗi kịch bản phải ra đúng mức kỳ vọng).

### 5.7 Demo
- Màn `/demo`: 2 khung điện thoại cạnh nhau + bảng điều khiển giả lập tín hiệu thiết bị (đang gọi, app điều khiển từ xa) và nút "Reset".
- Cảnh 1: Mẹ đang nghe "công an", chuyển 50 triệu → CRITICAL, giữ → Con đi làm nhận thông báo → bấm "Lừa đảo" → Mẹ huỷ.
- Cảnh 2: Con SV làm "nhiệm vụ" (seed đã có khoản "hoa hồng" 50k từ người nhận này), chuyển 500k → 1,5tr → 4tr → lần 3 lên HIGH, AI hỏi lại, con trả lời "Có người hướng dẫn" → CRITICAL → Mẹ nhận thông báo → Con huỷ.
- Mức kỳ vọng từng bước, viết thành test kịch bản: cảnh 1 → CRITICAL ngay; cảnh 2: lần 1 LOW hoặc MEDIUM, lần 2 MEDIUM, lần 3 HIGH, sau hỏi lại CRITICAL. Generator có các phiên mẫu giống hệt cảnh demo để model học đúng; nếu model vẫn lệch thì chỉnh generator/hiệu chuẩn, **không** viết luật riêng cho demo.
- Hiển thị điểm, mức, reason codes và "engine: model".

## 6. Thay đổi contract

`POST /score` request thêm:
```json
{ "...": "các trường cũ",
  "recipient_flagged": false, "pasted_account": false,
  "user_median_amount": 300000,
  "recent_to_recipient": [{ "amount": 500000, "at": "2026-12-01T10:00:00Z", "direction": "out" }],
  "coaching": { "coached": 0, "secrecy_requested": 0, "urgency_pressure": 0 } }
```
Response thêm: `engine` (`model` | `rules`), `contributions` (đóng góp SHAP theo reason code, để hiển thị trong demo).

Mới: `POST /coach/questions` `{reason_codes}` → `{questions[]}` · `POST /coach/parse` `{questions, answers}` → `{coached, secrecy_requested, urgency_pressure}` (cả hai ở `risk/`).

`api/`: `POST /transfers/{id}/coach` nhận câu trả lời, gọi `risk/` để parse và chấm lại. `confirm` khi `HELD`: chỉ sau `hold_until` (bỏ điều kiện "khi người thân đã phản hồi").

## 7. Để lại cho người làm
- Siêu tham số LightGBM, cách hiệu chuẩn điểm, kích thước dataset.
- Prompt LLM cụ thể, nhà cung cấp LLM (gợi ý Claude Haiku 5.5 hoặc gemini flash-lite theo `tech-research.md`).
- Thiết kế UI chi tiết, thư viện frontend.
- Nơi deploy (theo gợi ý trong `tech-research.md`).

## 8. Thứ tự ưu tiên nếu trễ hạn
Không bao giờ cắt: model LightGBM + đặc trưng chuỗi, giữ giao dịch + tự báo người thân, 2 cảnh demo, các số chính trong `eval.md` (PR-AUC, recall theo kịch bản, báo nhầm). Cắt theo thứ tự:
1. AI hỏi lại: bỏ ô gõ tự do, chỉ giữ nút Có/Không với câu hỏi do LLM soạn.
2. Hiển thị `contributions` SHAP trên UI (vẫn giữ reason codes).
3. Ablation và biểu đồ reliability trong `eval.md`.
4. LLM diễn giải → dùng template đã duyệt.
5. Danh sách lịch sử.

## 8b. Câu hỏi còn mở
- Tên sản phẩm: có thêm hậu tố để tránh trùng với repo `vynntk24411-creator/family-shield` không?

## 9. Chi tiết AI, dữ liệu, đánh giá

Các con số dưới đây là **quyết định ban đầu của AI owner**, chỉnh được khi chạy thử; ghi lại để Backend/Frontend biết trước hình dạng dữ liệu.

### 9.1 Dữ liệu tổng hợp

**Quy mô:** 3.000 người dùng × 60 ngày ≈ 120.000 giao dịch; tỷ lệ giao dịch lừa ~1,5% (đủ hiếm để giống thực tế, đủ nhiều để train). Seed cố định → tái tạo được.

**Hồ sơ người dùng** (`users.parquet`): `user_id`, `age_group` (`45+` 40% · `18-22` 35% · `23-44` 25%), `median_amount`, `balance_start`, `n_known_recipients`, `active_hours`.

**Giao dịch** (`transactions.parquet`, 1 dòng = 1 lần chuyển):
| Cột | Ý nghĩa |
|---|---|
| `tx_id`, `user_id`, `recipient_id`, `ts` | Định danh, thời gian |
| `amount`, `balance_before` | Tiền |
| `is_new_recipient`, `recipient_flagged`, `inbound_from_recipient_24h` | Người nhận |
| `on_call`, `remote_access_app`, `pasted_account` | Thiết bị (giả lập) |
| `coached`, `secrecy_requested`, `urgency_pressure` | Chỉ có giá trị ở ~30% giao dịch HIGH (mô phỏng người dùng có trả lời AI hỏi lại); còn lại = 0 |
| `scenario` | `normal` · mã kịch bản ở 9.1b (`A1_fake_police`, `B1_task_scam`, `X1_online_kidnap`…) · `hard_negative_*` |
| `session_id`, `step` | Giao dịch thuộc phiên lừa nào, là bước thứ mấy |
| `label` | 1 nếu thuộc phiên lừa (mọi bước của task scam đều = 1, kể cả bước nhỏ đầu tiên) |

**Nhiễu có chủ đích** (để model không học vẹt):
- 1% giao dịch bình thường có `on_call = 1`; 3% có `pasted_account = 1`.
- 30% phiên giả danh **không** có `on_call` (kẻ gian chuyển sang nhắn tin) → kiểm tra model không phụ thuộc 1 tín hiệu.
- Hard negatives ≈ 3% giao dịch: chuyển lớn cho người quen, đóng học phí đầu kỳ, trả nợ bạn nhiều lần tăng dần, đang gọi nhưng chuyển cho người thân.

**Danh sách người nhận bị cảnh báo** (giả lập SIMO): 40% tài khoản lừa nằm trong danh sách (kẻ gian thay tài khoản liên tục nên không phải tất cả).

**Data card** `risk/data/DATA_CARD.md`: nguồn tham số của từng kịch bản (link research), giả định chưa có số liệu Việt Nam (khoảng cách thời gian task scam), giới hạn.

### 9.1b Thư viện kịch bản lừa đảo Việt Nam (nguồn cho generator)

Mỗi kịch bản là một mục trong `risk/data/scenarios.yaml` (thay bản 3 mục hiện tại), kèm `sources:` là link báo/cơ quan. Tham số lấy từ các vụ có thật trong research (`research_notes/.../vietnam_scams_signals.md`); chỗ nào chưa có số liệu ghi `assumption: true`. Số tiền trên ví bị giới hạn bởi hạn mức ví (giả định trần 100 triệu/tháng theo TT 40, **cần kiểm tra**), nên các vụ hàng tỷ được mô phỏng bằng nhiều lần chuyển hoặc nạp tiền từ ngân hàng rồi chuyển đi ngay.

**Nhóm A: người 45+**
| Mã | Kịch bản | Cách tiền đi | Tín hiệu sinh ra | Nguồn |
|---|---|---|---|---|
| `A1_fake_police` | Giả danh công an/viện kiểm sát: "liên quan rửa tiền, ma túy", bắt giữ bí mật, cắt liên lạc gia đình | Nạp tiền từ tiết kiệm/ngân hàng vào ví rồi chuyển ra trong 30 phút; 1–3 lần; 50–100% số dư | `on_call` 70%, người nhận mới, `topup_then_out`, chuyển buổi tối | [Báo Tin Tức](https://baotintuc.vn/thu-doan-gia-danh-cong-an-cao-buoc-rua-tien-van-khien-nhieu-nguoi-mat-tai-san-lon-post1403613.html), các vụ quầy ngân hàng 2026 ([Tuổi Trẻ](https://tuoitre.vn/nhan-vien-ngan-hang-phat-hien-bat-thuong-cuu-cu-ba-khoi-mat-200-trieu-dong-100261111100636405.htm)) |
| `A2_fake_vneid` | "Cập nhật VNeID/định danh mức 2": cài app giả có quyền trợ năng, bị điều khiển từ xa | 2–4 lần trừ tiền liên tiếp trong vài phút, có thể không có cuộc gọi | `remote_access_app`, chuỗi chuyển nhanh, người nhận mới | [Công an TP.HCM](https://congan.com.vn/vu-an/phong-chong-toi-pham-tren-khong-gian-mang/cuoc-goi-cap-nhat-vneid-bay-lua-dao-nguoi-cao-tuoi_199323.html), [VNBA](https://vnba.org.vn/vi/ngan-hang-ngan-chan-nguy-co-mat-tien-do-bi-lua-cai-app-gia-mao-15263.htm) |
| `A3_child_emergency` | "Con đang cấp cứu": giả giáo viên rồi giả nhân viên y tế, đòi viện phí gấp | 1 lần 20–100 triệu, ban ngày | `on_call`, người nhận mới, số tiền gấp nhiều lần trung vị | [VTV](https://vtv.vn/xa-hoi/tai-dien-lua-dao-phu-huynh-chuyen-tien-gap-vi-con-dang-cap-cuu-20241119114720115.htm), [Kenh14 07/2026](https://kenh14.vn/can-bo-khoa-cap-cuu-yeu-cau-chuyen-gap-100-trieu-de-cap-cuu-cho-con-gai-chi-ha-thi-vuon-sn-1982-lap-tuc-trinh-bao-cong-an-215260731123453226.chn) |
| `A4_invest_romance` | Đầu tư sàn ảo / quan hệ tình cảm qua Telegram, Zalo | Nhận "lãi" nhỏ trước, rồi nạp tăng dần trong nhiều ngày | `inbound_bait`, chuỗi dài nhiều ngày, người nhận mới | [Tiền Phong](https://svvn.tienphong.vn/50-nan-nhan-cua-lua-dao-tai-chinh-la-sinh-vien-duoi-22-tuoi-post1842753.tpo) |

**Nhóm B: sinh viên dưới 22**
| Mã | Kịch bản | Cách tiền đi | Tín hiệu sinh ra | Nguồn |
|---|---|---|---|---|
| `B1_task_scam` | "Việc nhẹ lương cao", làm nhiệm vụ, đánh giá sản phẩm | Lần 1: 100k–500k, nhận lại ×1,1 "hoa hồng"; lần 2–3: 1–5 triệu; rồi "tài khoản bị treo" đòi nạp thêm hàng chục triệu; vài giờ đến vài ngày; cùng 1 hoặc vài người nhận xoay vòng | `inbound_bait`, `chain_len`, `growth_ratio`, `cum_out_to_balance` | [Thanh Niên](https://thanhnien.vn/duoc-moi-lam-nhiem-vu-nhan-tien-mot-phu-nu-bi-lua-dao-hon-1-ti-dong-185240619152202899.htm), [BIDV](https://bidv.com.vn/bidv/ca-nhan/thong-bao/thay-doi-mang-luoi/canh-bao-lua-dao-lam-nhiem-vu-online-nhan-hoa-hong); khoảng thời gian `assumption: true` |
| `B2_fake_school_fee` | Học bổng, giấy báo nhập học, việc làm thêm giả: đòi "phí hồ sơ", "ký quỹ" | 1–2 lần, vài trăm nghìn đến vài triệu (`assumption: true`), mùa tháng 8–9 | Người nhận mới, giờ bình thường, tín hiệu yếu → ca khó | [Công an Lâm Đồng](https://congan.lamdong.gov.vn/canh-bao-cac-thu-doan-lua-dao-chiem-doat-tai-san-trong-mua-tuyen-sinh-nam-2026-N8709.aspx), [VTV 08/2026](https://vtv.vn/cong-an-canh-bao-hang-loat-chieu-lua-nham-vao-tan-sinh-vien-mua-nhap-hoc-10026080111470764.htm) |
| `B3_fake_police_student` | Giả công an với sinh viên: chuyển nhỏ trước, rồi đòi khoản lớn "chứng minh trong sạch" | ~1 triệu, rồi yêu cầu vượt số dư | `on_call`, bước nhảy số tiền lớn | [CafeF 10/2026](https://cafef.vn/mot-sinh-vien-suyt-mat-300-trieu-dong-de-chung-minh-trong-sach-188261001133622693.chn) |
| `B4_fake_friend` | Tài khoản Zalo/Facebook người quen bị chiếm, nhờ chuyển gấp | 1 lần 3–20 triệu | Người nhận mới dù "quen", gấp | [VnExpress](https://vnexpress.net/momo-dung-ai-quet-29-000-giao-dich-bat-thuong-moi-ngay-5078052.html) |

**Liên nhóm (điểm riêng của mạng gia đình)**
| Mã | Kịch bản | Cách tiền đi | Tín hiệu | Nguồn |
|---|---|---|---|---|
| `X1_online_kidnap` | "Bắt cóc online": sinh viên bị cô lập, ở trên Zoom 24/7; cha mẹ bị đòi tiền "chứng minh tài chính du học" hoặc "tiền chuộc" | Từ tài khoản **cha mẹ**: 100 triệu–1,2 tỷ, nhiều lần | Ở phía cha mẹ: người nhận mới, số tiền lớn, **thành viên khác trong gia đình vừa có cảnh báo** (`family_alert_24h`) | [Bộ Công an](https://bocongan.gov.vn/bai-viet/ngan-chan-vu-bat-coc-online-giai-cuu-sinh-vien-bi-lua-1-2-ty-dong-1791961413), [Dân Trí](https://dantri.com.vn/phap-luat/nam-sinh-o-tphcm-bi-bat-coc-online-nhom-lua-dao-doi-12-ty-dong-20261014131624639.htm) |

**Ca dễ nhầm kiểu Việt Nam** (hard negatives):
- Đóng học phí đầu kỳ (tháng 8–9, số tiền lớn, tới tài khoản trường đã từng chuyển).
- Cha mẹ gửi tiền hằng tháng cho con (định kỳ, cùng người nhận).
- Mừng cưới, phúng viếng (số tròn 500k–5 triệu, **người nhận mới**, cuối tuần).
- Chơi hụi/họ, trả góp cho người quen (định kỳ, số tiền tăng dần nhẹ).
- Mua hàng online lần đầu (vài trăm nghìn, người nhận mới).
- Đang gọi điện cho người nhà trong lúc chuyển tiền cho chính người nhà đó.

**Đặc trưng mới từ thư viện này:**
- `topup_then_out`: vừa nạp tiền vào ví rồi chuyển gần hết ra trong 30 phút.
- `rapid_debits`: số lần chuyển trong 10 phút.
- `family_alert_24h`: một thành viên khác trong gia đình vừa có cảnh báo HIGH/CRITICAL. Đây là đặc trưng chỉ mạng gia đình mới có. `api/` tính rồi gửi dạng 0/1, không gửi thông tin của người kia.
- Nội dung chuyển khoản không gửi sang `risk/` (PII). Nếu cần, `api/` chỉ gửi cờ `note_risky_keyword` (có chữ như "xác minh", "phong tỏa", "chứng minh tài sản", "phí kích hoạt").

**Dataset công khai dùng làm mẫu tham khảo** (lấy thống kê để hiệu chỉnh hành vi *bình thường*, không train trực tiếp, không đưa dữ liệu gốc vào repo):
| Dataset | Lấy gì | Giấy phép |
|---|---|---|
| Berka / PKDD'99 "Financial" (ngân hàng Séc thật, đã ẩn danh; [CTU repository](https://relational.fel.cvut.cz/dataset/Financial), [trang gốc](https://sorry.vse.cz/~berka/challenge/pkdd1999/berka.htm)) | Lịch sử giao dịch theo từng tài khoản: tần suất chuyển, khoản định kỳ, tỷ lệ chuyển cho người nhận quen, độ biến động số tiền | Chưa thấy giấy phép rõ ràng → chỉ lấy thống kê tổng hợp |
| PaySim ([paper EMSS 2016](https://msc-les.org/proceedings/emss/emss2016/emss2016_249.html), simulator GPL-3.0) | Phân phối số tiền và biến động số dư của mobile money theo giờ | Dataset Kaggle chưa xác minh |
| IBM TabFormer ([paper](https://arxiv.org/pdf/2011.01843.pdf)) | Chuỗi giao dịch thẻ theo từng user, nhịp giờ trong ngày | Chưa xác minh |
| AMLSim ([IBM, Apache-2.0](https://github.com/IBM/AMLSim)) | Cách tổ chức "tiêm" mẫu bất thường vào mạng giao dịch bình thường | Apache-2.0 |

Bỏ qua: J.P. Morgan synthetic payments (cấp phép theo từng dự án, không chuyển nhượng), IEEE-CIS (luật cuộc thi Kaggle), ULB creditcard (đặc trưng PCA, không giải thích được).

Cách dùng: `risk/data/calibrate.py` đọc bản tải về cục bộ (ngoài repo, đường dẫn trong `.env`), xuất `risk/data/normal_profile.json` (tham số lognormal số tiền, số giao dịch/ngày, tỷ lệ người nhận quen, phân bố giờ). Generator chỉ đọc file JSON này. Data card ghi rõ nguồn và việc quy đổi tiền tệ/thang đo sang VND.

### 9.2 Đặc trưng: một nguồn code duy nhất
`risk/app/features.py` là nơi **duy nhất** biến dữ liệu thô → vector đặc trưng. Generator dùng nó khi tạo tập train, service dùng nó khi chấm → không lệch giữa train và lúc chạy. `api/` chỉ gửi dữ liệu thô (giao dịch hiện tại + `recent_to_recipient` 24h + `user_median_amount`).

### 9.3 Model, điểm và ngưỡng
- Chia **theo người dùng**: train 70% · validation 15% · test 15%.
- Hiệu chuẩn xác suất bằng isotonic trên validation.
- Ngưỡng chọn trên validation theo **tỷ lệ cảnh báo trên giao dịch bình thường**: MEDIUM ≤ 3%, HIGH ≤ 1%, CRITICAL ≤ 0,2%. Điểm 0–100 nội suy tuyến tính từng đoạn sao cho các ngưỡng xác suất rơi đúng vào 30 / 60 / 80.
- Lưu cùng nhau trong `risk/models/v1/`: `model.txt`, `features.json`, `thresholds.json`, `metrics.json`. Response `/score` trả kèm `model_version`.
- Baseline để so: bộ luật hiện tại, Logistic Regression.

### 9.4 Bộ đánh giá
`risk/eval/run_eval.py` → `risk/reports/eval.md` (số liệu đưa lên slide):

| Nhóm | Chỉ số |
|---|---|
| Tổng thể | PR-AUC; recall và precision tại tỷ lệ cảnh báo 1% |
| Theo kịch bản | Recall riêng cho `impersonation`, `task_scam`, `emergency`; recall khi **không** có `on_call` |
| Task scam | Bị bắt (≥ HIGH) ở bước thứ mấy (trung vị); tiền đã mất trước khi bị bắt so với tổng nếu không bắt |
| Phiền người dùng | Tỷ lệ báo nhầm trên giao dịch bình thường và trên hard negatives, tách theo `age_group` |
| Ablation | Bỏ lần lượt nhóm thiết bị / chuỗi / AI hỏi lại → chỉ số giảm bao nhiêu (chứng minh từng lớp AI có giá trị) |
| So baseline | Bảng model vs luật vs Logistic Regression |
| Hiệu chuẩn | Biểu đồ reliability |
| Tốc độ | Latency p50 / p95 của `/score` |

**Test tự động (pytest, chạy trong CI):**
- Kịch bản vàng: mỗi mục trong `scenarios.yaml` phải ra đúng mức kỳ vọng.
- Thuộc tính (Hypothesis): tăng `on_call`, `amount_to_balance`, `chain_len`, `coached`… **không bao giờ làm giảm** điểm; câu trả lời "Không" của AI hỏi lại không làm giảm điểm.
- Ngưỡng tối thiểu để merge: recall CRITICAL+HIGH trên `impersonation` ≥ 90%, báo nhầm ≥ HIGH trên giao dịch bình thường ≤ 1%.

### 9.5 Đánh giá phần LLM
- **Giải thích:** sinh cho mọi tổ hợp ≤ 3 reason codes; validator kiểm tra (không nhắc mã ngoài danh sách, không có số tài khoản/tên, ≤ 2 câu); ghi tỷ lệ qua validator; người đọc duyệt tay 20 mẫu.
- **AI hỏi lại:** bộ 40 câu trả lời viết tay (có dấu/không dấu, trả lời lảng tránh, trả lời ngắn "ừ", "ko") kèm nhãn đúng; đo độ chính xác parse cho 3 tín hiệu. Mục tiêu ≥ 90%; dưới mức đó chuyển sang chỉ dùng nút Có/Không.
- Ghi số lần gọi LLM và giới hạn mỗi ngày để giám khảo dùng không hết quota.

### 9.6 Khử dữ liệu cá nhân (PII)

**PII trong hệ thống:** tên, số điện thoại, số tài khoản/ví và tên người nhận, quan hệ gia đình, tuổi, nội dung chuyển khoản, câu trả lời tự gõ ở AI hỏi lại.

**Nguyên tắc: mỗi bước chỉ nhận đúng thứ nó cần.**
| Chặng | Được nhận | Không bao giờ nhận |
|---|---|---|
| web → api | Đầy đủ (cần để chạy nghiệp vụ) | — |
| api → risk | `user_ref`, `recipient_ref` = HMAC-SHA256(`PII_SALT`, id); số tiền, số dư, thời gian, cờ tín hiệu | Tên, SĐT, số tài khoản, nội dung chuyển khoản |
| risk → LLM | Reason codes, số tiền làm tròn theo khoảng ("khoảng 50 triệu"), nhóm tuổi; câu trả lời tự gõ **sau khi qua `pii_scrub()`** | Mọi định danh, kể cả `*_ref` |
| api → người thân | Theo đồng ý: số tiền; tên người nhận che dạng `N*** V** A`; 4 số cuối tài khoản | Số tài khoản đầy đủ, nội dung chuyển khoản |
| Log, metrics | `*_ref`, mã, mức | PII thô |

**`pii_scrub()`** (`risk/app/pii.py`, chạy trước mọi lần gọi LLM với chữ người dùng gõ):
- Thay bằng nhãn: số điện thoại VN (`0`/`+84` + 9 số) → `[SĐT]`; dãy 8–19 chữ số → `[STK]`; CCCD 12 số → `[CCCD]`; email → `[EMAIL]`; URL → `[LINK]`.
- Tên người khó bắt bằng regex: che cụm chữ viết hoa đứng sau xưng hô (`anh`, `chị`, `chú`, `cô`, `em`, `ông`, `bà`) → `[TÊN]`; ô nhập có gợi ý "Đừng nhập tên hay số tài khoản".
- Cắt tối đa 200 ký tự.
- Payload gửi LLM dựng từ danh sách trường cho phép (whitelist), không truyền nguyên object.

**Kiểm thử:** unit test cho từng mẫu PII; property test (Hypothesis) chèn SĐT/STK ngẫu nhiên vào câu bất kỳ → đầu ra không còn dãy ≥ 8 chữ số; test hợp đồng: payload LLM chỉ chứa các key trong whitelist.

**Khác:** `PII_SALT` để trong `.env`. Dữ liệu demo đều là giả. Dùng gói LLM trả phí không dùng dữ liệu để train (free tier của Gemini có thể dùng dữ liệu, theo `tech-research.md`). Dataset tham khảo chỉ dùng thống kê tổng hợp.

### 9.7 Dữ liệu thật sau này (vòng phản hồi, cho phần pitch)
- Bảng `labels(tx_id, source, value, created_at)`; `source`: `relative_verdict` (SCAM/SAFE), `user_report` (Báo cáo lừa đảo), `confirmed_case`.
- Phản hồi người thân là **nhãn yếu** (người thân cũng có thể sai) → dùng trọng số thấp hơn `confirmed_case` khi train lại.
- Chỉ số sản phẩm cần đo khi chạy thật: tỷ lệ huỷ sau khi bị giữ, thời gian người thân phản hồi, tỷ lệ báo nhầm người dùng than phiền. Đây là slide "Cách chúng tôi sẽ đo".

## 10. Việc kèm theo
- Copy `family-shield-research.md` vào `docs/research/` của repo để cả team đọc.
- Cập nhật `docs/api-contract.md` và `docs/demo-script.md` theo mục 5–6 sau khi design được duyệt.
