import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CryptoQuant AI | 7D & 15D Breakout Prediction Terminal",
  description:
    "Multi-exchange quantitative crypto screener, dual-horizon LightGBM/GRU forecasting, TradingView charts, and Gemini AI trade thesis platform.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen antialiased bg-[#060911] text-slate-100">
        {children}
      </body>
    </html>
  );
}
