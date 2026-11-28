# `risk/` – gói tích hợp cho Backend / Frontend

Chạy: `cd risk && .venv/bin/uvicorn app.main:app --port 8001`. Không có `OPENAI_API_KEY` thì mọi phần LLM chạy bằng template (`llm_mode: "template"`); `/score` không bao giờ dùng LLM.

- `scenes.json`: request từng bước của 2 cảnh demo + mức kỳ vọng + `likely_scenario`, và lịch sử 90 ngày của từng persona (`personas`) mà `api/` cần gửi kèm (`user_*`). Test: `tests/test_demo_scenes.py`.
- Hợp đồng đầy đủ: `docs/api-contract.md`.

## `/score`
```bash
curl -s localhost:8001/score -H 'content-type: application/json' \
  -d "$(python3 -c 'import json;print(json.dumps(json.load(open("demo/scenes.json"))["scene1"]["steps"][0]["request"]))')"
# -> {"score": 91, "level": "CRITICAL", "reason_codes": ["MULE_PATTERN", "UNUSUAL_AMOUNT", "NEW_RECIPIENT_ACCOUNT"],
#     "engine": "model", "model_version": "v2", "likely_scenario": {"code": "A1", "match": "high", ...}, ...}
```
Cảnh 2 (làm nhiệm vụ): 500k → MEDIUM, 1,5 triệu → **CRITICAL** (model bắt sớm hơn kịch bản spec ghi MEDIUM; xem ledger Task 4), 4 triệu → CRITICAL. Muốn trình diễn bước hỏi lại ở cảnh 2, dùng bước 4 triệu với `coaching` (mức đã CRITICAL, câu trả lời "Có" không làm giảm điểm).

## `/explain`
```bash
curl -s localhost:8001/explain -H 'content-type: application/json' \
  -d '{"reason_codes": ["MULE_PATTERN", "UNUSUAL_AMOUNT", "NEW_RECIPIENT_ACCOUNT"], "audience": "guardian"}'
# -> {"message": "...", "source": "cache|llm|template", "llm_mode": "live|template|cap_reached"}
```
`audience`: `user` (người chuyển) hoặc `guardian` (người thân). Lời giải thích sinh sẵn cho mọi tổ hợp ≤ 3 mã (`data/explain_cache.json`), nên gần như không gọi LLM lúc chạy.

## `/coach/questions`, `/coach/parse` (mức HIGH)
```bash
curl -s localhost:8001/coach/questions -H 'content-type: application/json' -d '{"reason_codes": ["ON_CALL_DURING_TRANSFER"]}'
# -> {"questions": [{"id": "on_call", "text": "Có ai đang gọi điện bảo bạn chuyển khoản này không?", "field": "coached"}, ...]}
curl -s localhost:8001/coach/parse -H 'content-type: application/json' \
  -d '{"answers": [{"question_id": "on_call", "button": "yes"}, {"question_id": "secrecy", "button": "none", "text": "họ dặn đừng nói với con"}]}'
# -> {"coaching": {"coached": 1, "secrecy_requested": 1, "urgency_pressure": 0}, "llm_mode": "...", ...}
```
Gửi `coaching` vào `/score` lần nữa; `score` mới ≥ 80 → CRITICAL. Trả lời "Không" không bao giờ làm giảm điểm.

