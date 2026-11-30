# Family Shield – Design Spec

Ngày 28/11/2026 · Hạn nộp và đóng băng: 03/12/2026 · Nguyên tắc: mọi thứ tối giản, trừ AI.

## 0. Tóm tắt
Ví điện tử chấm rủi ro lừa đảo chuyển tiền tự nguyện (APP fraud) cho **mọi** giao dịch. Ở mức cao nhất, giao dịch bị giữ và người thân đã được đồng ý trước nhận thông báo. Mạng lưới gia đình **hai chiều**: mỗi thành viên vừa được bảo vệ vừa bảo vệ người khác. Lõi AI: LightGBM có ràng buộc đơn điệu, huấn luyện trên dữ liệu tổng hợp theo kịch bản lừa đảo Việt Nam; LLM chỉ diễn giải và hỏi lại.

## 1. Bài toán
- Giao dịch $x_t$ của người dùng $u$ tới người nhận $r$, kèm lịch sử $h_{u,r}$ (24h) và tín hiệu thiết bị $d_t$.
- Ước lượng $p_t = P(\text{scam} \mid x_t, h_{u,r}, d_t)$, quy đổi thành điểm $s_t \in [0,100]$ và mức $L_t$.
- Hành động $a_t = \pi(L_t, \text{consent}_u)$ do backend quyết định; người dùng luôn là người quyết định cuối.

Bối cảnh: >90% tiền mất trên MoMo do nạn nhân tự chuyển; ~50% nạn nhân là sinh viên <22 tuổi [R1]. Kẻ gian buộc nạn nhân cắt liên lạc gia đình [R2]; chưa có ví/ngân hàng Việt Nam nào đưa người thân vào lúc chuyển tiền [R3].

## 2. Giả thuyết cần kiểm chứng
| | Giả thuyết | Kiểm chứng bằng |
|---|---|---|
| H1 | Model vượt bộ luật về PR-AUC và recall ở cùng tỷ lệ cảnh báo | So sánh model / luật / Logistic Regression (§8) |
| H2 | Đặc trưng chuỗi bắt task scam sớm hơn | Bước bị bắt, ablation bỏ nhóm chuỗi |
| H3 | Tín hiệu thiết bị và hỏi lại tăng recall mà không tăng báo nhầm | Ablation từng nhóm |
| H4 | `family_alert_24h` giúp bắt kịch bản liên thành viên (X1) | Recall X1 có/không đặc trưng này |

## 3. Phạm vi
- **Làm:** chấm tự động; 2 kiểu lừa (một lần lớn; chuỗi tăng dần); giữ + tự báo ở CRITICAL; demo 2 chiều trên link công khai; báo cáo đánh giá.
- **Không làm:** xác thực thật, mời qua SMS, xác minh quan hệ, dashboard lịch sử, đọc cuộc gọi/tin nhắn thật, app native, chuyển tiếp người bảo vệ thứ 2.
- **Phản mục tiêu:** demo một chiều; LLM tự quyết rủi ro hoặc bịa lý do; câu trả lời "Không" làm giảm điểm; người thân chặn hoặc giải phóng tiền của người khác; link chết hoặc hết quota khi giám khảo dùng.

## 4. Ràng buộc
3 người (AI: Trường · Backend: Diệp Lai · BA/UI-UX: Thuỳ), ~5 ngày. Không có dữ liệu thật. Web không đọc được trạng thái cuộc gọi → giả lập, pitch nói rõ app thật lấy từ SDK. Pháp lý: đồng ý tách mục đích, không mặc định, rút lại được, có log [R4]; ví được quy định trường hợp tạm dừng giao dịch (TT 40/2024 Đ.28), phải dừng ngay khi khách đề nghị (TT 15/2024 Đ.6). Secrets trong `.env`.

## 5. Phương án
| Phương án | Kết quả |
|---|---|
| Chỉ luật | Loại: trùng ~12 đội, yếu về AI |
| Luật trước, model sau | Loại: ưu tiên AI first |
| **Model ngay từ đầu** | **Chọn.** Bộ luật hiện có giữ làm dự phòng (`engine: "rules"`) |

Không dùng deep learning hay model chuỗi riêng: dữ liệu bảng, cần giải thích, cần <100 ms; đặc trưng chuỗi đủ cho kiểu B.

