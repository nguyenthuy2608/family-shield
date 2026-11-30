# MoMo Family Shield Web

Giao diện ứng dụng Family Shield xây bằng Next.js App Router, TypeScript và
Tailwind CSS v4. Trang chủ hiển thị ứng dụng toàn màn hình, tối ưu cho thao tác
cảm ứng trên thiết bị di động. Các luồng chính gồm trang chủ, chuyển tiền,
kiểm tra rủi ro, tạo mạng lưới gia đình và trung tâm hỗ trợ.

## Chạy local

```bash
npm install
npm run dev
```

Mở http://localhost:3000. Có thể chạy `npm run typecheck` để kiểm tra kiểu dữ
liệu.

## Cấu trúc

- `app/page.tsx`: điểm vào ứng dụng.
- `app/_components/phone-app.tsx`: các màn hình và điều hướng.
- `app/_components/popup-sheet.tsx`: popup hỗ trợ và xác minh giao dịch.
- `app/_components/app-state.ts`: trạng thái giao diện và quy tắc cảnh báo phía
  frontend.
- `app/globals.css`: Tailwind v4 và token giao diện.

Các màn hình và trạng thái hiện được xử lý ở frontend; tích hợp dịch vụ thanh
toán, lưu dữ liệu và gửi lời mời cần kết nối API backend.
