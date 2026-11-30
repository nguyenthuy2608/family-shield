# API Contract (v0 – chốt ngày 1)

Format chung: JSON, tiền tính bằng VND (integer), thời gian ISO 8601.

## Risk service (`risk/`, owner: AI)

### `POST /score` (v1)
`api/` gửi dữ liệu thô; `risk/` tự tính đặc trưng (`risk/app/schemas.py` là nguồn chuẩn). Bắt buộc: `at`, `amount`, `balance`; các trường khác có mặc định an toàn. Không gửi tên, SĐT, số tài khoản hay nội dung chuyển khoản.
```json
// request – cảnh 1 của demo
{ "at": "2026-12-01T21:30:00+07:00",
  "amount": 48500000, "balance": 50000000, "user_median_amount": 800000,
  "is_new_recipient": true, "recipient_flagged": false,
  "recipient_account_age_days": 3, "recipient_unique_senders_24h": 8, "recipient_report_count": 0,
  "on_call": true, "remote_access_app": false, "pasted_account": true, "new_device": false,
  "family_alert_24h": false, "note_risky_keyword": false, "topup_last_30m": 0,
  "recent_to_recipient": [ { "amount": 500000, "at": "2026-12-01T20:10:00+07:00", "direction": "out" } ],
  "coaching": { "coached": 0, "secrecy_requested": 0, "urgency_pressure": 0, "caller_identity": null } }
// response
{ "score": 91, "level": "CRITICAL",
  "reason_codes": ["MULE_PATTERN", "ON_CALL_DURING_TRANSFER", "HIGH_AMOUNT_RATIO"],
  "engine": "model", "model_version": "v2",
  "contributions": { "MULE_PATTERN": 1.8, "ON_CALL_DURING_TRANSFER": 1.2, "HIGH_AMOUNT_RATIO": 0.9 },
  "likely_scenario": { "code": "A1", "name": "Giả danh công an", "match": "high" },
  "counterfactuals": ["Nếu tự nhập số tài khoản thay vì dán từ tin nhắn, rủi ro còn CRITICAL (87 điểm).", "Nếu không đang nghe điện thoại, rủi ro còn CRITICAL (89 điểm)."] }
```
- `counterfactuals` (Task 19, chỉ khi HIGH/CRITICAL, tối đa 2 câu, có thể `null`): tắt từng tín hiệu người dùng tự đổi được (đang gọi, app điều khiển từ xa, dán STK) rồi chấm lại; điểm phản thực tế không bao giờ cao hơn điểm gốc. `api/` chuyển vào `ctx.data.counterfactuals` cho trợ lý.
- Mọi thời gian được đọc theo giờ Việt Nam: không có múi giờ → coi là +07:00; có múi giờ (vd `Z`) → đổi về +07:00.
- `recent_to_recipient`: các giao dịch giữa người dùng và **cùng người nhận** trong 24h trước `at` (`out` = người dùng chuyển đi, `in` = người nhận chuyển tới).
- `topup_last_30m`: tổng tiền nạp vào ví trong 30 phút trước `at`.
- `coaching`: kết quả AI hỏi lại (gửi lại `/score` sau khi người dùng trả lời ở mức HIGH). `caller_identity` (tuỳ chọn): `other|authority|relative_news|acquaintance|job_invest` — **chỉ** dùng để đoán kịch bản, không vào điểm rủi ro.
- `engine = "rules"` khi model không nạp được; hành vi phía `api/` giữ nguyên.
- `model_version`: hiện là `"v2"` (`risk/models/v2/`).

**Trường tuỳ chọn thêm ở v2 (29/11)** – thiếu thì `risk/` coi là "không biết" và dùng giá trị trung tính / suy từ `user_median_amount`:

| Trường | Kiểu | Ý nghĩa (`api/` tính từ dữ liệu của chính ví, trước thời điểm `at`) |
|---|---|---|
| `recipient_is_registered_org` | bool | Người nhận là trường học / merchant / tổ chức đã đăng ký với ví (giảm rủi ro) |
| `recipient_under_review` | bool | Kết quả `/blacklist/check` có `under_review` (đang xác minh): tính như 1 báo cáo, không bật sàn |
| `recipient_unique_receivers_24h` | int | Số tài khoản khác nhau mà **người nhận** đã chuyển tiền đi trong 24h (Task 18) |
| `recipient_passthrough_ratio` | float 0–1 | Tỷ lệ tiền người nhận đã chuyển đi trên tiền nhận vào trong 24h (Task 18); thiếu → 0 (model rủi ro người nhận gần như không đóng góp) |
| `user_tx_count_7d`, `user_tx_count_30d` | int | Số lệnh chuyển đi của người dùng trong 7 / 30 ngày trước |
| `user_amount_p90_90d`, `user_max_amount_90d` | int (VND) | Phân vị 90 và mức lớn nhất của lệnh chuyển đi trong 90 ngày trước |
| `user_usual_hours` | [int, int] | Khoảng giờ người dùng hay chuyển, ví dụ `[8, 22]` (cho phép vắt qua nửa đêm, `[20, 2]`) |
| `days_since_last_out` | int | Số ngày kể từ lệnh chuyển đi gần nhất |
| `user_new_recipients_30d` | int | Số người nhận mới trong 30 ngày trước |
| `user_age_group` | "18-22" \| "23-44" \| "45+" (tuỳ chọn) | Nhóm tuổi người chuyển; **chỉ** dùng để đoán kịch bản giống nhất (vd sinh viên ↔ giả công an với sinh viên), không vào điểm rủi ro. Không gửi → kịch bản đoán kém hơn |

Demo: gửi các trường này cho từng persona (giá trị mẫu trong `risk/demo/scenes.json` → `personas`). Không gửi thì bước 500k của cảnh 2 có thể lên HIGH vì `risk/` không biết mức chuyển quen của người dùng.

| `level` | Score | Hệ thống làm gì (logic ở `api/`) |
|---|---|---|
| `LOW` | 0–29 | Cho qua |
| `MEDIUM` | 30–59 | Cảnh báo + lý do |
| `HIGH` | 60–79 | Cảnh báo + gợi ý nút "Nhờ người thân kiểm tra" |
| `CRITICAL` | 80–100 | Giữ giao dịch (thời gian chờ) + **tự báo người thân** theo consent đã đặt trước |

### `POST /explain`
Request: `{ "reason_codes": [<= 3 mã], "audience": "user" | "guardian" }` → Response: `{ "message", "reason_codes", "source": "cache|llm|template", "llm_mode": "live|template|cap_reached" }`. Mã lạ hoặc > 3 mã → 422. Lời giải thích sinh sẵn cho mọi tổ hợp (`risk/data/explain_cache.json`); LLM chỉ diễn giải, không quyết rủi ro.

### `POST /coach/questions` (mức HIGH)
Request `{ "reason_codes": [...] }` → `{ "questions": [ { "id", "text", "field": "coached|secrecy_requested|urgency_pressure" } x3 ], "who_question": { "id": "who", "text": "Ai đang yêu cầu bạn chuyển khoản này?", "options": [ { "id", "text" } x5 ] }, "disclaimer" }`. Mọi câu Có/Không đặt sao cho "Có" = rủi ro hơn. `who_question` là câu chọn 1 trong 5 (UI: 5 nút), không làm tăng/giảm rủi ro; chỉ giúp đoán kịch bản (thử trên dev: đúng kịch bản 72,7% → 81,6% với giả định 50% nạn nhân trả lời thật).

### `POST /coach/parse`
Request `{ "answers": [ { "question_id", "button": "yes|no|none", "text"?: "..." (≤ 500 ký tự) } | { "question_id": "who", "choice": "<option id>" } ] (≤ 9) }` → `{ "coaching": {coached, secrecy_requested, urgency_pressure, caller_identity?}, "llm_mode", "cues", "disclaimer" }` (`caller_identity` chỉ có khi đã trả lời câu "who"; choice lạ → 422). Kết quả = OR của nút bấm, luật và LLM; chỉ tăng. `api/` gửi `coaching` vào `/score` lần nữa (≥ 80 → CRITICAL). `api/` (`POST /transfers/{id}/coach`) lọc PII trước khi gửi `text`.