## 6. Hệ thống
| Thành phần | Owner | Trách nhiệm |
|---|---|---|
| `web/` Next.js | Thuỳ | Hiển thị; `/demo` 2 khung điện thoại + bảng giả lập tín hiệu |
| `api/` FastAPI + PostgreSQL | Diệp Lai | Gia đình, bảo vệ, đồng ý, giao dịch, giữ/huỷ, SSE |
| `risk/` FastAPI | Trường | Đặc trưng, model, sàn luật, SHAP, LLM; không lưu trạng thái |

**Chính sách theo mức** (`api/`):
| $L_t$ | $s_t$ | Hành động |
|---|---|---|
| LOW | 0–29 | Cho qua |
| MEDIUM | 30–59 | Cảnh báo + lý do |
| HIGH | 60–79 | Bắt buộc trả lời hỏi lại (2–3 câu) trước khi "Tiếp tục"; nút nhờ người thân tuỳ chọn; trạng thái `WARNED` |
| CRITICAL | 80–100 | `HELD` trong `HOLD_SECONDS` (900; demo 60) + tự báo người bảo vệ đã bật; phản hồi người thân chỉ tham khảo; huỷ được bất kỳ lúc nào |

**Gia đình và đồng ý:** quan hệ bảo vệ có hướng, nhiều-nhiều. Đồng ý đặt theo cặp (người được bảo vệ, người bảo vệ) cho 3 mục: số tiền, tên người nhận (đã che), tự báo. Người mới mặc định tắt; mọi thay đổi ghi `consent_events`. Endpoint `PUT /protections/{protected_id}/{protector_id}`.

**Demo:** bảng giả lập tín hiệu có thêm công tắc "Thiết bị mới"; seed sẵn vài tài khoản nhận lừa (mới mở, nhiều người gửi, đã bị báo cáo). Seed 1 gia đình (Mẹ 58t; Con đi làm 30t, Con SV 20t bảo vệ Mẹ; Mẹ bảo vệ Con SV), đồng ý đã bật, chọn "Tôi là…". `POST /demo/sessions` tạo gia đình riêng cho mỗi phiên trình duyệt; SSE lọc theo `family_id`. Đồng hồ giả lập theo phiên (21:30).

## 7. Mô hình
**Đặc trưng** (một nguồn: `risk/app/features.py`, dùng chung cho train và chấm; ↑ = ràng buộc tăng đơn điệu):
| Nhóm | Đặc trưng |
|---|---|
| Giao dịch | `amount_to_balance`↑, `amount_vs_user_median`, `is_new_recipient`, `recipient_flagged`↑, `hour` |
| Chuỗi $(u,r)$, 24h | `chain_len`↑, `growth_ratio`↑, `monotonic_frac`, `cum_out_to_balance`↑, `inbound_bait`, `rapid_debits`↑ (10 phút), `topup_then_out`↑ (30 phút) |
| Người nhận (tổng hợp ở `api/`) | `recipient_account_age_days`, `recipient_unique_senders_24h`↑, `recipient_report_count`↑ |
| Thiết bị (giả lập) | `on_call`↑, `remote_access_app`↑, `pasted_account`, `new_device`↑ |
| Gia đình | `family_alert_24h`↑ (thành viên khác có HIGH/CRITICAL trong 24h; 0/1) |
| Hỏi lại | `coached`↑, `secrecy_requested`↑, `urgency_pressure`↑ |
| Nội dung | `note_risky_keyword`↑ (cờ do `api/` tính; nội dung không rời `api/`) |

**Bổ sung 29/11 (Task 3d/18):** hành vi người dùng so với lịch sử của chính họ (`amount_vs_user_p90`↑, `amount_vs_user_max`↑, `hour_outside_user_pattern`↑, `velocity_7d_vs_30d`, `new_recipient_rate_30d`, `dormant_then_large`↑; `api/` gửi `user_*` tính từ lịch sử trước `at`), `recipient_is_registered_org`↓ (trường học/merchant/tổ chức đã đăng ký), `recipient_risk`↑ (model thứ hai train trên nhãn AMLworld từ số người gửi, số người nhận, tỷ lệ chuyển tiếp). Thêm ràng buộc ↑ cho `amount_vs_user_median` và `is_new_recipient` (cả hai có hướng rõ; thiếu ràng buộc thì model học "lạ nhưng vô hại" từ ca dễ nhầm).

