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
  "coaching": { "coached": 0, "secrecy_requested": 0, "urgency_pressure": 0 } }
// response
{ "score": 91, "level": "CRITICAL",
  "reason_codes": ["MULE_PATTERN", "ON_CALL_DURING_TRANSFER", "HIGH_AMOUNT_RATIO"],
  "engine": "model", "model_version": "v1",
  "contributions": { "MULE_PATTERN": 1.8, "ON_CALL_DURING_TRANSFER": 1.2, "HIGH_AMOUNT_RATIO": 0.9 },
  "likely_scenario": { "code": "A1", "name": "Giả danh công an", "match": "high" } }
```
- `recent_to_recipient`: các giao dịch giữa người dùng và **cùng người nhận** trong 24h trước `at` (`out` = người dùng chuyển đi, `in` = người nhận chuyển tới).
- `topup_last_30m`: tổng tiền nạp vào ví trong 30 phút trước `at`.
- `coaching`: kết quả AI hỏi lại (gửi lại `/score` sau khi người dùng trả lời ở mức HIGH).
- `engine = "rules"` khi model không nạp được; hành vi phía `api/` giữ nguyên.

| `level` | Score | Hệ thống làm gì (logic ở `api/`) |
|---|---|---|
| `LOW` | 0–29 | Cho qua |
| `MEDIUM` | 30–59 | Cảnh báo + lý do |
| `HIGH` | 60–79 | Cảnh báo + gợi ý nút "Nhờ người thân kiểm tra" |
| `CRITICAL` | 80–100 | Giữ giao dịch (thời gian chờ) + **tự báo người thân** theo consent đã đặt trước |

### `POST /explain`
Request: `{ "reason_codes": [...] }` → Response: `{ "message": "..." }` (LLM chỉ diễn giải reason codes, không tự quyết rủi ro).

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
