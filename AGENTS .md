# AGENTS.md — Mentee Frontend

File này dành cho mọi coding agent (Codex, OpenCode, Claude Code, Cursor...).
Đọc kỹ phần **Quy tắc bắt buộc** trước khi viết code; tra phần **Guides chi tiết**
khi chạm vào chủ đề tương ứng.

## Bối cảnh project

- **MoMo Family Shield**: giải pháp bảo vệ tài chính gia đình ứng dụng AI để phát
  hiện dấu hiệu giao dịch bị dẫn dắt lừa đảo, cảnh báo người dùng và hỗ trợ xác
  minh với mạng lưới người thân đáng tin cậy trước khi giao dịch được quyết định.
  Tình huống trọng tâm gồm giả danh cơ quan chức năng, ngân hàng hoặc người thân
  để gây áp lực chuyển tiền. AI và người thân hỗ trợ người dùng; người dùng vẫn
  là người quyết định cuối cùng.
- **Tầm nhìn**: xây dựng hệ sinh thái tài chính an toàn, nơi AI và người thân đáng
  tin cậy phối hợp bảo vệ người dùng trước nguy cơ lừa đảo.
- **Mục tiêu sản phẩm**: phát hiện sớm giao dịch đáng ngờ; nâng cao nhận thức rủi
  ro; hỗ trợ xác minh giữa thành viên gia đình; giảm nguy cơ tự nguyện chuyển tiền
  cho kẻ lừa đảo; tăng sự an tâm khi thanh toán số.
- **Phạm vi năng lực cốt lõi**: Family Network Management, AI Fraud Detection,
  Smart Risk Alert và Family Intervention.
- Đây là prototype cho MoMo Tech Contest. Repo gồm `web/` (ứng dụng giao diện,
  owner BA/UI-UX), `api/` (dịch vụ nghiệp vụ gia đình, consent, giao dịch và xác
  minh), `risk/` (chấm điểm rủi ro và giải thích), `docs/` (contract, kiến trúc,
  kịch bản demo) và `pitch/` (tài liệu/video dự phòng).
- **Stack hiện có**: `api/` và `risk/` là Python 3.12 + FastAPI; PostgreSQL 16
  được khai báo trong Docker Compose. `web/` dự kiến dùng Next.js App Router,
  TypeScript và Tailwind CSS, nhưng hiện chỉ có README hướng dẫn khởi tạo — chưa
  có ứng dụng Next.js, manifest hay lockfile. Không giả định Next.js 16, React 19,
  Tailwind v4, package manager hoặc lệnh web đã được cài đặt cho đến khi repo có
  các tệp cấu hình tương ứng.
- `api/app/main.py` hiện chỉ cung cấp `GET /health`; các router, model và service
  nghiệp vụ chưa được triển khai. `risk/app/rules.py` có baseline chấm điểm theo
  tín hiệu cuộc gọi, ứng dụng điều khiển từ xa, người nhận mới, tỷ lệ số dư và
  giờ giao dịch; `risk/app/main.py` cung cấp `GET /health` và `POST /score`.
  Endpoint `/explain` và phần lớn API nghiệp vụ trong contract là mục tiêu thiết
  kế, không phải chức năng đã hoàn thành.
- Contract nằm tại [`docs/api-contract.md`](./docs/api-contract.md): Risk trả
  `score`, `level` (`LOW`/`MEDIUM`/`HIGH`/`CRITICAL`) và `reason_codes`; API chịu
  trách nhiệm cảnh báo/giữ giao dịch và tự báo người thân theo consent. Các mức
  cao có thể tạo xác minh; mức `CRITICAL` có thể giữ giao dịch và tự báo người
  thân khi người dùng đã đồng ý. API dự kiến REST cùng SSE cho sự kiện realtime.
  Trước khi đổi contract, cập nhật tài liệu này và phối hợp với team.
- Demo sản phẩm mô phỏng mẹ nhận cuộc gọi giả danh công an, thấy cảnh báo
  `CRITICAL` và thời gian chờ, con nhận yêu cầu xác minh nhờ consent thiết lập
  trước, rồi phản hồi để mẹ cân nhắc huỷ giao dịch. Các màn dự kiến được ghi ở
  [`web/README.md`](./web/README.md): `/demo`, `/transfer`, `/verify/[id]`,
  `/family`, `/history`; giao diện demo đặt hai điện thoại cạnh nhau.
- Chạy các service đã có theo [`README.md`](./README.md): `cp .env.example .env`
  rồi `docker compose up --build`; API docs ở `:8000/docs`, Risk docs ở
  `:8001/docs`. Web chưa được bật trong Compose vì chưa có ứng dụng và Dockerfile.
  CI hiện chạy pytest cho `api/` và `risk/` bằng Python 3.12.
- Màu định hướng giao diện MoMo trong [`web/README.md`](./web/README.md): hồng
  `#A50064`; tham khảo MoMo Kits. Không áp dụng thương hiệu hoặc design tokens
  Mentee từ các hướng dẫn frontend còn sót lại khi làm việc trong project này.

## Quy tắc bắt buộc

### TypeScript & tooling