**Ước lượng:** LightGBM nhị phân → hiệu chuẩn isotonic trên validation → $p_t$. Ngưỡng chọn theo tỷ lệ cảnh báo trên giao dịch bình thường: MEDIUM ≤ 3%, HIGH ≤ 1% (đặt 0,5%), CRITICAL ≤ 0,2%; ngưỡng lấy trên điểm thô của model (đơn điệu với $p_t$), phân vị có trọng số theo tỷ lệ người nhận mới / tổ chức kiểu ví; $s_t$ nội suy tuyến tính từng đoạn để các ngưỡng rơi vào 30/60/80.

**Sàn luật:** $s_t = \max(s^{model}_t, s^{floor}_t)$, trong `risk/app/floors.py`:
- `recipient_flagged` → ≥ 80.
- `coached = 1` ∧ ≥ 1 reason code khác → ≥ 80.
- `recipient_report_count` ≥ 3 → ≥ 60.
- `recipient_account_age_days` < 7 ∧ `recipient_unique_senders_24h` ≥ 5 ∧ không phải tổ chức đã đăng ký với ví (mẫu tài khoản trung gian) → ≥ 80.

Đặc trưng người nhận chỉ là số tổng hợp do `api/` tính từ dữ liệu của chính ví; không gửi danh tính người gửi khác. Hard negative bổ sung: tiểu thương mới mở tài khoản, nhận tiền từ nhiều khách (tuổi tài khoản thấp, nhiều người gửi, số tiền nhỏ, không bị báo cáo).

**Giải thích:** SHAP TreeExplainer; đóng góp dương gộp theo bảng ánh xạ → tối đa 3 mã trong {`ON_CALL_DURING_TRANSFER`, `REMOTE_ACCESS_ACTIVE`, `NEW_RECIPIENT`, `HIGH_AMOUNT_RATIO`, `ESCALATING_CHAIN`, `FLAGGED_RECIPIENT`, `TOPUP_THEN_OUT`, `FAMILY_ALERT`, `LATE_NIGHT`, `UNUSUAL_AMOUNT`, `COACHING_SIGNS`, `NEW_RECIPIENT_ACCOUNT`, `MULE_PATTERN`, `REPORTED_RECIPIENT`, `NEW_DEVICE`}.

**Kịch bản giống nhất (29/11):** model multiclass LightGBM trên các dòng lừa (≥ 0,5 → high, 0,3–0,5 → medium), bảng luật dưới đây làm dự phòng.

**Tạo tác:** `risk/models/v2/{model.txt, features.json, thresholds.json, calibration.json, scenario_model.txt, metrics.json}` (v1 giữ để so sánh), `risk/models/recipient_v1/`; response trả `model_version`, `engine`. p95 < 100 ms.

**LLM** (không bao giờ quyết định rủi ro):
- *Diễn giải:* viết lại template đã duyệt theo mã; validator (chỉ mã trong danh sách, không định danh, ≤ 2 câu), lỗi → template; sinh trước và cache.
- *Hỏi lại (HIGH):* soạn 2–3 câu theo mã; parse trả lời → `coached`, `secrecy_requested`, `urgency_pressure` theo JSON schema; chỉ tăng; lỗi/hết quota → bộ câu cố định, nút Có → 1. Nếu $s_t$ mới ≥ 80 → CRITICAL.

### 7b. Trợ lý cho người thân (agent)
**Mục đích:** khi nhận cảnh báo, người thân hiểu **vì sao** giao dịch rủi ro và biết hỏi gì khi gọi kiểm tra, trước khi chọn Lừa đảo / An toàn / Chưa rõ.

**Kích hoạt:** người bảo vệ mở một yêu cầu xác minh (CRITICAL tự báo, hoặc HIGH khi người dùng nhờ).

**Đầu ra trên màn xác minh:**
1. *Vì sao rủi ro* (tự sinh, 2–3 câu): diễn giải reason codes + kịch bản giống nhất, ví dụ "Mẹ đang nghe điện thoại trong lúc chuyển gần hết số dư cho tài khoản mới mở 3 ngày. Mẫu này giống chiêu giả danh công an."
2. *Thẻ kịch bản:* tên kịch bản, dấu hiệu nhận biết, khuyến cáo chính thức, link nguồn (từ `scenarios.yaml`).
3. *Gợi ý khi gọi:* 3 câu hỏi kiểm tra theo kịch bản.
4. *Hỏi trợ lý:* ô chat để người thân hỏi thêm ("Có nên gọi cho mẹ ngay không?").

