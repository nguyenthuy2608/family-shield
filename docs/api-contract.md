# API Contract (v0 – chốt ngày 1)

Format chung: JSON, tiền tính bằng VND (integer), thời gian ISO 8601.

## Risk service (`risk/`, owner: AI)

### `POST /score`
```json
// request
{ "amount": 50000000, "balance": 52000000, "is_new_recipient": true,
  "on_call": true, "remote_access_app": false, "hour": 22 }
// response
{ "score": 85, "level": "CRITICAL",
  "reason_codes": ["ON_CALL_DURING_TRANSFER", "NEW_RECIPIENT", "HIGH_AMOUNT_RATIO"] }
```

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
