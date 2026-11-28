# MoMo Family Shield

AI phát hiện giao dịch có dấu hiệu bị dẫn dắt lừa đảo + mạng lưới người thân hỗ trợ xác minh trước khi chuyển tiền.
Dự án cho MoMo Tech Contest.

## Chạy local

```bash
cp .env.example .env
docker compose up --build
```

- API: http://localhost:8000/docs
- Risk: http://localhost:8001/docs
- Web: http://localhost:3000 (xem `web/README.md`)

## Cấu trúc & ownership

| Thư mục | Owner | Nội dung |
|---|---|---|
| `web/` | Thuỳ (`@nguyenthuy2608`) – BA/UI-UX | Next.js, UI mobile, màn demo 2 điện thoại |
| `api/` | Diệp Lai (`@dieplai`) – Backend | FastAPI + PostgreSQL, family, consent, transfer, verification, realtime |
| `risk/` | Trường (`@tuantruong1607`) – AI | Risk score, reason codes, LLM explain, dataset |
| `docs/` | Cả team | API contract, demo script, architecture |
| `pitch/` | Thuỳ (`@nguyenthuy2608`) | Slide, video demo dự phòng |

Đổi API → sửa `docs/api-contract.md` trước, báo cả team.

## Quy ước Git

- Branch: `feat/<tên>`, `fix/<tên>` → PR vào `main`.
- Không commit `.env`.