**Kịch bản giống nhất** (`likely_scenario`): `risk/` tính tất định từ reason codes và đặc trưng theo bảng luật (vd `ON_CALL_DURING_TRANSFER` + `HIGH_AMOUNT_RATIO` + `NEW_RECIPIENT` → A1; `ESCALATING_CHAIN` + `inbound_bait` → B1; `REMOTE_ACCESS_ACTIVE` → A2; `FAMILY_ALERT` → X1), kèm độ khớp. Không khớp → "Không rõ kịch bản", chỉ giải thích theo mã.

**Vòng agent:** LLM với tool **chỉ đọc**, tối đa 3 lượt gọi tool mỗi câu trả lời:
| Tool | Trả về |
|---|---|
| `get_alert(verification_id)` | Mức, điểm, reason codes, `likely_scenario`, số tiền (nếu được đồng ý), người nhận đã che, tổng hợp người nhận (tuổi tài khoản theo khoảng, số lần bị báo cáo) |
| `get_scenario_guide(code)` | Mô tả, dấu hiệu, khuyến cáo chính thức, nguồn |
| `get_call_script(codes, scenario)` | 3 câu hỏi kiểm tra |

**Giới hạn:**
- Chỉ đọc; không đổi trạng thái giao dịch, không thay người thân chọn phản hồi.
- Chỉ thấy dữ liệu trong phạm vi người được bảo vệ đã đồng ý chia sẻ cho người thân đó.
- Mọi câu khẳng định phải dựa trên kết quả tool; validator chặn câu nhắc mã hoặc kịch bản không có trong `get_alert`, lỗi → template.
- Câu hỏi ngoài chủ đề → từ chối ngắn. Nội dung chat qua `pii_scrub()`.
- Phần 1–3 sinh sẵn và cache theo (reason codes, kịch bản); chat là phần duy nhất gọi LLM trực tiếp. Lỗi/hết quota → hiện 1–3 từ template, ẩn chat.

### 7c. Thiết kế agent (bổ sung 29/11; chi tiết `.superpowers/sdd/2026-11-28-risk-ai/addendum-all.md` Phần C, D)
- **Runtime chung** `risk/app/agents/`: xác thực ngữ cảnh → perception → chọn skill → vòng tool chỉ đọc ≤ 3 → validator → template dự phòng → trace. Ba agent: `coach` (người được bảo vệ, mức HIGH), `guardian` (người thân), `aftercare` (sau khi đã chuyển).
- **Ngữ cảnh ký:** `api/` xác thực, kiểm tra quyền và đồng ý, lọc dữ liệu rồi ký `HMAC-SHA256(AGENT_CONTEXT_SECRET, canonical_json(ctx))`, hạn 15 phút; sai/hết hạn → 401. Tool chỉ đọc `ctx` đã ký. `risk/` không lưu trạng thái; lịch sử chat do `api/` gửi (≤ 6 lượt, phần cũ được tóm tắt), không có bộ nhớ dài hạn về cá nhân.
- **Prompt có phiên bản** (`prompts/<agent>.vN.md`, `AGENT_PROMPT_VERSION` để rollback); nội dung người dùng bọc `<untrusted_user_content>`. Validator: trích dẫn phải là id của tool trong lượt đó; không dãy ≥ 8 chữ số, số/đường dẫn ngoài knowledge, kết luận "an toàn"/"chắc chắn lừa đảo", kịch bản khác, số tiền khi chưa đồng ý, id hay mã kịch bản thô.
- **Perception:** chuẩn hoá teencode/không dấu (`data/vi_normalize.yaml`), ý định, `coached_cues`, hoảng loạn → skill `urgent_safety`, mơ hồ → hỏi lại 1 câu; xin gặp người thật / hoảng loạn / X1 → `escalated`.
- **Minh bạch:** lượt đầu có dòng "Mình là trợ lý AI của Family Shield, có thể sai…"; mọi phản hồi có `llm_mode: live|template|cap_reached`; nội dung chat không dùng để train; 👍/👎 qua `POST /agents/feedback`.
- **Ngân sách:** `gpt-6-luna`, `reasoning_effort=none`, timeout 4 s, cache theo (prompt_version, model, hash input), `LLM_DAILY_CAP`; mục tiêu p95 ≤ 3 s mỗi lượt.
- **Ngoài phạm vi 03/12 (hướng phát triển):** ảnh chụp tin nhắn và giọng nói, dashboard giám sát agent, A/B test prompt, tổng đài viên thật, xác minh quan hệ gia đình.