## `/assist/brief`, `/assist/chat` (người thân, ngữ cảnh ký HMAC)
`api/` kiểm tra quyền người bảo vệ, lọc dữ liệu theo đồng ý (không có `amount` nếu chưa đồng ý chia sẻ số tiền), rồi ký:
```python
import hashlib, hmac, json, time
ctx = {"case_id": "c1", "role": "guardian", "ctx_version": 1, "exp": int(time.time()) + 900,
       "data": {"level": "CRITICAL", "score": 91, "reason_codes": [...], "likely_scenario": {"code": "A1", "match": "high"},
                "amount": 48500000, "relation": "mẹ của bạn", "status": "HELD",
                "recipient_summary": {"account_age": "dưới 7 ngày", "report_count": 0}}}
sig = hmac.new(AGENT_CONTEXT_SECRET.encode(), json.dumps(ctx, sort_keys=True, separators=(",", ":"),
               ensure_ascii=False).encode(), hashlib.sha256).hexdigest()
```
```bash
curl -s localhost:8001/assist/brief -H 'content-type: application/json' -d '{"ctx": {...}, "sig": "..."}'
# -> {"why": "...", "scenario_card": {"name": "...", "signs": [...], "advice": "...", "sources": [...]},
#     "call_script": ["...", "...", "..."], "chat_enabled": true|false, "disclaimer": "Mình là trợ lý AI ..."}
curl -s localhost:8001/assist/chat -H 'content-type: application/json' \
  -d '{"ctx": {...}, "sig": "...", "question": "Mình nên hỏi mẹ gì?", "history": []}'
# -> {"answer": "...", "cited": ["call_script"], "skill": "how_to_verify", "llm_mode": "live|template",
#     "escalated": false, "trace_id": "...", "disclaimer": "..." (lượt đầu)}
```
- Chữ ký sai / hết hạn (`exp`, khuyến nghị 15 phút) → **401**. Thiếu `AGENT_CONTEXT_SECRET` ở `risk/` → 401 (fail closed).
- Mỗi lượt gửi `ctx` mới kèm `ctx_version`; trạng thái ca đổi (`status`: HELD/WARNED/CANCELLED/RELEASED/CONFIRMED) → câu trả lời mở đầu "Cập nhật: …".
- `history`: tối đa các lượt gần nhất của **ca này** (đã lọc PII ở `api/`), mỗi lượt `{"role", "text", "ctx_version"}`; > 6 lượt thì `risk/` tự tóm tắt phần cũ.
- `chat_enabled: false` (không có LLM / hết hạn mức) → UI ẩn ô chat, chỉ hiện phần 1–3.

## `/agents/feedback`
```bash
curl -s localhost:8001/agents/feedback -H 'content-type: application/json' -d '{"trace_id": "0d47b1363ec2", "rating": "down", "reason": "dài quá"}'
```

## `/blacklist/check` (danh sách cảnh báo, chỉ lưu hash)
Định danh **giả** dùng cho seed demo (đã có trong `data/blacklist.yaml`): `DEMOBANK:999000111`, `DEMOBANK:999000222` (scam), `DEMOBANK:999000333` (verifying), SĐT `+84900000999` (scam).
```python
import base64, hashlib, hmac
salt = b"family-shield-demo-salt"  # = PII_SALT của bản demo (salt công khai, chỉ cho định danh giả)
h = base64.urlsafe_b64encode(hmac.new(salt, b"DEMOBANK:999000111", hashlib.sha256).digest()).rstrip(b"=").decode()
```
```bash
curl -s localhost:8001/blacklist/check -H 'content-type: application/json' -d "{\"identifiers\": [\"$H\"]}"
# -> {"flagged": true, "under_review": false, "matches": [{"kind": "account", "source": "demo", "status": "scam", ...}]}
```
Thêm mục thật (chỉ từ nguồn công bố chính thức, nhập tay + link): `python -m data.blacklist_add "<STK>" account "<nguồn>" <url> scam|verifying`.

## `/protection/suggest` (gợi ý mức bảo vệ)
```bash
curl -s localhost:8001/protection/suggest -H 'content-type: application/json' \
  -d '{"member": {"age_group": "45+", "role": "protected"}, "history_stats": {"median_amount": 800000}}'
# -> {"hold_minutes": 15, "auto_notify_level": "CRITICAL", "notify_min_amount": 0, "chain_alert": false,
#     "reasons": ["Nhóm tuổi 45+: tự báo người thân ở mức CRITICAL, giữ 15 phút."], "expected_false_alerts_per_month": 0.0, ...}
```
Gửi thêm `recent_history` (các request `/score` gần đây của người đó) để model cá nhân hoá ngưỡng.

## `/aftercare/plan`, `/aftercare/chat` (sau khi đã chuyển)
Ngữ cảnh ký như `/assist/*`, `data` có `minutes_since`, `amount`, `likely_scenario`, `status: "TRANSFERRED"`.
```bash
curl -s localhost:8001/aftercare/plan -H 'content-type: application/json' -d '{"ctx": {...}, "sig": "..."}'
# -> {"steps": [{"order": 1, "id": "contact_wallet", "action": "Gọi ngay tổng đài MoMo ...",
#     "contact": {"name": "Tổng đài MoMo", "phone": "1900 5454 41"}, "source_url": "https://www.momo.vn/..."}, ...],
#     "share_with_guardians": false, "escalated": false}
```
