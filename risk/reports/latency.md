# Độ trễ đo trên container Docker cục bộ (`docker run family-shield-risk`, cổng 18002) – 2026-11-29

Môi trường: image build từ commit hiện tại, không có `OPENAI_API_KEY` → trợ lý chạy template, `/explain` lấy từ cache. Chưa có bản deploy công khai; khi có, chạy lại `python -m scripts.measure_latency --base-url <url>`.

10 lượt / endpoint, tuần tự, từ máy đo. Chỉ công bố số đã đo.

| Endpoint | min ms | median ms | max ms | HTTP | llm_mode |
|---|---|---|---|---|---|
| /health | 3 | 3 | 9 | 200 | – |
| /score | 14 | 15 | 84 | 200 | – |
| /explain | 3 | 4 | 6 | 200 | live |
| /coach/questions | 3 | 4 | 5 | 200 | – |
| /assist/brief | 3 | 4 | 5 | 200 | template |
| /assist/chat | 6 | 7 | 17 | 200 | template |
