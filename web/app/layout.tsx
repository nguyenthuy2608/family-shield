import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "MoMo Family Shield — An tâm mỗi giao dịch",
  description:
    "AI và người thân đáng tin cậy cùng giúp gia đình nhận biết rủi ro trước khi chuyển tiền.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}