## 8. Dữ liệu
**Dữ liệu bán thật:** giao dịch bình thường là **giao dịch thật** của 4.500 tài khoản Berka (90 ngày cuối, đổi sang VND bằng hệ số chung để trung vị lệnh chuyển = 500.000 đ); đặc trưng người nhận lấy mẫu từ phân phối thực nghiệm của IBM AMLworld (§8.3); phiên lừa chèn vào ~1,5% người dùng; seed cố định. Chia 70/15/15 **theo người dùng**. Nhãn $y=1$ cho mọi bước của một phiên lừa; nhiễu nhãn 2%. Nhiễu: 1% giao dịch thường có `on_call`; 3% có `pasted_account`; 30% phiên A1 không có cuộc gọi; hard negatives ≈ 3%. Danh sách cảnh báo giả lập chứa 40% tài khoản lừa. Tài khoản nhận của kẻ gian: 60% mở dưới 7 ngày, nhận từ nhiều người gửi trong 24h, 30% đã bị báo cáo (`assumption: true`). Phiên lừa có `new_device` ở 15% (A2 cao hơn). Hạn mức ví giả định 100 triệu/tháng (TT 40, **cần kiểm tra**). Ghi `risk/data/DATA_CARD.md`.

**8.2 Thư viện kịch bản Việt Nam** (`risk/data/scenarios.yaml`, mỗi mục có `sources`; `*` = giả định chưa có số liệu):
| Mã | Kịch bản | Tham số | Tín hiệu | Nguồn |
|---|---|---|---|---|
| A1 | Giả công an/VKS: "rửa tiền, ma túy", giữ bí mật | Nạp từ tiết kiệm → chuyển ra ≤ 30 phút; 1–3 lần; 50–100% số dư | `on_call` 70%, `topup_then_out`, mới | [R2][R5] |
| A2 | VNeID giả, app có quyền trợ năng | 2–4 lần trừ trong vài phút | `remote_access_app`, `rapid_debits` | [R6][R7] |
| A3 | "Con đang cấp cứu" | 1 lần, 20–100 triệu | `on_call`, `amount_vs_user_median` | [R8] |
| A4 | Đầu tư sàn ảo, tình cảm | "Lãi" nhỏ trước; nạp tăng dần nhiều ngày | `inbound_bait`, chuỗi dài | [R9] |
| B1 | Làm nhiệm vụ, "việc nhẹ lương cao" | 100–500k, nhận lại ×1,1 → 1–5 triệu → "tài khoản bị treo" hàng chục triệu; giờ–ngày* | `inbound_bait`, `chain_len`, `growth_ratio` | [R10] |
| B2 | Học bổng, phí hồ sơ, việc làm thêm giả | 1–2 lần, vài trăm nghìn–vài triệu*; tháng 8–9 | Tín hiệu yếu (ca khó) | [R11] |
| B3 | Giả công an với sinh viên | ~1 triệu → yêu cầu vượt số dư | `on_call`, bước nhảy số tiền | [R12] |
| B4 | Zalo/Facebook người quen bị chiếm | 1 lần, 3–20 triệu | Mới, gấp | [R1] |
| X1 | "Bắt cóc online": con bị cô lập, cha mẹ chuyển tiền | Từ tài khoản cha mẹ, 100 triệu–1,2 tỷ, nhiều lần | `family_alert_24h`, mới, số tiền lớn | [R13] |

Hard negatives: học phí đầu kỳ (người nhận đã biết); tiền gửi con hằng tháng; mừng cưới/phúng viếng (số tròn, người nhận mới); hụi/họ (định kỳ, tăng nhẹ); mua online lần đầu; đang gọi cho người nhà trong khi chuyển cho chính người đó.

**Cập nhật 29/11 (theo Giả định 1 của plan):** cửa sổ Berka là **365 ngày** cuối (68.769 lệnh chuyển đi của 3.545 tài khoản); phiên lừa chèn vào 25% người dùng khi train (mặc định generator vẫn 1,5%; mức cảnh báo theo phân vị trên giao dịch thường nên recall/FPR không phụ thuộc tỷ lệ này); mỗi tín hiệu kỳ vọng của kịch bản bật theo xác suất riêng; Berka được bù để giống ví P2P bằng trọng số (20% người nhận mới, 20% tổ chức) và nhiễu (tiền qua lại, chia nhỏ, dán STK, nạp trước khi chuyển). AMLworld dùng cho fan-in, số người nhận, tỷ lệ chuyển tiếp và nhãn của model rủi ro người nhận; tuổi tài khoản vẫn tổng hợp vì AMLworld chỉ phủ ~18 ngày. Đầy đủ giả định: `risk/data/DATA_CARD.md`.

