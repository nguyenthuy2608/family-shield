# Architecture

```
[web: Next.js] --REST/SSE--> [api: FastAPI] --REST--> [risk: FastAPI + model + LLM]
                                   |
                              [PostgreSQL]
```

- **web** chỉ hiển thị và gọi API; mọi logic nghiệp vụ và kiểm tra consent nằm ở **api**.
- **risk** stateless, chỉ trả `score/level/reason_codes`; quyết định giữ/cảnh báo/báo người thân là của **api**.
- Realtime dùng SSE (đơn giản hơn WebSocket, đủ cho thông báo một chiều).
- Dữ liệu demo là dữ liệu giả; secrets để trong `.env`.
