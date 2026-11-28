# `risk/` – chấm rủi ro lừa đảo chuyển tiền + trợ lý AI

FastAPI, không lưu trạng thái. LightGBM có ràng buộc đơn điệu + sàn luật quyết định mức rủi ro; LLM (tắt được) chỉ diễn giải, hỏi lại và trợ giúp người thân. Thiết kế: `docs/superpowers/specs/2026-11-28-family-shield-design.md` §6–§11, §7c. Hợp đồng: `docs/api-contract.md`. Gói tích hợp: `demo/README.md`.

## Chạy
```bash
cd risk
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8001          # hoặc: docker build -t family-shield-risk . && docker run -p 8001:8001 family-shield-risk
.venv/bin/pytest -q                                   # ~1 phút, không cần dữ liệu gốc hay API key
```

| Biến môi trường | Mặc định | Ý nghĩa |
|---|---|---|
| `OPENAI_API_KEY` | (trống) | Không có → mọi phần LLM chạy template, `llm_mode: "template"` |
| `OPENAI_MODEL` | `gpt-6-luna` | Model mặc định cho mọi việc LLM |
| `OPENAI_MODEL_<COMPONENT>` | coach: `gpt-6.1-terra` | Ghi đè theo thành phần (`COACH`, `GUARDIAN`, `AFTERCARE`, `EXPLAIN`, `ASSIST`); coach dùng terra vì trượt cổng 90% trên luna |
| `LLM_REASONING_EFFORT` | `none` | gpt-6-luna là model suy luận; `none` để không tốn token ẩn |
| `LLM_DAILY_CAP` | 500 | Số lời gọi LLM tối đa/ngày (vượt → template, `cap_reached`) |
| `LLM_BUDGET_USD` | (trống) | Trần chi phí khi chạy eval/phát triển (theo usage thật) |
| `AGENT_CONTEXT_SECRET` | (trống) | Khoá HMAC chung với `api/`; trống → `/assist/*` trả 401 (fail closed) |
| `AGENT_PROMPT_VERSION` | `v2` | Chọn bản prompt agent (rollback không cần sửa code) |
| `BERKA_DIR`, `IBM_AML_DIR` | – | Chỉ cần khi train / eval lại (dữ liệu gốc để ngoài repo) |

## Train lại
```bash
export BERKA_DIR=../../datasets/berka IBM_AML_DIR=../../datasets/ibm-aml
.venv/bin/python -m data.aml                 # phân phối fan-in -> data/aml_fanin.json
.venv/bin/python -m train.recipient          # model người nhận (AMLworld) -> models/recipient_v1/ (cần data/generated/aml_recipient_days.parquet)
.venv/bin/python -m train.train              # model chính + model kịch bản -> models/v2/
```
Dữ liệu và mọi giả định: `data/DATA_CARD.md`.

## Đánh giá
```bash
.venv/bin/python -m eval.harness --split dev --hypothesis "..." --change "..."   # scorecard + trace + experiments.csv
.venv/bin/python -m eval.search search|stability|bootstrap
.venv/bin/python -m eval.compare models|ablation
.venv/bin/python -m eval.calibration
.venv/bin/python -m eval.run_eval adaptive && .venv/bin/python -m eval.run_eval report       # -> reports/eval.md, models/v2/metrics.json
.venv/bin/python -m eval.llm_harness coach|guardian --split dev [--live]                    # agent eval, chi phí vào reports/experiments_agents.csv
```
- Holdout (`eval/holdout_users.json`, 15% người dùng) chỉ chạy một lần ở cuối; dev = CV 3 phần theo người dùng.
- Bộ ca thật: `data/case_bank.yaml` (25 vụ báo chí, mã hoá bảo thủ, không dùng để chỉnh).
- Ca agent viết tay: `eval/agent_cases/*.yaml` (50 ca/agent, dev 20 / holdout 30); nhãn chủ quan: `eval/judgments/`.

## Cấu trúc
`app/` phục vụ (features, model, scorer, reasons, rules, scenarios, explain, coach, assist, llm, pii, agents/) · `data/` generator + knowledge (scenarios, faq, case bank, explain cache) · `train/` · `eval/` · `models/` · `demo/` · `reports/` (traces gitignored).
