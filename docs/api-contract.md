# API Contract (v0 – chốt ngày 1)

Format chung: JSON, tiền tính bằng VND (integer), thời gian ISO 8601.

## Risk service (`risk/`, owner: AI)

### `POST /score`
```json
// request
{ "amount": 50000000, "balance": 52000000, "is_new_recipient": true,
  "on_call": true, "remote_access_app": false, "hour": 22 }
// response
{ "score": 85, "level": "HIGH",
  "reason_codes": ["ON_CALL_DURING_TRANSFER", "NEW_RECIPIENT", "HIGH_AMOUNT_RATIO"] }
```
`level`: `LOW` (<30) · `MEDIUM` (30–59) · `HIGH` (≥60)

### `POST /explain`
Request: `{ "reason_codes": [...] }` → Response: `{ "message": "..." }` (LLM chỉ diễn giải reason codes, không tự quyết rủi ro).

## API service (`api/`, owner: Backend)

| Method | Path | Mô tả |
|---|---|---|
| POST | `/families` | Tạo nhóm gia đình |
| POST | `/families/{id}/invites` | Mời người thân `{ phone, relation }` |
| POST | `/invites/{id}/accept` | Người thân chấp nhận |
| PUT | `/families/{id}/consent` | Quyền chia sẻ + luật tự báo khi `HIGH` |
| POST | `/transfers` | Tạo giao dịch → gọi `/score` |
| POST | `/transfers/{id}/confirm` | Người dùng tiếp tục |
| POST | `/transfers/{id}/cancel` | Người dùng huỷ |
| POST | `/verifications/{id}/respond` | Người thân phản hồi `{ verdict: SCAM \| SAFE \| UNSURE }` |
| GET | `/events?user_id=` | SSE realtime cho web |
| GET | `/history?user_id=` | Lịch sử cảnh báo |

### `POST /transfers` response
```json
{ "id": "tx_1", "status": "HELD", "risk": { "score": 85, "level": "HIGH", "reason_codes": [] },
  "hold_until": "2026-12-01T10:15:00Z", "verification_id": "vf_1" }
```
`status`: `ALLOWED` (LOW) · `WARNED` (MEDIUM) · `HELD` (HIGH: chờ + tự báo người thân theo consent) · `CONFIRMED` · `CANCELLED`

### SSE events
`verification.requested` (tới người thân) · `verification.responded` (tới người được bảo vệ) · `transfer.updated`