- **TUYỆT ĐỐI không dùng `any`** — build sẽ fail (`no-explicit-any`). Dùng đúng
  type: `React.FormEvent<HTMLFormElement>`, `React.ChangeEvent<HTMLInputElement>`,
  page props `{ params }` / `{ searchParams }`.
- **Package manager**: kiểm tra lockfile trước khi cài gì
  (`pnpm-lock.yaml` → pnpm, `package-lock.json` → npm, `yarn.lock` → yarn).
  Không bao giờ chạy sai PM (tạo lockfile thứ hai là vỡ build).

### Server Components là mặc định

- Mọi component trong App Router là **Server Component mặc định** — không cần
  directive. Chỉ thêm `'use client'` khi thật sự cần hook, event handler, hoặc
  browser API.
- Server Components: fetch data, đọc cookie/header, giữ secrets. Client
  Components: tương tác ngưới dùng.
- `params` và `searchParams` trong Next 15+ là **Promise** — phải `await`:
  `const { id } = await params;`

### Data fetching & mutations

- **Next.js KHÔNG làm backend.** Mọi API / business logic / AI nằm ở Go backend
  (`:8080`, `/api/v1/...`). Không tạo Route Handlers (`route.ts`), không Server
  Actions, không gọi AI provider từ Next.js.
- **Không fetch data trong `useEffect`.** Fetch trong Server Component (async
  component) gọi thẳng Go API; mutation (form, submit) gọi Go API từ client
  component.
- Cookie/session do Go backend set qua header `Set-Cookie`; Server Component đọc
  cookie bằng `cookies()` từ `next/headers` khi cần forward kèm request.

### Routing & navigation

- Folder structure = route structure. Dynamic segment = folder có ngoặc vuông:
  `app/[id]/page.tsx`. Không bracket = static route.
- **Đừng over-nest route**: mặc định `app/[id]/page.tsx`; chỉ nest
  (`app/products/[id]`) khi URL structure được yêu cầu rõ.
- Server Component: điều hướng bằng `<Link>` và `redirect()` — **không** dùng
  `useRouter` (đó là API client).
- `useSearchParams` bắt buộc **cả hai**: `'use client'` **và** bọc trong
  `<Suspense>` boundary — đây là yêu cầu của Next.js, không phải tùy chọn.

### File conventions trong `app/`

- `layout.tsx` (shared UI, giữ state), `page.tsx` (route public), `loading.tsx`,
  `error.tsx`, `not-found.tsx`, `template.tsx`.
- Chỉ `page.tsx` tạo public route; file khác colocate tự do (components, utils,
  tests đều không routable). Không dùng `route.ts` — API đã có Go backend lo.

### Styling (Tailwind v4 + DESIGN.md)

- Mọi giá trị thiết kế lấy từ `DESIGN.md` → khai báo token trong `@theme` ở
  `app/globals.css`, rồi dùng qua utility class (`bg-primary`, `text-ink`...).
  **Không hardcode hex/spacing trong className.**
- Tailwind **v4**: một dòng `@import "tailwindcss"`, config bằng `@theme` trong
  CSS — không `tailwind.config.ts`, không `@tailwind` directives.
- Góc vuông (`rounded-none`) là mặc định; IBM Plex Sans qua `next/font`;
  display headings `font-light` (300); body giữ `letter-spacing: 0.16px`.

### Anti-patterns cần tránh

- `useEffect` + `useState` cho việc suy ra được lúc render (browser detection,
  derived state) — tính trực tiếp trong render.
- Thêm `'use client'` ở component cha chỉ để dùng Link/fetch — giữ server,
  đẩy `'use client'` xuống leaf component.
- UI bắt buộc phải nằm ở component mà caller thật sự render — helper phải được
  compose vào entry point, không để logic ở file mồ côi.

## Guides chi tiết (trong `docs/`)

Đọc file tương ứng **trước khi** implement chủ đề đó (các file `nextjs-*` nằm
trong `docs/nextjs/`):

| File | Đọc khi... |
|---|---|
| `tailwind-v4.md` | Styling: cú pháp Tailwind v4, map DESIGN.md → `@theme` |
| `nextjs-app-router-fundamentals.md` | Tạo layout/route/metadata, migrate Pages Router |
| `nextjs-server-client-components.md` | Phân tách server/client, cookies/headers, searchParams |
| `nextjs-anti-patterns.md` | Review code, tối ưu performance, thấy useEffect lạm dụng |
| `nextjs-advanced-routing.md` | Parallel/intercepting routes, error boundaries, streaming |
| `nextjs-dynamic-routes-params.md` | Route động `[id]`/`[slug]`, catch-all, `generateStaticParams` |
| `nextjs-pathname-id-fetch.md` | Trang chi tiết fetch data theo id/slug từ URL |
| `nextjs-server-navigation.md` | Link/redirect trong Server Component |
| `nextjs-use-search-params-suspense.md` | Đọc query params phía client (search, filter, pagination) |

Nguồn guides: `wsimmonds/claude-nextjs-skills` (MIT — xem
`docs/nextjs/LICENSE-claude-nextjs-skills`).