**8.3 Dataset công khai** (dữ liệu gốc để ngoài repo; Berka và AMLworld đã tải ngày 28/11/2026; PaySim, TabFormer chỉ tham khảo):
| Dataset | Dùng cho | Giấy phép |
|---|---|---|
| Berka / PKDD'99 [R14] | Giao dịch bình thường thật (4.500 tài khoản, 1.056.320 giao dịch) | Chưa rõ, dùng cho mục đích học thuật/cuộc thi |
| PaySim [R15] | Phân phối số tiền, biến động số dư (tham khảo) | Simulator GPL-3.0; dataset chưa xác minh |
| IBM TabFormer [R16] | Chuỗi theo user, nhịp giờ (tham khảo) | Chưa xác minh |
| AMLSim [R17] / IBM AMLworld HI-Small | Phương pháp tiêm mẫu; phân phối fan-in và tuổi tài khoản nhận (5.078.345 giao dịch, 5.177 rửa tiền) | Apache-2.0 / CDLA-Sharing-1.0 |

Loại: J.P. Morgan synthetic (giấy phép theo dự án), IEEE-CIS (luật cuộc thi), ULB (đặc trưng PCA).

## 9. Đánh giá
`risk/eval/run_eval.py` → `risk/reports/eval.md`. Tập test tách theo người dùng.
| Chỉ số | Định nghĩa |
|---|---|
| PR-AUC | Trên toàn tập test |
| Recall@1% | Recall khi ngưỡng cho 1% giao dịch bình thường bị cảnh báo |
| Recall theo kịch bản | Tỷ lệ phiên có ≥ 1 bước đạt ≥ HIGH, theo từng mã §8.2; riêng A1 không có cuộc gọi |
| Bước bị bắt (B1) | Trung vị chỉ số bước đầu tiên đạt ≥ HIGH; tiền đã mất trước bước đó / tổng phiên |
| FPR | Tỷ lệ ≥ HIGH trên giao dịch bình thường và trên hard negatives, theo nhóm tuổi |
| Ablation | Δ PR-AUC, Δ recall khi bỏ từng nhóm: thiết bị, chuỗi, gia đình, hỏi lại (H2–H4) |
| Baseline | Model vs luật vs Logistic Regression (H1) |
| Hiệu chuẩn | Biểu đồ reliability, Brier score |
| Latency | p50/p95 của `/score` |
| LLM | Tỷ lệ qua validator; độ chính xác parse trên 40 câu trả lời viết tay (có/không dấu, lảng tránh) |
| Trợ lý người thân | Trên 30 cảnh báo mẫu: tỷ lệ câu có căn cứ (mọi khẳng định khớp kết quả tool) = 100%; `likely_scenario` đúng so với nhãn kịch bản; từ chối đúng với 10 câu ngoài chủ đề / prompt injection |

**Cổng merge:** recall A1 ≥ 90%; FPR ≥ HIGH trên giao dịch bình thường ≤ 1%; parse LLM ≥ 90% (không đạt → chỉ dùng nút Có/Không).

**Test tự động:** kịch bản vàng (mỗi mục §8.2 và từng bước của demo ra đúng mức); property-based (Hypothesis): tăng đặc trưng ↑ không làm giảm $s_t$, trả lời "Không" không làm giảm $s_t$.

## 10. Dữ liệu cá nhân (PII)
Nguyên tắc tối thiểu hoá theo chặng:
| Chặng | Được nhận | Không nhận |
|---|---|---|
| web → api | Đầy đủ | — |
| api → risk | `user_ref`, `recipient_ref` = HMAC-SHA256(`PII_SALT`, id); số tiền, số dư, thời gian, cờ | Tên, SĐT, số tài khoản, nội dung chuyển khoản |
| risk → LLM | Mã, số tiền làm tròn, nhóm tuổi, trả lời đã qua `pii_scrub()` | Mọi định danh, kể cả `*_ref` |
| api → người thân | Theo đồng ý: số tiền, tên người nhận dạng `N*** V** A`, 4 số cuối | Số tài khoản đầy đủ, nội dung |
| Trợ lý → LLM | Kết quả tool (đã giới hạn theo đồng ý), câu hỏi của người thân đã qua `pii_scrub()` | Tên, SĐT, số tài khoản của cả hai bên |
| Log | `*_ref`, mã, mức | PII thô |