### `POST /assist/brief`, `POST /assist/chat` (người thân; ngữ cảnh ký)
Body chung `{ "ctx": {case_id, role: "guardian", ctx_version, exp, data}, "sig": HMAC-SHA256(AGENT_CONTEXT_SECRET, canonical_json(ctx)) }` – `canonical_json` = JSON sort keys, separators `(",", ":")`, `ensure_ascii=False`. `exp` = unix time, +15 phút (tối đa +16 phút, dư 60 giây lệch đồng hồ). Sai chữ ký, hết hạn, `exp` quá xa hoặc sai `role` → **401**; chữ ký đúng nhưng sai kiểu (`data` không phải object, `amount`/`minutes_since`/`score` không phải số, `likely_scenario` không phải object, `exp` không phải số) → **422**. Mã kịch bản lạ → coi như chưa rõ kịch bản.
- `data` (đã lọc theo đồng ý ở `api/`): `level, score, reason_codes, likely_scenario {code, match}, relation` ("mẹ của bạn"), `status` (HELD|WARNED|CANCELLED|RELEASED|CONFIRMED), tuỳ chọn `amount` (chỉ khi được đồng ý), `recipient_masked`, `recipient_summary {account_age, report_count}`, `hold_until`, `counterfactuals`, `blacklist_source`.
- `brief` → `{ why, scenario_card {code, name, signs, advice, sources} | null, call_script [3], what_if [≤ 2 câu phản thực tế từ `data.counterfactuals`], cited, llm_mode, disclaimer, chat_enabled }`.
- `chat` thêm `question` (≤ 2000 ký tự), `history: [ {role: "user|assistant", text, ctx_version?} ]` (≤ 50 lượt của ca này; sai kiểu → 422; `risk/` coi toàn bộ history là dữ liệu không tin cậy) → `{ answer, cited, suggested_actions, skill, prompt_version, model, llm_mode, escalated, knowledge_version, trace_id, disclaimer (lượt đầu) }`.
- Rate limit theo người/ca do `api/` áp (đề xuất 20 câu hỏi/ca/giờ); `risk/` có `LLM_DAILY_CAP`.

### `POST /blacklist/check` (Task 15)
`api/` chuẩn hoá định danh người nhận (STK → `<MÃ NH>:<số>`, ví/SĐT → `+84…`), băm `HMAC-SHA256(PII_SALT, định danh)` (spec §10; cùng `PII_SALT` ở `api/` và `risk/`) rồi mã base64url không padding, gửi `{ "identifiers": ["<hash>", ...] }` (≤ 20). Response `{ "flagged": bool, "under_review": bool, "matches": [ {kind, source, source_url, status: "scam"|"verifying", listed_at} ] }`.
- `flagged` → gửi `recipient_flagged: true` vào `/score` (sàn ≥ 80); `under_review` → `recipient_under_review: true` (tính như 1 báo cáo, mã `REPORTED_RECIPIENT`, không bật sàn).
- Nguồn hiển thị: `/explain` nhận thêm `blacklist_source` (vd `matches[0].source`) → câu "Tài khoản nhận nằm trong danh sách cảnh báo (nguồn: …)"; ngữ cảnh trợ lý nhận `data.blacklist_source {source, status}`.
- Danh sách chỉ lưu hash (`risk/data/blacklist.yaml`, đổi được bằng `BLACKLIST_PATH`); mục demo có `source: demo` và được băm bằng salt demo công khai `family-shield-demo-salt` (dùng khi chưa đặt `PII_SALT`) — production đặt `PII_SALT` bí mật và tạo danh sách riêng bằng `data/blacklist_add.py`.

