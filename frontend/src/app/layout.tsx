import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Providers } from "@/components/Providers";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: "DecisionOS — Ask. Analyse. Predict. Act. Improve.",
  description:
    "AI-powered business intelligence, demand forecasting, logistics optimization, approval workflows, and persistent agent memory.",
  openGraph: {
    title: "DecisionOS — Turn Business Data Into Better Decisions",
    description:
      "One intelligent platform for business analytics, inventory, logistics, controlled actions, and decision memory.",
    type: "website",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="min-h-screen bg-[#F8FAFC] text-[#172033] antialiased">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