`pii_scrub()` (`risk/app/pii.py`): SĐT VN → `[SĐT]`; 8–19 chữ số → `[STK]`; CCCD 12 số → `[CCCD]`; email, URL; cụm viết hoa sau xưng hô (anh, chị, chú, cô, em, ông, bà) → `[TÊN]`; cắt 200 ký tự. Payload LLM dựng từ whitelist trường. Test: unit theo mẫu; property test chèn SĐT/STK ngẫu nhiên → đầu ra không còn dãy ≥ 8 chữ số; test whitelist. LLM dùng gói trả phí không train trên dữ liệu.

## 11. Thay đổi contract
- `POST /score` thêm: `recipient_flagged`, `recipient_account_age_days`, `recipient_unique_senders_24h`, `recipient_report_count`, `new_device`, `pasted_account`, `user_median_amount`, `recent_to_recipient[] {amount, at, direction}`, `topup_last_30m`, `family_alert_24h`, `note_risky_keyword`, `coaching {coached, secrecy_requested, urgency_pressure}`. Trả thêm: `engine`, `model_version`, `contributions`.
- `/score` trả thêm `likely_scenario {code, match}`.
- Mới ở `risk/`: `POST /coach/questions`, `POST /coach/parse`, `POST /assist/brief` (phần 1–3, cache), `POST /assist/chat`. Mới ở `api/`: `POST /transfers/{id}/coach`, `POST /demo/sessions`, `GET /verifications/{id}/assist`, `POST /verifications/{id}/assist/chat` (api kiểm tra quyền người bảo vệ và lọc theo đồng ý trước khi gọi `risk/`).
- `confirm` khi `HELD` chỉ sau `hold_until`.

- **Bổ sung 29/11:** `/score` nhận thêm `recipient_is_registered_org`, `recipient_unique_receivers_24h`, `recipient_passthrough_ratio`, `user_tx_count_7d/30d`, `user_amount_p90_90d`, `user_max_amount_90d`, `user_usual_hours`, `days_since_last_out`, `user_new_recipients_30d` (đều tuỳ chọn). Mới ở `risk/`: `POST /explain`, `POST /agents/feedback`; `/assist/*` nhận `{ctx, sig}` đã ký. Hợp đồng chuẩn: `docs/api-contract.md`.

## 12. Demo
- **Cảnh 1 (Con → Mẹ):** Mẹ đang gọi, chuyển 50 triệu tới tài khoản mở 3 ngày, đã nhận từ 8 người lạ trong 24h → CRITICAL (mã có `MULE_PATTERN`), giữ → Con đi làm nhận thông báo, trợ lý giải thích "giống chiêu giả danh công an" và gợi ý 3 câu hỏi → Con gọi, chọn "Lừa đảo" → Mẹ huỷ.
- **Cảnh 2 (Mẹ → Con):** Con SV đã nhận 50k "hoa hồng"; chuyển 500k (LOW/MEDIUM) → 1,5 triệu (MEDIUM) → 4 triệu (HIGH) → hỏi lại, trả lời "Có người hướng dẫn" → CRITICAL → Mẹ nhận thông báo → Con huỷ.
- Lệch mức kỳ vọng → chỉnh generator/hiệu chuẩn, không viết luật riêng cho demo.
- **Kết quả model v2 (29/11):** cảnh 1 → CRITICAL, A1; cảnh 2: 500k → MEDIUM, **1,5 triệu → CRITICAL** (đặc trưng chuỗi bắt task scam sớm hơn kịch bản – H2), 4 triệu → CRITICAL. Demo cảnh 2 giữ tiền ở bước 1,5 triệu; bước hỏi lại trình diễn ở bước 4 triệu (trả lời "Có" giữ CRITICAL). Demo gửi kèm lịch sử 90 ngày của persona (`risk/demo/scenes.json`).

## 13. Ưu tiên và câu hỏi mở
Không cắt: model + đặc trưng chuỗi, giữ + tự báo, 2 cảnh demo, các chỉ số chính. Cắt theo thứ tự: (1) ô gõ tự do khi hỏi lại; (2) ô chat của trợ lý người thân (giữ phần giải thích, thẻ kịch bản, gợi ý khi gọi); (3) hiển thị SHAP trên UI; (4) ablation và hiệu chuẩn; (5) LLM diễn giải → template; (6) danh sách lịch sử.

