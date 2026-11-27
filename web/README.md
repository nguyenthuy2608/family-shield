# web (owner: BA)

Khởi tạo Next.js tại thư mục này:

```bash
npx create-next-app@latest . --ts --tailwind --app --eslint
npx shadcn@latest init
```

Màn hình dự kiến (`app/`): `demo/` (2 iframe cạnh nhau) · `transfer/` · `verify/[id]/` · `family/` · `history/`
Component: `PhoneFrame` (390×844, bo góc), `RiskAlert`.
`lib/api.ts`: bật mock bằng `NEXT_PUBLIC_USE_MOCK=true` để làm UI trước khi có backend.
Màu chính: hồng MoMo `#A50064`; tham khảo component: https://momo-kits.github.io
