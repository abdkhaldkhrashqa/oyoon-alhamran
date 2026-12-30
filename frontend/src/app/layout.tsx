import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "OYOON — Beyond Learning",
  description:
    "A connected learning platform where knowledge, technology, and creativity come together.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ar" dir="rtl">
      <body>{children}</body>
    </html>
  );
}