Còn mở: thêm hậu tố cho tên sản phẩm (trùng repo `vynntk24411-creator/family-shield`)?

Để lại cho người làm: siêu tham số, prompt, nhà cung cấp LLM, UI chi tiết, nơi deploy.

## Tài liệu tham khảo
- [R1] MoMo, phát biểu CEO 12/05/2026 — [VnExpress](https://vnexpress.net/momo-dung-ai-quet-29-000-giao-dich-bat-thuong-moi-ngay-5078052.html)
- [R2] [Báo Tin Tức – thủ đoạn giả danh công an](https://baotintuc.vn/thu-doan-gia-danh-cong-an-cao-buoc-rua-tien-van-khien-nhieu-nguoi-mat-tai-san-lon-post1403613.html)
- [R3] [Báo cáo research](../../research/family-shield-research.md)
- [R4] Luật 91/2025/QH15, NĐ 356/2025, NĐ 330/2026 (tổng hợp trong R3)
- [R5] [Tuổi Trẻ 11/2026](https://tuoitre.vn/nhan-vien-ngan-hang-phat-hien-bat-thuong-cuu-cu-ba-khoi-mat-200-trieu-dong-100261111100636405.htm)
- [R6] [Công an TP.HCM – VNeID giả](https://congan.com.vn/vu-an/phong-chong-toi-pham-tren-khong-gian-mang/cuoc-goi-cap-nhat-vneid-bay-lua-dao-nguoi-cao-tuoi_199323.html)
- [R7] [VNBA 08/2024 – app giả quyền trợ năng](https://vnba.org.vn/vi/ngan-hang-ngan-chan-nguy-co-mat-tien-do-bi-lua-cai-app-gia-mao-15263.htm)
- [R8] [VTV 2024](https://vtv.vn/xa-hoi/tai-dien-lua-dao-phu-huynh-chuyen-tien-gap-vi-con-dang-cap-cuu-20241119114720115.htm); [Kenh14 07/2026](https://kenh14.vn/can-bo-khoa-cap-cuu-yeu-cau-chuyen-gap-100-trieu-de-cap-cuu-cho-con-gai-chi-ha-thi-vuon-sn-1982-lap-tuc-trinh-bao-cong-an-215260731123453226.chn)
- [R9] [Tiền Phong](https://svvn.tienphong.vn/50-nan-nhan-cua-lua-dao-tai-chinh-la-sinh-vien-duoi-22-tuoi-post1842753.tpo)
- [R10] [Thanh Niên 06/2024](https://thanhnien.vn/duoc-moi-lam-nhiem-vu-nhan-tien-mot-phu-nu-bi-lua-dao-hon-1-ti-dong-185240619152202899.htm); [BIDV](https://bidv.com.vn/bidv/ca-nhan/thong-bao/thay-doi-mang-luoi/canh-bao-lua-dao-lam-nhiem-vu-online-nhan-hoa-hong)
- [R11] [Công an Lâm Đồng 2026](https://congan.lamdong.gov.vn/canh-bao-cac-thu-doan-lua-dao-chiem-doat-tai-san-trong-mua-tuyen-sinh-nam-2026-N8709.aspx); [VTV 08/2026](https://vtv.vn/cong-an-canh-bao-hang-loat-chieu-lua-nham-vao-tan-sinh-vien-mua-nhap-hoc-10026080111470764.htm)
- [R12] [CafeF 10/2026](https://cafef.vn/mot-sinh-vien-suyt-mat-300-trieu-dong-de-chung-minh-trong-sach-188261001133622693.chn)
- [R13] [Bộ Công an 10/2026](https://bocongan.gov.vn/bai-viet/ngan-chan-vu-bat-coc-online-giai-cuu-sinh-vien-bi-lua-1-2-ty-dong-1791961413)
- [R14] [CTU Relational – Financial](https://relational.fel.cvut.cz/dataset/Financial); [PKDD'99](https://sorry.vse.cz/~berka/challenge/pkdd1999/berka.htm)
- [R15] Lopez-Rojas et al., EMSS 2016 — [link](https://msc-les.org/proceedings/emss/emss2016/emss2016_249.html)
- [R16] Padhi et al., Tabular Transformers — [arXiv 2011.01843](https://arxiv.org/pdf/2011.01843.pdf)
- [R17] [IBM/AMLSim](https://github.com/IBM/AMLSim)
