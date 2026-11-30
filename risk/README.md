# `risk/` – chấm rủi ro lừa đảo chuyển tiền + trợ lý AI

FastAPI, không lưu trạng thái. LightGBM có ràng buộc đơn điệu + sàn luật quyết định mức rủi ro; LLM (tắt được) chỉ diễn giải, hỏi lại và trợ giúp người thân. Thiết kế: `docs/superpowers/specs/2026-11-28-family-shield-design.md` §6–§11, §7c. Hợp đồng: `docs/api-contract.md`. Gói tích hợp: `demo/README.md`.

## Benchmark (đo ngày 29/11/2026)

Đo trên **giao dịch ngân hàng thật + kịch bản lừa đảo từ vụ có thật (dữ liệu bán thật)**. Model chưa từng thấy 15% người dùng holdout; holdout xem 3 lần: bản đầu, sau review, và lần xác minh cuối 30/11 (không chỉnh gì sau lần này). Chi tiết: [`reports/eval.md`](reports/eval.md), số máy đọc: [`models/v2/metrics.json`](models/v2/metrics.json).

<!-- BENCH:START -->
| Chỉ số | Kết quả | Tập đo | Ghi chú |
|---|---|---|---|
| Báo nhầm ≥ HIGH trên **giao dịch thật** | **0.53%** | holdout, giao dịch Berka thật | dev CI 95%: 0.23%–0.34% |
| Bộ **25 vụ thật** từ báo chí bị chặn ≥ HIGH | **92%** | `data/case_bank.yaml`, mã hoá bảo thủ | kẻ gian cúp máy / dùng tài khoản cũ: 92% / 88% |
| Kịch bản **chưa thấy khi train** (LOSO) | **92.5%** | holdout | bỏ hẳn một họ tín hiệu khi train: 89.1% |
| Kẻ gian thích nghi (cúp máy + tài khoản cũ) | **87.0%** | holdout, phiên tổng hợp | gốc 91.6%; chia nhỏ 3 lần 91.6% |
| Giả danh công an (A1) bị chặn | **100%** | holdout | yếu nhất: B4 65%, A3 80% |
| PR-AUC | **0.975** | holdout | dev CI 95%: 0.951–0.968; bộ luật 0.49 (dev) |
| Ca dễ nhầm (học phí, mừng cưới…) báo nhầm | **≤ 17.9%** mỗi loại | holdout | ca kèm tín hiệu rủi ro: tới 69% |
| Độ trễ `/score` p95 | **18 ms** | 1.000 lượt, TestClient trong tiến trình | container: `reports/latency.md` |
| Trợ lý người thân: bám dữ liệu / chặn tấn công | **97% / 100%** | 30 ca holdout, LLM thật | holdout xem 3 lần (xem eval.md) |
<!-- BENCH:END -->

## Phạm vi và bước tiếp theo
- Hiện tại tín hiệu cuộc gọi / thiết bị là giả lập → khi MoMo triển khai: lấy từ SDK của app.
- Hiện tại chưa có nhãn MoMo thật → khi triển khai: train lại từ phản hồi người thân, báo cáo lừa đảo và tra soát.
- Hiện tại giao dịch thường là Berka + trọng số kiểu ví → khi triển khai: lịch sử giao dịch ví thật.
- Hiện tại danh sách cảnh báo là mục demo → khi triển khai: tích hợp nguồn chính thức (SIMO, NCSC).
- Hiện tại trợ lý không có tổng đài viên → khi triển khai: chuyển ca leo thang tới nhân viên hỗ trợ.

## Chạy thật vs mô phỏng
| Thành phần | Trạng thái |
|---|---|
| Model chấm rủi ro LightGBM + sàn luật + lý do SHAP | Chạy thật |
| Model kịch bản giống nhất, model rủi ro người nhận (AMLworld) | Chạy thật |
| Trợ lý hỏi lại / người thân / sau khi chuyển (gpt-6-luna; coach gpt-6.1-terra) | Chạy thật (template khi không có key) |
| Lời giải thích 1.150 tổ hợp mã | Sinh sẵn bằng LLM, phục vụ từ cache |
| Tín hiệu cuộc gọi, app điều khiển từ xa, thiết bị mới | Mô phỏng (bảng giả lập trong demo) |
| Danh sách cảnh báo tài khoản | Mục demo; nguồn chính thức (SIMO/NCSC) là stub |
| Nhãn lừa đảo, phiên lừa | Tổng hợp theo 9 kịch bản từ vụ có thật |

## Tài sản có sẵn, thư viện, công cụ, dữ liệu
- **Tài sản có sẵn:** không dùng code hay dữ liệu của đội khác. Kịch bản và 25 vụ thật lấy từ báo chí (link trong `data/scenarios.yaml`, `data/case_bank.yaml`).
- **Thư viện mã nguồn mở:** fastapi 0.115.6 (MIT), uvicorn 0.34.0 (BSD-3), httpx 0.28.1 (BSD-3), pydantic 2 (MIT), lightgbm 4.5.0 (MIT), scikit-learn 1.5.2 (BSD-3), pandas 2.2.3 (BSD-3), pyarrow 18.1.0 (Apache-2.0), pyyaml 6.0.2 (MIT), openai 1.58.1 (Apache-2.0), matplotlib 3.9.2 (PSF-based), pytest 8.3.4 (MIT), hypothesis 6.122.3 (MPL-2.0).
- **Công cụ AI đã dùng khi phát triển:** Claude Code (viết code, test, eval, tài liệu; viết tay ca eval agent). **AI trong sản phẩm:** OpenAI gpt-6-luna (diễn giải, trợ lý) và gpt-6.1-terra (đọc câu trả lời hỏi lại).
- **Dữ liệu + giấy phép:** Berka / PKDD'99 (học thuật/cuộc thi; dữ liệu gốc không đưa vào repo), IBM AMLworld HI-Small (CDLA-Sharing-1.0; chỉ commit phân phối tổng hợp và model), báo chí Việt Nam (trích dẫn link). Giả định: `data/DATA_CARD.md`.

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