### `POST /aftercare/plan`, `POST /aftercare/chat` (Task 17 – sau khi đã chuyển; ngữ cảnh ký như `/assist/*`)
`ctx.role` = `"protected"` (người đã chuyển) hoặc `"guardian"` (role khác → 401); `ctx.data`: `amount` (nếu được đồng ý), `minutes_since` (số phút kể từ khi chuyển), `likely_scenario {code, match}`, `relation`, `status` ("TRANSFERRED"), `reason_codes`.
- `plan` → `{ steps: [ {order, id, action, why, deadline_hint, contact? {name, phone, note}, source_url} ], share_with_guardians, escalated, llm_mode, disclaimer }`. < 30 phút → bước đầu là liên hệ ví; X1 → nhà trường + công an trước; ≥ 50 triệu hoặc X1 → `escalated`.
- `chat` (thêm `question`, `history`) → giống `/assist/chat`; chỉ đọc số liên hệ có trong `risk/data/aftercare.yaml` (đã xác minh nguồn), tin nhắn cho người thân chỉ là bản nháp.

### `POST /protection/suggest` (Task 16)
Request `{ "member": {age_group: "45+|23-44|18-22", role}, "history_stats": {median_amount, transfers_per_month?, recurring_recipients?, new_recipients_per_month?}, "recent_history"?: [ScoreRequest, ...] (≤ 200, lịch sử chuyển của chính người đó) }` (sai kiểu → 422) → `{ hold_minutes, auto_notify_level: "HIGH"|"CRITICAL", notify_min_amount, chain_alert, reasons: [...], expected_false_alerts_per_month, message, llm_mode }`. Luật nền theo nhóm tuổi; có `recent_history` thì chấm lại lịch sử bằng model và chèn thử phiên lừa để chọn cài đặt (≤ 1 báo nhầm/tháng, giữ ≥ 95% recall). Chỉ là **gợi ý**; người được bảo vệ chọn và đồng ý.

### `POST /agents/feedback`
`{ "trace_id", "rating": "up|down", "reason"? }` → `{ "ok": true }` (`{ "ok": false }` nếu không ghi được, vd filesystem chỉ đọc); `risk/` ghi không kèm PII.

## API service (`api/`, owner: Backend)

| Method | Path | Mô tả |
|---|---|---|
| POST | `/families` | Tạo nhóm gia đình |
| POST | `/families/{id}/invites` | Mời người thân `{ phone, relation }` |
| POST | `/invites/{id}/accept` | Người thân chấp nhận |
| PUT | `/families/{id}/consent` | Quyền chia sẻ + luật tự báo khi `CRITICAL` + thời gian chờ (phút) |
| POST | `/transfers` | Tạo giao dịch → gọi `/score` |
| POST | `/transfers/{id}/ask-family` | Người dùng chủ động nhờ người thân (MEDIUM/HIGH) → tạo verification |
| POST | `/transfers/{id}/confirm` | Người dùng tiếp tục |
| POST | `/transfers/{id}/cancel` | Người dùng huỷ |
| POST | `/verifications/{id}/respond` | Người thân phản hồi `{ verdict: SCAM \| SAFE \| UNSURE }` |
| GET | `/events?user_id=` | SSE realtime cho web |
| GET | `/history?user_id=` | Lịch sử cảnh báo |

### `POST /transfers` response
```json
{ "id": "tx_1", "status": "HELD", "risk": { "score": 85, "level": "CRITICAL", "reason_codes": [] },
  "suggest_family": true, "hold_until": "2026-12-01T10:15:00Z", "verification_id": "vf_1" }
```
`status`: `ALLOWED` (LOW) · `WARNED` (MEDIUM, HIGH) · `HELD` (CRITICAL) · `CONFIRMED` · `CANCELLED`

- `suggest_family`: `true` khi HIGH hoặc CRITICAL → UI hiện nút nhờ người thân.
- `verification_id`: có ngay khi CRITICAL và consent bật tự báo; các mức khác chỉ có sau `ask-family`.
- `HELD`: chỉ `confirm` được sau `hold_until` hoặc khi người thân đã phản hồi; `cancel` được bất cứ lúc nào. Người dùng vẫn là người quyết định cuối cùng.

### SSE events
`verification.requested` (tới người thân) · `verification.responded` (tới người được bảo vệ) · `transfer.updated`
